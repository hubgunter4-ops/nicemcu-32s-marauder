#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NiceMCU Frijol - selector unificado de funciones para NiceMCU_32S DEV2.0.
Integra los .deb concluidos (Marauder Frijol 1.3.0, Panel ContaIA 1.0.0)
y Bruce 1.17 adaptado a la placa, con seleccion desde Tkinter.
La 2.1.0 anade monitor del MCU desde Ubuntu y calibrador de pantalla
valido con cualquier firmware instalado (marauder/panel/bruce/otro).

Sin argumentos abre la ventana grafica. CLI:
  nicemcu-frijol list
  nicemcu-frijol verify [--function marauder|panel|bruce|media]
  nicemcu-frijol ports
  nicemcu-frijol detect  --port /dev/ttyUSB0
  nicemcu-frijol backup  --port /dev/ttyUSB0 [--out respaldo.bin]
  nicemcu-frijol flash   --port /dev/ttyUSB0 --function marauder|panel|bruce|media
  nicemcu-frijol restore --port /dev/ttyUSB0 --in respaldo.bin
  nicemcu-frijol monitor --port /dev/ttyUSB0 [--baud 115200]
                         [--log archivo] [--send CMD ...] [--reset]
  nicemcu-frijol calibrate [--firmware marauder|panel|bruce|media|otro]
                           [--show] [--export [archivo]]
Uso previsto: solo laboratorio y redes propias o autorizadas.
"""
import argparse
import datetime
import fcntl
import glob
import hashlib
import json
import os
import shutil
import select
import struct
import subprocess
import sys
import termios
import threading
import time
import tty

APP = "nicemcu-frijol"
VERSION = "2.3.0"
VENDOR = "/usr/lib/nicemcu-frijol/vendor"
SHARE = "/usr/share/nicemcu-frijol"
FLASH_SIZE = 0x400000  # 4 MB

# En desarrollo busca junto al script.
if not os.path.isdir(VENDOR):
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (os.path.join(here, "vendor"),
                 os.path.join(here, "..", "lib", APP, "vendor")):
        if os.path.isdir(cand):
            VENDOR = os.path.normpath(cand)
            break
if not os.path.isfile(os.path.join(SHARE, "firmware", "manifest.json")):
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (here, os.path.join(here, "..", "share", APP)):
        if os.path.isfile(os.path.join(cand, "firmware", "manifest.json")):
            SHARE = os.path.normpath(cand)
            break


def load_manifest():
    path = os.path.join(SHARE, "firmware", "manifest.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def functions():
    return load_manifest()["functions"]


# Claves conocidas si falta el manifest (desarrollo): monitor y
# calibrate deben funcionar sin firmwares instalados.
DEFAULT_FUNCTION_KEYS = ["marauder", "panel", "bruce"]


def function_keys():
    try:
        return list(functions())
    except Exception:  # noqa: BLE001 - sin manifest se usan las de siempre
        return list(DEFAULT_FUNCTION_KEYS)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fw_path(fn):
    return os.path.join(SHARE, "firmware", fn["file"])


def esptool_cmd(*args):
    env = dict(os.environ)
    env["PYTHONPATH"] = VENDOR + os.pathsep + env.get("PYTHONPATH", "")
    return [sys.executable, "-m", "esptool", "--chip", "esp32", *args], env


def run_esptool(args, log=print):
    cmd, env = esptool_cmd(*args)
    log("$ esptool " + " ".join(args))
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, bufsize=1)
    for line in proc.stdout:
        log(line.rstrip())
    proc.wait()
    return proc.returncode


def list_ports():
    ports = []
    for pattern in ("/dev/ttyUSB*", "/dev/ttyACM*"):
        ports.extend(sorted(glob.glob(pattern)))
    return ports


def do_detect(port, log=print):
    return run_esptool(["--port", port, "flash-id"], log)


def do_backup(port, out, log=print):
    rc = run_esptool(["--port", port, "read-flash", "0x0",
                      hex(FLASH_SIZE), out], log)
    if rc != 0:
        log("ERROR: el respaldo fallo.")
        return rc
    size = os.path.getsize(out)
    log(f"Respaldo: {out} ({size} bytes)")
    if size != FLASH_SIZE:
        log(f"ERROR: debe pesar {FLASH_SIZE} bytes y pesa {size}. "
            "No flashees con este respaldo.")
        return 1
    log(f"SHA-256: {sha256(out)}")
    log("Respaldo completo y verificado. Ya puedes flashear.")
    return 0


def do_verify(key=None, log=print):
    rc = 0
    for k, fn in functions().items():
        if key and k != key:
            continue
        path = fw_path(fn)
        if not os.path.isfile(path):
            log(f"FALTA [{k}] {path}")
            rc = 1
            continue
        size = os.path.getsize(path)
        digest = sha256(path)
        ok = size == fn["size"] and digest == fn["sha256"]
        log(f"[{'OK' if ok else 'ERROR'}] {fn['name']} {fn['version']}: "
            f"{size} bytes SHA-256 {digest}")
        if not ok:
            log(f"  esperado: {fn['size']} bytes SHA-256 {fn['sha256']}")
            rc = 1
    return rc


def do_flash(port, key, log=print):
    fn = functions()[key]
    if do_verify(key, log) != 0:
        log("ERROR: firmware no verificado, no se flashea.")
        return 1
    path = fw_path(fn)
    log(f"Funcion: {fn['name']} {fn['version']} ({fn['size']} bytes) -> {port} @0x0")
    rc = run_esptool(["--port", port, "write-flash", "0x0", path], log)
    if rc == 0:
        log(f"Flasheo terminado. Pulsa RST: debe arrancar {fn['boot_hint']}")
        log(f"El log debe decir: Wrote {fn['size']} bytes")
    else:
        log("ERROR: el flasheo fallo. Prueba BOOT+RST y reintenta; "
            "tu respaldo sigue intacto.")
    return rc


def do_restore(port, infile, log=print):
    if not os.path.isfile(infile):
        log(f"ERROR: no existe {infile}")
        return 1
    size = os.path.getsize(infile)
    if size != FLASH_SIZE:
        log(f"ERROR: el respaldo debe pesar {FLASH_SIZE} bytes "
            f"y pesa {size}. No se restaura.")
        return 1
    rc = run_esptool(["--port", port, "write-flash", "0x0", infile], log)
    if rc == 0:
        log("Respaldo restaurado. Pulsa RST.")
    return rc


# ---------------------------------------------------------------------------
# Monitor del MCU desde Ubuntu (serial con solo biblioteca estandar)
# ---------------------------------------------------------------------------

BAUD_RATES = {
    9600: termios.B9600,
    19200: termios.B19200,
    38400: termios.B38400,
    57600: termios.B57600,
    115200: termios.B115200,
    230400: termios.B230400,
    460800: termios.B460800,
    921600: termios.B921600,
}

# Comandos rapidos de Marauder para la ventana del monitor.
MARAUDER_QUICK_COMMANDS = ("help", "scanap", "list -a", "stopscan")


class SerialError(Exception):
    pass


class SerialPort:
    """Puerto serie 8N1 crudo sobre termios, sin dependencias.

    Sirve igual para la placa real (/dev/ttyUSB0, CH340C) y para un
    par pty en pruebas. Las lineas DTR/RTS se expresan como en
    pyserial: True = linea afirmada (pin a nivel bajo).
    """

    def __init__(self, port, baud=115200):
        if baud not in BAUD_RATES:
            raise SerialError(
                f"Velocidad no soportada: {baud}. "
                f"Usa una de {sorted(BAUD_RATES)}.")
        self.port = port
        self.baud = baud
        self.fd = None
        self._saved = None

    def open(self):
        if self.fd is not None:
            return self
        try:
            fd = os.open(self.port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        except OSError as exc:
            raise SerialError(f"No se pudo abrir {self.port}: {exc}") from exc
        try:
            self._saved = termios.tcgetattr(fd)
            tty.setraw(fd)
            attrs = termios.tcgetattr(fd)
            # 8N1, receptor activo, ignorar lineas de modem, sin HUPCL
            # (que el cierre no reinicie la placa).
            attrs[2] = (attrs[2] & ~(termios.PARENB | termios.CSTOPB
                                     | termios.CSIZE | termios.HUPCL)
                        ) | termios.CS8 | termios.CREAD | termios.CLOCAL
            attrs[4] = BAUD_RATES[self.baud]  # ispeed
            attrs[5] = BAUD_RATES[self.baud]  # ospeed
            attrs[6][termios.VMIN] = 0
            attrs[6][termios.VTIME] = 0
            termios.tcsetattr(fd, termios.TCSANOW, attrs)
            termios.tcflush(fd, termios.TCIOFLUSH)
        except (OSError, termios.error) as exc:
            os.close(fd)
            raise SerialError(
                f"{self.port} no es un puerto serie usable: {exc}") from exc
        self.fd = fd
        # Al conectar no reiniciar la placa: soltar DTR y RTS.
        try:
            self.set_modem_lines(dtr=False, rts=False)
        except (OSError, SerialError):
            pass  # un pty puede no tener lineas de modem
        return self

    def close(self):
        if self.fd is None:
            return
        fd, self.fd = self.fd, None
        try:
            if self._saved is not None:
                termios.tcsetattr(fd, termios.TCSANOW, self._saved)
        except (OSError, termios.error):
            pass
        os.close(fd)

    def __enter__(self):
        return self.open()

    def __exit__(self, *exc):
        self.close()
        return False

    @property
    def is_open(self):
        return self.fd is not None

    def read(self, timeout=0.2, size=4096):
        """Lee lo disponible esperando hasta timeout segundos."""
        if self.fd is None:
            raise SerialError("Puerto cerrado.")
        ready, _, _ = select.select([self.fd], [], [], timeout)
        if not ready:
            return b""
        try:
            return os.read(self.fd, size)
        except BlockingIOError:
            return b""
        except OSError as exc:
            raise SerialError(f"Error leyendo {self.port}: {exc}") from exc

    def write(self, data):
        if self.fd is None:
            raise SerialError("Puerto cerrado.")
        if isinstance(data, str):
            data = data.encode("utf-8", "replace")
        view = memoryview(data)
        while view:
            try:
                sent = os.write(self.fd, view)
            except BlockingIOError:
                select.select([], [self.fd], [], 1.0)
                continue
            except OSError as exc:
                raise SerialError(
                    f"Error escribiendo en {self.port}: {exc}") from exc
            view = view[sent:]
        return len(data)

    def write_line(self, line=""):
        return self.write(line.rstrip("\r\n") + "\n")

    def send_ctrl_c(self):
        return self.write(b"\x03")

    def set_modem_lines(self, dtr=None, rts=None):
        if self.fd is None:
            raise SerialError("Puerto cerrado.")
        packed = fcntl.ioctl(self.fd, termios.TIOCMGET, struct.pack("i", 0))
        bits = struct.unpack("i", packed)[0]
        if dtr is not None:
            bits = bits | termios.TIOCM_DTR if dtr else bits & ~termios.TIOCM_DTR
        if rts is not None:
            bits = bits | termios.TIOCM_RTS if rts else bits & ~termios.TIOCM_RTS
        fcntl.ioctl(self.fd, termios.TIOCMSET, struct.pack("i", bits))

    def reset_board(self):
        """Reinicia el ESP32 con el circuito auto-reset CH340.

        RTS afirmado baja EN; DTR suelto deja GPIO0 en alto para que
        arranque el firmware y no el bootloader serie.
        """
        self.set_modem_lines(dtr=False, rts=True)
        time.sleep(0.12)
        self.set_modem_lines(dtr=False, rts=False)


def do_monitor(port, baud=115200, log_path=None, send=(), reset=False,
               timeout=None, stdin=None, stdout=None):
    """Monitor serie en terminal: RX en vivo, lineas de stdin al MCU.

    Ctrl-C sale limpio. timeout (segundos) es opcional, para pruebas
    y scripts; sin el, corre hasta Ctrl-C.
    """
    stdin = sys.stdin if stdin is None else stdin
    stdout = sys.stdout if stdout is None else stdout
    out = getattr(stdout, "buffer", stdout)
    log_fh = open(log_path, "ab") if log_path else None
    ser = SerialPort(port, baud)
    try:
        ser.open()
    except SerialError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        if log_fh:
            log_fh.close()
        return 1
    print(f"Monitor {port} a {baud} baudios. Escribe comandos y Enter; "
          "Ctrl-C para salir.", file=sys.stderr)
    try:
        if reset:
            try:
                ser.reset_board()
            except OSError as exc:
                print(f"AVISO: no se pudo reiniciar la placa: {exc}",
                      file=sys.stderr)
        for cmd in send:
            ser.write_line(cmd)
            time.sleep(0.15)
        stdin_fd = None
        try:
            stdin_fd = stdin.fileno()
        except (AttributeError, OSError, ValueError):
            stdin_fd = None
        pending = b""
        deadline = None if timeout is None else time.monotonic() + timeout
        while deadline is None or time.monotonic() < deadline:
            watch = [ser.fd] + ([stdin_fd] if stdin_fd is not None else [])
            wait = 0.2
            if deadline is not None:
                wait = min(wait, max(0.0, deadline - time.monotonic()))
            ready, _, _ = select.select(watch, [], [], wait)
            if ser.fd in ready:
                data = ser.read(timeout=0)
                if data:
                    out.write(data)
                    out.flush()
                    if log_fh:
                        log_fh.write(data)
                        log_fh.flush()
            if stdin_fd is not None and stdin_fd in ready:
                chunk = os.read(stdin_fd, 4096)
                if not chunk:
                    stdin_fd = None  # stdin cerrado: seguir escuchando
                else:
                    pending += chunk
                    while b"\n" in pending:
                        line, pending = pending.split(b"\n", 1)
                        ser.write(line.rstrip(b"\r") + b"\n")
    except KeyboardInterrupt:
        print("\nMonitor cerrado.", file=sys.stderr)
    except SerialError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        ser.close()
        if log_fh:
            log_fh.close()
    return 0


# ---------------------------------------------------------------------------
# Calibrador de pantalla (ST7789 240x320 + tactil CST816D capacitivo)
#
# El CST816D es capacitivo absoluto: no hay calibracion resistiva. Lo
# que se corrige es el mapeo tactil (intercambio X/Y y espejos), la
# inversion de color y el orden RGB. El asistente observa como responde
# el firmware instalado -sea marauder, panel, bruce u otro- al tocar
# dos esquinas, deduce el mapeo actual y calcula la correccion inversa.
#
# Limitacion honesta: los firmwares precompilados no leen este perfil
# al arrancar. El perfil y el texto exportado se aplican al recompilar
# cada firmware (tabla de Bruce, formula de Marauder, defines TFT).
# ---------------------------------------------------------------------------

# Esquinas en coordenadas normalizadas (x derecha, y abajo, 0..1).
CORNERS = {
    "superior-izquierda": (0.0, 0.0),
    "superior-derecha": (1.0, 0.0),
    "inferior-derecha": (1.0, 1.0),
    "inferior-izquierda": (0.0, 1.0),
}
CORNER_ALIASES = {
    "si": "superior-izquierda", "tl": "superior-izquierda",
    "sd": "superior-derecha", "tr": "superior-derecha",
    "id": "inferior-derecha", "br": "inferior-derecha",
    "ii": "inferior-izquierda", "bl": "inferior-izquierda",
}
CALIBRATE_FIRMWARES = ("marauder", "panel", "bruce", "otro")
# Rotacion base habitual de cada firmware en esta placa.
DEFAULT_ROTATION = {"marauder": 1, "panel": 0, "bruce": 3, "otro": 0}
# Tabla tactil actual de Bruce en este repo (interface.cpp, rot 0..3):
# (swap_xy, mirror_x, mirror_y) por rotacion.
BRUCE_TABLE_ACTUAL = (
    (False, True, True),
    (True, True, False),
    (False, False, False),
    (True, False, True),
)


def normalize_corner(name):
    key = str(name).strip().lower().replace("_", "-").replace(" ", "-")
    key = CORNER_ALIASES.get(key, key)
    if key not in CORNERS:
        raise ValueError(
            f"Esquina no valida: {name!r}. Usa una de {sorted(CORNERS)} "
            f"(o si/sd/id/ii).")
    return key


def apply_transform(transform, x, y):
    """Aplica (swap_xy, mirror_x, mirror_y) a un punto normalizado.

    Orden definido: primero intercambio X/Y, despues espejos.
    """
    swap_xy, mirror_x, mirror_y = transform
    if swap_xy:
        x, y = y, x
    if mirror_x:
        x = 1.0 - x
    if mirror_y:
        y = 1.0 - y
    return (x, y)


def all_transforms():
    return [(swap, mx, my)
            for swap in (False, True)
            for mx in (False, True)
            for my in (False, True)]


def inverse_transform(transform):
    swap_xy, mirror_x, mirror_y = transform
    if swap_xy:
        return (True, mirror_y, mirror_x)
    return (False, mirror_x, mirror_y)


def compose_transforms(outer, inner):
    """Transformacion equivalente a aplicar inner y despues outer."""
    probes = [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)]
    wanted = [apply_transform(outer, *apply_transform(inner, x, y))
              for x, y in probes]
    for cand in all_transforms():
        if [apply_transform(cand, x, y) for x, y in probes] == wanted:
            return cand
    raise ValueError("No se pudo componer la transformacion.")  # no ocurre


def deduce_mapping(touch_tl_responds, touch_tr_responds):
    """Mapeo actual desde dos toques observados.

    Al tocar la esquina superior izquierda el firmware responde como
    si fuera touch_tl_responds, y al tocar la superior derecha como
    touch_tr_responds. Las 8 transformaciones diedrales dan pares
    distintos, asi que el mapeo queda unicamente determinado.
    """
    tl = normalize_corner(touch_tl_responds)
    tr = normalize_corner(touch_tr_responds)
    for cand in all_transforms():
        if (apply_transform(cand, *CORNERS["superior-izquierda"]) == CORNERS[tl]
                and apply_transform(cand, *CORNERS["superior-derecha"])
                == CORNERS[tr]):
            return cand
    raise ValueError(
        f"Respuestas imposibles: tocar superior-izquierda respondio "
        f"{tl} y superior-derecha respondio {tr}; deben ser esquinas "
        "vecinas. Repite la prueba tocando bien en la esquina.")


def rotation_transform(quarter_turns_cw):
    """Giro de pantalla en cuartos de vuelta en sentido horario."""
    return {
        0: (False, False, False),
        1: (True, True, False),    # (x, y) -> (1-y, x)
        2: (False, True, True),    # (x, y) -> (1-x, 1-y)
        3: (True, False, True),    # (x, y) -> (y, 1-x)
    }[quarter_turns_cw % 4]


def correction_for_rotation(correction, base_rotation, rotation):
    """Correccion equivalente vista desde otra rotacion de pantalla."""
    delta = rotation_transform(rotation - base_rotation)
    return compose_transforms(delta, correction)


def profile_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config")
    return os.path.join(base, APP, "pantalla.json")


def build_profile(firmware, rotation, touch_tl_responds, touch_tr_responds,
                  colors_inverted=False, red_blue_swapped=False,
                  edge_touch_lost=False):
    if firmware not in CALIBRATE_FIRMWARES:
        raise ValueError(f"Firmware no valido: {firmware!r}. "
                         f"Usa uno de {CALIBRATE_FIRMWARES}.")
    if rotation not in (0, 1, 2, 3):
        raise ValueError(f"Rotacion no valida: {rotation!r} (0..3).")
    actual = deduce_mapping(touch_tl_responds, touch_tr_responds)
    correction = inverse_transform(actual)
    return {
        "app": APP,
        "version": VERSION,
        "fecha": datetime.datetime.now().astimezone().isoformat(
            timespec="seconds"),
        "placa": "NiceMCU_32S DEV2.0",
        "pantalla": {"controlador": "ST7789", "ancho": 240, "alto": 320,
                     "tactil": "CST816D"},
        "firmware": firmware,
        "rotacion_base": rotation,
        "observado": {
            "tocar_superior_izquierda_responde":
                normalize_corner(touch_tl_responds),
            "tocar_superior_derecha_responde":
                normalize_corner(touch_tr_responds),
            "colores_invertidos": bool(colors_inverted),
            "rojo_azul_intercambiados": bool(red_blue_swapped),
            "toque_en_bordes_se_pierde": bool(edge_touch_lost),
        },
        "mapeo_actual": {"swap_xy": actual[0], "mirror_x": actual[1],
                         "mirror_y": actual[2]},
        # Correccion a componer despues del mapeo actual.
        "swap_xy": correction[0],
        "mirror_x": correction[1],
        "mirror_y": correction[2],
        # Estado recomendado: la placa de fabrica usa inversion ON y
        # orden RGB; si se observa lo contrario, se recomienda el otro.
        "invert_display": not colors_inverted,
        "rgb_order": "BGR" if red_blue_swapped else "RGB",
        "clamp_bordes": bool(edge_touch_lost),
    }


def save_profile(profile, path=None):
    path = path or profile_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(profile, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return path


def load_profile(path=None):
    path = path or profile_path()
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _bool_cpp(value):
    return "true" if value else "false"


def export_profile(profile):
    """Texto listo para aplicar al recompilar cada firmware."""
    correction = (profile["swap_xy"], profile["mirror_x"],
                  profile["mirror_y"])
    base = profile["rotacion_base"]
    lines = [
        f"Calibracion de pantalla NiceMCU_32S (nicemcu-frijol {VERSION})",
        f"Firmware observado: {profile['firmware']}, "
        f"rotacion base: {base}, fecha: {profile['fecha']}",
        f"Correccion tactil: swap_xy={correction[0]}, "
        f"mirror_x={correction[1]}, mirror_y={correction[2]} "
        "(componer despues del mapeo actual)",
        f"invert_display={profile['invert_display']}, "
        f"rgb_order={profile['rgb_order']}, "
        f"clamp_bordes={profile['clamp_bordes']}",
        "",
        "NOTA: los firmwares precompilados no leen este perfil al",
        "arrancar; estos valores se aplican al recompilar cada uno.",
        "",
        "== Bruce: nicemcu-frijol/bruce-board-nicemcu-32s/interface.cpp ==",
        "// Correccion por rotacion (la calibrada va marcada):",
    ]
    for rot in range(4):
        corr = correction_for_rotation(correction, base, rot)
        mark = "  <-- calibrada" if rot == base else ""
        lines.append(
            f"// rot {rot}: SwapXY={_bool_cpp(corr[0])}, "
            f"MirrorX={_bool_cpp(corr[1])}, MirrorY={_bool_cpp(corr[2])}"
            f"{mark}")
    lines += [
        "// Tabla resultante si tu interface.cpp es el de este repo:",
        "const bool swapXY[4] = {%s};" % ", ".join(
            _bool_cpp(compose_transforms(
                correction_for_rotation(correction, base, rot),
                BRUCE_TABLE_ACTUAL[rot])[0]) for rot in range(4)),
        "const bool mirrorX[4] = {%s};" % ", ".join(
            _bool_cpp(compose_transforms(
                correction_for_rotation(correction, base, rot),
                BRUCE_TABLE_ACTUAL[rot])[1]) for rot in range(4)),
        "const bool mirrorY[4] = {%s};" % ", ".join(
            _bool_cpp(compose_transforms(
                correction_for_rotation(correction, base, rot),
                BRUCE_TABLE_ACTUAL[rot])[2]) for rot in range(4)),
        "",
        "== Marauder: parche/cst816_nicemcu.h (apaisado 320x240) ==",
        "// Tras el mapeo actual (sx = ny; sy = 239 - nx), corregir:",
        "float u = ny / 319.0f, v = (239 - nx) / 239.0f;",
    ]
    if correction[0]:
        lines.append("{ float t = u; u = v; v = t; }  // swap_xy")
    if correction[1]:
        lines.append("u = 1.0f - u;  // mirror_x")
    if correction[2]:
        lines.append("v = 1.0f - v;  // mirror_y")
    if correction == (False, False, False):
        lines.append("// sin correccion: el mapeo ya es correcto")
    lines += [
        "*sx = (uint16_t)(u * 319.0f + 0.5f);",
        "*sy = (uint16_t)(v * 239.0f + 0.5f);",
        "",
        "== Panel / User_Setup (TFT_eSPI) ==",
        f"#define TFT_RGB_ORDER TFT_{profile['rgb_order']}",
        "#define TFT_INVERSION_ON" if profile["invert_display"]
        else "#define TFT_INVERSION_OFF",
    ]
    if profile["clamp_bordes"]:
        lines += [
            "",
            "// Toque en bordes se pierde: recortar al ultimo pixel",
            "// valido (x = min(x, ancho-1), y = min(y, alto-1)).",
        ]
    return "\n".join(lines) + "\n"


def do_calibrate(args, input_fn=input, print_fn=print):
    """CLI calibrate: interactivo o con respuestas por opciones."""
    path = args.out or profile_path()
    if args.show or args.export is not None:
        try:
            profile = load_profile(path)
        except (OSError, ValueError) as exc:
            print_fn(f"ERROR: no hay perfil en {path}: {exc}")
            return 1
        if args.show:
            print_fn(json.dumps(profile, indent=2, ensure_ascii=False))
        if args.export is not None:
            text = export_profile(profile)
            if args.export == "-":
                print_fn(text, end="")
            else:
                with open(args.export, "w", encoding="utf-8") as fh:
                    fh.write(text)
                print_fn(f"Exportado a {args.export}")
        return 0

    def ask(prompt, current, parse):
        if current is not None:
            return current
        return parse(input_fn(prompt).strip())

    def ask_bool(prompt, current):
        if current is not None:
            return current
        answer = input_fn(prompt + " [s/n]: ").strip().lower()
        if answer in ("s", "si", "y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        raise ValueError(f"Respuesta no valida: {answer!r} (s/n).")

    try:
        print_fn("Calibrador de pantalla NiceMCU_32S (ST7789 + CST816D).")
        print_fn("Vale con cualquier firmware instalado: observa la "
                 "placa y responde.")
        firmware = ask(
            f"Firmware instalado {CALIBRATE_FIRMWARES}: ", args.firmware,
            lambda v: v.lower())
        rotation = ask(
            f"Rotacion base [0-3] (habitual {firmware}: "
            f"{DEFAULT_ROTATION.get(firmware, 0)}): ", args.rotation,
            lambda v: DEFAULT_ROTATION.get(firmware, 0) if v == ""
            else int(v))
        print_fn("Toca la esquina SUPERIOR IZQUIERDA de la pantalla y "
                 "mira en que esquina responde el firmware.")
        touch_tl = ask("Respondio en (superior-izquierda/superior-derecha/"
                       "inferior-derecha/inferior-izquierda): ",
                       args.touch_tl, normalize_corner)
        print_fn("Toca ahora la esquina SUPERIOR DERECHA.")
        touch_tr = ask("Respondio en: ", args.touch_tr, normalize_corner)
        inverted = ask_bool("¿Los colores se ven invertidos "
                            "(negativo)?", args.inverted)
        swap_rb = ask_bool("¿El rojo y el azul estan intercambiados?",
                           args.swap_rb)
        edge = ask_bool("¿El toque en los bordes se pierde o no llega?",
                        args.edge_loss)
        profile = build_profile(firmware, rotation, touch_tl, touch_tr,
                                inverted, swap_rb, edge)
    except (ValueError, EOFError) as exc:
        print_fn(f"ERROR: {exc}")
        return 1
    saved = save_profile(profile, path)
    print_fn(f"Perfil guardado en {saved}")
    print_fn(export_profile(profile), end="")
    return 0


# ---------- Visor SD + unzip (igual que Media OS en placa) ----------
def sd_candidates():
    """Montajes probables de SD/USB en Ubuntu."""
    roots=[]
    user=os.environ.get("USER","")
    for base in (f"/media/{user}", f"/run/media/{user}", "/media", "/mnt"):
        try:
            for e in sorted(os.listdir(base)):
                full=os.path.join(base,e)
                if os.path.isdir(full) and full not in roots: roots.append(full)
        except OSError: pass
    return roots

def list_sd(path):
    """[(nombre, es_dir, tamano)] ordenado carpetas primero."""
    out=[]
    for e in os.scandir(path):
        try: size=0 if e.is_dir() else e.stat().st_size
        except OSError: size=0
        out.append((e.name, e.is_dir(), size))
    return sorted(out, key=lambda t:(not t[1], t[0].lower()))

def unzip_sd(zip_path, log=print):
    """Descomprime a <carpeta>/<nombre>/ como el SO. Anti path-traversal,
    CRC verificado por zipfile, sin cifrado. Devuelve (ok, fallos, destino)."""
    import zipfile
    base=os.path.splitext(os.path.basename(zip_path))[0]
    dest=os.path.join(os.path.dirname(os.path.abspath(zip_path)), base)
    os.makedirs(dest, exist_ok=True)
    ok=fail=0
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            name=info.filename.replace("\\","/")
            parts=[x for x in name.split("/") if x not in ("",".","..")]
            if not parts or name.endswith("/"): continue
            if info.flag_bits & 0x1:
                log(f"  SALTA (cifrado): {name}"); fail+=1; continue
            target=os.path.join(dest,*parts)
            if os.path.commonpath([dest,target])!=dest:
                log(f"  SALTA (fuera de destino): {name}"); fail+=1; continue
            try:
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with z.open(info) as src, open(target,"wb") as fh:
                    shutil.copyfileobj(src,fh)  # zipfile verifica CRC al leer
                log(f"  ok {name} ({info.file_size} bytes)"); ok+=1
            except Exception as exc:
                log(f"  FALLO {name}: {exc}"); fail+=1
                try: os.remove(target)
                except OSError: pass
    log(f"UNZIP listo: {ok} ok, {fail} fallos -> {dest}")
    return ok, fail, dest


def cli(argv):
    p = argparse.ArgumentParser(prog=APP, description=__doc__)
    p.add_argument("--version", action="version",
                   version=f"{APP} {VERSION}")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("list")
    sub.add_parser("ports")
    sp = sub.add_parser("verify")
    sp.add_argument("--function", choices=function_keys())
    sp = sub.add_parser("detect")
    sp.add_argument("--port", required=True)
    sp = sub.add_parser("backup")
    sp.add_argument("--port", required=True)
    sp.add_argument("--out", default="factory-ui-respaldo.bin")
    sp = sub.add_parser("flash")
    sp.add_argument("--port", required=True)
    sp.add_argument("--function", required=True, choices=function_keys())
    sp = sub.add_parser("restore")
    sp.add_argument("--port", required=True)
    sp.add_argument("--in", dest="infile", required=True)
    sp = sub.add_parser("monitor", help="Monitor del MCU desde Ubuntu")
    sp.add_argument("--port", required=True)
    sp.add_argument("--baud", type=int, default=115200,
                    choices=sorted(BAUD_RATES))
    sp.add_argument("--log", help="Guardar la salida en este archivo")
    sp.add_argument("--send", action="append", default=[], metavar="CMD",
                    help="Enviar un comando al conectar (repetible)")
    sp.add_argument("--reset", action="store_true",
                    help="Reiniciar la placa al conectar")
    sp.add_argument("--timeout", type=float,
                    help="Salir tras N segundos (scripts/pruebas)")
    sp = sub.add_parser("sd", help="Visor SD: listar y descomprimir ZIP")
    sp.add_argument("accion", choices=("list","unzip"))
    sp.add_argument("ruta", nargs="?", help="Carpeta SD o archivo .zip")
    sp = sub.add_parser("calibrate",
                        help="Calibrar pantalla con cualquier firmware")
    sp.add_argument("--firmware", choices=CALIBRATE_FIRMWARES)
    sp.add_argument("--rotation", type=int, choices=(0, 1, 2, 3))
    sp.add_argument("--touch-tl",
                    help="Esquina que respondio al tocar superior-izquierda")
    sp.add_argument("--touch-tr",
                    help="Esquina que respondio al tocar superior-derecha")
    sp.add_argument("--inverted", action=argparse.BooleanOptionalAction,
                    default=None, help="Colores invertidos si/no")
    sp.add_argument("--swap-rb", action=argparse.BooleanOptionalAction,
                    default=None, help="Rojo/azul intercambiados si/no")
    sp.add_argument("--edge-loss", action=argparse.BooleanOptionalAction,
                    default=None, help="Toque en bordes se pierde si/no")
    sp.add_argument("--out", help="Ruta del perfil JSON "
                    "(defecto: ~/.config/nicemcu-frijol/pantalla.json)")
    sp.add_argument("--show", action="store_true",
                    help="Mostrar el perfil guardado")
    sp.add_argument("--export", nargs="?", const="-", metavar="ARCHIVO",
                    help="Exportar texto para recompilar (sin archivo: "
                         "pantalla)")
    a = p.parse_args(argv)
    try:
        if a.cmd == "list":
            for k, fn in functions().items():
                print(f"{k:10s} {fn['name']} {fn['version']}  "
                      f"{fn['size']} bytes  {fn['desc']}")
            return 0
        if a.cmd == "ports":
            print("\n".join(list_ports()) or "Sin puertos serie.")
            return 0
        if a.cmd == "verify":
            return do_verify(a.function)
        if a.cmd == "detect":
            return do_detect(a.port)
        if a.cmd == "backup":
            return do_backup(a.port, a.out)
        if a.cmd == "flash":
            return do_flash(a.port, a.function)
        if a.cmd == "restore":
            return do_restore(a.port, a.infile)
    except (OSError, ValueError, KeyError) as exc:
        print(f"ERROR: {exc} (¿esta instalado el paquete con sus "
              "firmwares?)", file=sys.stderr)
        return 1
    if a.cmd == "sd":
        try:
            if a.accion=="list":
                ruta=a.ruta or (sd_candidates() or ["."])[0]
                print(ruta)
                for name,isdir,size in list_sd(ruta):
                    print(f"{'[DIR] ' if isdir else '      '}{name}"
                          + ("" if isdir else f"  {size} bytes"))
                return 0
            if not a.ruta: print("Falta el .zip",file=sys.stderr); return 1
            ok,fail,_=unzip_sd(a.ruta)
            return 0 if ok and not fail else 1
        except (OSError,ValueError) as exc:
            print(f"ERROR: {exc}",file=sys.stderr); return 1
    if a.cmd == "monitor":
        return do_monitor(a.port, a.baud, log_path=a.log, send=a.send,
                          reset=a.reset, timeout=a.timeout)
    if a.cmd == "calibrate":
        return do_calibrate(a)
    return None


def gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    BG, PANEL, TEAL, MAG, TXT = (
        "#040a12", "#0a1622", "#00e5c0", "#ff00ff", "#e8fff9")
    try:
        fns = functions()
    except Exception:  # noqa: BLE001 - sin manifest: monitor/calibrar si
        fns = {}
    keys = list(fns)

    root = tk.Tk()
    root.title(f"NiceMCU Frijol {VERSION} - Funciones")
    root.configure(bg=BG)
    root.geometry("780x720")
    root.minsize(660, 600)

    tk.Label(root, text="NICEMCU FRIJOL", bg=BG, fg=TEAL,
             font=("DejaVu Sans", 24, "bold")).pack(pady=(12, 0))
    tk.Label(root, text="FUNCIONES - NiceMCU_32S DEV2.0 (ESP32 clasico)",
             bg=BG, fg=MAG, font=("DejaVu Sans", 10, "bold")).pack()
    tk.Label(root, text="Solo laboratorio y redes propias o autorizadas. "
                        "Flashear reemplaza el firmware actual de la placa.",
             bg=BG, fg=TXT, font=("DejaVu Sans", 9)).pack(pady=(2, 8))

    # --- Selector de funcion ---
    sel = tk.Frame(root, bg=PANEL)
    sel.pack(fill="x", padx=16, pady=6)
    tk.Label(sel, text="Funcion a instalar:", bg=PANEL, fg=TXT,
             font=("DejaVu Sans", 11, "bold")).pack(anchor="w", padx=10, pady=(8, 2))
    fn_var = tk.StringVar(value=keys[0] if keys else "")
    desc_var = tk.StringVar()
    for k in keys:
        fn = fns[k]
        tk.Radiobutton(
            sel, text=f"{fn['name']}  {fn['version']}  ({fn['size']} bytes)",
            variable=fn_var, value=k, bg=PANEL, fg=TXT, selectcolor=BG,
            activebackground=PANEL, activeforeground=TEAL,
            font=("DejaVu Sans", 11),
            command=lambda: desc_var.set(fns[fn_var.get()]["desc"]),
        ).pack(anchor="w", padx=18)
    desc_var.set(fns[keys[0]]["desc"] if keys else
                 "Sin manifest de firmwares: flashear no esta disponible, "
                 "pero el monitor y el calibrador si funcionan.")
    tk.Label(sel, textvariable=desc_var, bg=PANEL, fg=TEAL, wraplength=700,
             justify="left", font=("DejaVu Sans", 9)).pack(
                 anchor="w", padx=10, pady=(4, 8))

    # --- Puerto ---
    frame = tk.Frame(root, bg=PANEL)
    frame.pack(fill="x", padx=16, pady=6)
    tk.Label(frame, text="Puerto serie:", bg=PANEL, fg=TXT).pack(
        side="left", padx=8, pady=8)
    port_var = tk.StringVar()
    combo = ttk.Combobox(frame, textvariable=port_var, width=22)
    combo.pack(side="left", padx=4)

    log_box = tk.Text(root, bg="#02060b", fg=TEAL, height=16,
                      font=("DejaVu Sans Mono", 9), wrap="word")
    log_box.pack(fill="both", expand=True, padx=16, pady=10)

    def log(msg):
        root.after(0, lambda: (log_box.insert("end", str(msg) + "\n"),
                               log_box.see("end")))

    def refresh_ports():
        ports = list_ports()
        combo["values"] = ports
        if ports and not port_var.get():
            port_var.set(ports[0])
        log("Puertos: " + (", ".join(ports) if ports else
                           "ninguno. Conecta la placa con cable de datos."))

    def need_port():
        port = port_var.get().strip()
        if not port:
            messagebox.showwarning("Sin puerto",
                                   "Conecta la placa y elige el puerto.")
            return None
        return port

    def worker(fn):
        def run():
            try:
                fn()
            except Exception as exc:  # noqa: BLE001
                log(f"ERROR: {exc}")
        threading.Thread(target=run, daemon=True).start()

    def on_detect():
        port = need_port()
        if port:
            worker(lambda: do_detect(port, log))

    def on_backup():
        port = need_port()
        if not port:
            return
        out = filedialog.asksaveasfilename(
            title="Guardar respaldo completo (4 MB)",
            initialfile="factory-ui-respaldo.bin",
            defaultextension=".bin", filetypes=[("Binario", "*.bin")])
        if out:
            worker(lambda: do_backup(port, out, log))

    def on_flash():
        port = need_port()
        if not port:
            return
        key = fn_var.get()
        if key not in fns:
            messagebox.showwarning("Sin firmwares",
                                   "No hay manifest de firmwares.")
            return
        fn = fns[key]
        if not messagebox.askyesno(
                "Confirmar flasheo",
                f"Se escribira {fn['name']} {fn['version']} "
                f"({fn['size']} bytes) en {port}, reemplazando el "
                "firmware actual.\n\n¿Ya tienes tu respaldo de 4 MB?\n"
                "¿Continuar?"):
            return
        worker(lambda: do_flash(port, key, log))

    def on_restore():
        port = need_port()
        if not port:
            return
        infile = filedialog.askopenfilename(
            title="Respaldo a restaurar (4 MB exactos)",
            filetypes=[("Binario", "*.bin")])
        if infile:
            worker(lambda: do_restore(port, infile, log))

    def styled_button(parent, text, cmd):
        return tk.Button(parent, text=text, command=cmd, bg=PANEL, fg=TEAL,
                         activebackground=TEAL, activeforeground=BG,
                         font=("DejaVu Sans", 10, "bold"))

    def open_monitor():
        win = tk.Toplevel(root)
        win.title("Monitor MCU - NiceMCU_32S")
        win.configure(bg=BG)
        win.geometry("820x620")
        win.minsize(680, 480)
        state = {"ser": None, "stop": threading.Event()}

        top = tk.Frame(win, bg=PANEL)
        top.pack(fill="x", padx=12, pady=8)
        tk.Label(top, text="Puerto:", bg=PANEL, fg=TXT).pack(
            side="left", padx=6, pady=6)
        mon_port = tk.StringVar(value=port_var.get())
        mon_combo = ttk.Combobox(top, textvariable=mon_port, width=20)
        mon_combo["values"] = list_ports()
        mon_combo.pack(side="left", padx=4)
        tk.Label(top, text="Baudios:", bg=PANEL, fg=TXT).pack(
            side="left", padx=6)
        baud_var = tk.StringVar(value="115200")
        ttk.Combobox(top, textvariable=baud_var, width=10,
                     values=[str(b) for b in sorted(BAUD_RATES)]).pack(
                         side="left", padx=4)
        status = tk.StringVar(value="Desconectado")
        tk.Label(top, textvariable=status, bg=PANEL, fg=MAG).pack(
            side="left", padx=8)

        term = tk.Text(win, bg="#02060b", fg=TEAL,
                       font=("DejaVu Sans Mono", 10), wrap="word")
        term.pack(fill="both", expand=True, padx=12, pady=6)

        def term_write(text):
            def put():
                term.insert("end", text)
                term.see("end")
            win.after(0, put)

        def reader(ser):
            while not state["stop"].is_set():
                try:
                    data = ser.read(timeout=0.2)
                except SerialError as exc:
                    term_write(f"\n[ERROR: {exc}]\n")
                    break
                if data:
                    term_write(data.decode("utf-8", "replace"))

        def disconnect():
            state["stop"].set()
            if state["ser"] is not None:
                state["ser"].close()
                state["ser"] = None
            status.set("Desconectado")
            connect_btn.config(text="Conectar")

        def connect():
            if state["ser"] is not None:
                disconnect()
                return
            port = mon_port.get().strip()
            if not port:
                messagebox.showwarning("Sin puerto",
                                       "Conecta la placa y elige el puerto.",
                                       parent=win)
                return
            try:
                ser = SerialPort(port, int(baud_var.get())).open()
            except (SerialError, ValueError) as exc:
                messagebox.showerror("Monitor", str(exc), parent=win)
                return
            state["ser"] = ser
            state["stop"] = threading.Event()
            status.set(f"Conectado a {port} a {baud_var.get()} baudios")
            connect_btn.config(text="Desconectar")
            term_write(f"[Conectado a {port}]\n")
            threading.Thread(target=reader, args=(ser,),
                             daemon=True).start()

        connect_btn = styled_button(top, "Conectar", connect)
        connect_btn.pack(side="left", padx=6)

        entry_frame = tk.Frame(win, bg=BG)
        entry_frame.pack(fill="x", padx=12, pady=4)
        cmd_var = tk.StringVar()
        entry = tk.Entry(entry_frame, textvariable=cmd_var,
                         bg="#02060b", fg=TXT, insertbackground=TEAL,
                         font=("DejaVu Sans Mono", 10))
        entry.pack(side="left", fill="x", expand=True, padx=(0, 6))

        def send_cmd(cmd=None):
            cmd = cmd_var.get() if cmd is None else cmd
            if state["ser"] is None:
                messagebox.showwarning("Sin conexion",
                                       "Conecta primero el monitor.",
                                       parent=win)
                return
            try:
                state["ser"].write_line(cmd)
            except SerialError as exc:
                messagebox.showerror("Monitor", str(exc), parent=win)
                return
            term_write(f"> {cmd}\n")
            cmd_var.set("")

        entry.bind("<Return>", lambda _e: send_cmd())
        styled_button(entry_frame, "Enviar", send_cmd).pack(side="left")

        quick = tk.Frame(win, bg=BG)
        quick.pack(fill="x", padx=12, pady=2)
        tk.Label(quick, text="Marauder:", bg=BG, fg=TXT).pack(side="left")
        for cmd in MARAUDER_QUICK_COMMANDS:
            styled_button(quick, cmd,
                          lambda c=cmd: send_cmd(c)).pack(
                              side="left", padx=3)
        tk.Label(win, text="Solo laboratorio y redes propias o "
                           "autorizadas.", bg=BG, fg=MAG,
                 font=("DejaVu Sans", 9)).pack(anchor="w", padx=12)

        actions = tk.Frame(win, bg=BG)
        actions.pack(fill="x", padx=12, pady=(4, 12))

        def need_ser():
            if state["ser"] is None:
                messagebox.showwarning("Sin conexion",
                                       "Conecta primero el monitor.",
                                       parent=win)
                return None
            return state["ser"]

        def on_ctrl_c():
            ser = need_ser()
            if ser:
                ser.send_ctrl_c()
                term_write("[Ctrl-C]\n")

        def on_reset():
            ser = need_ser()
            if ser:
                try:
                    ser.reset_board()
                    term_write("[Placa reiniciada]\n")
                except OSError as exc:
                    messagebox.showerror("Reiniciar", str(exc), parent=win)

        def on_save_log():
            out = filedialog.asksaveasfilename(
                parent=win, title="Guardar registro del monitor",
                initialfile="monitor-nicemcu.log",
                defaultextension=".log",
                filetypes=[("Registro", "*.log"), ("Texto", "*.txt")])
            if out:
                with open(out, "w", encoding="utf-8") as fh:
                    fh.write(term.get("1.0", "end"))
                term_write(f"[Registro guardado en {out}]\n")

        for text, cmd in (("Ctrl-C", on_ctrl_c),
                          ("Reiniciar placa", on_reset),
                          ("Limpiar", lambda: term.delete("1.0", "end")),
                          ("Guardar registro", on_save_log)):
            styled_button(actions, text, cmd).pack(
                side="left", padx=4, expand=True, fill="x")

        def on_close():
            disconnect()
            win.destroy()

        win.protocol("WM_DELETE_WINDOW", on_close)
        entry.focus_set()

    def open_calibrate():
        win = tk.Toplevel(root)
        win.title("Calibrar pantalla - NiceMCU_32S")
        win.configure(bg=BG)
        win.geometry("760x680")
        win.minsize(640, 560)
        tk.Label(win, text="CALIBRAR PANTALLA", bg=BG, fg=TEAL,
                 font=("DejaVu Sans", 18, "bold")).pack(pady=(10, 0))
        tk.Label(win, text="Vale con cualquier firmware instalado "
                           "(marauder/panel/bruce/otro). Toca las esquinas "
                           "en la placa y di donde respondio el firmware.",
                 bg=BG, fg=TXT, wraplength=700, justify="left",
                 font=("DejaVu Sans", 10)).pack(padx=16, pady=6)

        form = tk.Frame(win, bg=PANEL)
        form.pack(fill="x", padx=16, pady=6)
        fw_var = tk.StringVar(value="bruce")
        rot_var = tk.StringVar(value=str(DEFAULT_ROTATION["bruce"]))
        tl_var = tk.StringVar(value="superior-izquierda")
        tr_var = tk.StringVar(value="superior-derecha")
        inv_var = tk.BooleanVar(value=False)
        rb_var = tk.BooleanVar(value=False)
        edge_var = tk.BooleanVar(value=False)
        rows = (
            ("Firmware instalado:", fw_var, list(CALIBRATE_FIRMWARES)),
            ("Rotacion base (0-3):", rot_var, ["0", "1", "2", "3"]),
            ("Tocar superior-izquierda respondio en:", tl_var,
             list(CORNERS)),
            ("Tocar superior-derecha respondio en:", tr_var, list(CORNERS)),
        )
        for label, var, values in rows:
            row = tk.Frame(form, bg=PANEL)
            row.pack(fill="x", padx=10, pady=4)
            tk.Label(row, text=label, bg=PANEL, fg=TXT).pack(side="left")
            ttk.Combobox(row, textvariable=var, values=values,
                         width=26, state="readonly").pack(side="right")
        for label, var in (
                ("Los colores se ven invertidos (negativo)", inv_var),
                ("El rojo y el azul estan intercambiados", rb_var),
                ("El toque en los bordes se pierde", edge_var)):
            tk.Checkbutton(form, text=label, variable=var, bg=PANEL,
                           fg=TXT, selectcolor=BG,
                           activebackground=PANEL,
                           activeforeground=TEAL).pack(anchor="w", padx=10)

        result = tk.Text(win, bg="#02060b", fg=TEAL, height=14,
                         font=("DejaVu Sans Mono", 9), wrap="word")
        result.pack(fill="both", expand=True, padx=16, pady=8)

        def show(text):
            result.delete("1.0", "end")
            result.insert("end", text)

        def on_calculate():
            try:
                profile = build_profile(
                    fw_var.get(), int(rot_var.get()), tl_var.get(),
                    tr_var.get(), inv_var.get(), rb_var.get(),
                    edge_var.get())
                path = save_profile(profile)
            except (ValueError, OSError) as exc:
                messagebox.showerror("Calibrar pantalla", str(exc),
                                     parent=win)
                return
            show(f"Perfil guardado en {path}\n\n"
                 + export_profile(profile))
            log(f"Calibracion guardada en {path}")

        def on_show():
            try:
                profile = load_profile()
            except (OSError, ValueError) as exc:
                messagebox.showwarning(
                    "Sin perfil",
                    f"Todavia no hay perfil en {profile_path()}: {exc}",
                    parent=win)
                return
            show(json.dumps(profile, indent=2, ensure_ascii=False)
                 + "\n\n" + export_profile(profile))

        def on_export():
            try:
                profile = load_profile()
            except (OSError, ValueError) as exc:
                messagebox.showwarning("Sin perfil", str(exc), parent=win)
                return
            out = filedialog.asksaveasfilename(
                parent=win, title="Exportar calibracion",
                initialfile="calibracion-pantalla.txt",
                defaultextension=".txt",
                filetypes=[("Texto", "*.txt")])
            if out:
                with open(out, "w", encoding="utf-8") as fh:
                    fh.write(export_profile(profile))
                show(f"Exportado a {out}\n\n" + export_profile(profile))

        btn_row = tk.Frame(win, bg=BG)
        btn_row.pack(fill="x", padx=16, pady=(0, 12))
        for text, cmd in (("Calcular y guardar", on_calculate),
                          ("Ver perfil guardado", on_show),
                          ("Exportar...", on_export)):
            styled_button(btn_row, text, cmd).pack(
                side="left", padx=4, expand=True, fill="x")

    def open_sd():
        win = tk.Toplevel(root)
        win.title("Visor SD - descomprimir como en el SO")
        win.configure(bg=BG); win.geometry("820x620"); win.minsize(680,480)
        state={"path":""}
        top=tk.Frame(win,bg=PANEL); top.pack(fill="x",padx=12,pady=8)
        tk.Label(top,text="SD / carpeta:",bg=PANEL,fg=TXT).pack(side="left",padx=6,pady=6)
        path_var=tk.StringVar()
        combo_sd=ttk.Combobox(top,textvariable=path_var,width=44)
        combo_sd["values"]=sd_candidates(); combo_sd.pack(side="left",padx=4)
        if combo_sd["values"]: path_var.set(combo_sd["values"][0])
        lst=tk.Listbox(win,bg="#02060b",fg=TEAL,font=("DejaVu Sans Mono",10),
                       selectbackground=PANEL,selectforeground=TXT)
        lst.pack(fill="both",expand=True,padx=12,pady=6)
        entries=[]
        def show(path):
            try: items=list_sd(path)
            except OSError as exc:
                messagebox.showerror("Visor SD",str(exc),parent=win); return
            state["path"]=path; path_var.set(path); entries.clear(); lst.delete(0,"end")
            for name,isdir,size in items:
                entries.append((name,isdir))
                lst.insert("end",("[DIR]  " if isdir else "       ")+name
                           +("" if isdir else f"   {size} bytes"))
            log(f"SD: {path} ({len(items)} entradas)")
        def selected():
            sel=lst.curselection()
            return entries[sel[0]] if sel else None
        def on_open(_e=None):
            it=selected()
            if not it: return
            name,isdir=it; full=os.path.join(state["path"],name)
            if isdir: show(full)
            elif name.lower().endswith(".zip"): on_unzip()
        def on_unzip():
            it=selected()
            if not it or it[1] or not it[0].lower().endswith(".zip"):
                messagebox.showwarning("Unzip","Elige un archivo .zip de la SD.",parent=win); return
            full=os.path.join(state["path"],it[0])
            if not messagebox.askyesno("Descomprimir",
                    f"{it[0]} -> {os.path.splitext(full)[0]}/\n¿Continuar?",parent=win): return
            def job():
                unzip_sd(full,log); win.after(0,lambda: show(state["path"]))
            worker(job)
        lst.bind("<Double-Button-1>",on_open)
        row=tk.Frame(win,bg=BG); row.pack(fill="x",padx=12,pady=(0,12))
        for text,cmd in (("Abrir SD/carpeta",lambda: show(path_var.get().strip())),
                         ("Examinar...",lambda: (lambda d: d and show(d))(
                             filedialog.askdirectory(parent=win,title="Carpeta de la SD"))),
                         ("Subir",lambda: show(os.path.dirname(state["path"]) or "/")),
                         ("Descomprimir ZIP",on_unzip),
                         ("Refrescar",lambda: show(state["path"] or path_var.get()))):
            styled_button(row,text,cmd).pack(side="left",padx=4,expand=True,fill="x")
        if path_var.get(): show(path_var.get())


    btns = tk.Frame(root, bg=BG)
    btns.pack(fill="x", padx=16, pady=(0, 4))
    for text, cmd in (("Refrescar puertos", refresh_ports),
                      ("Detectar placa", on_detect),
                      ("Respaldo 4 MB", on_backup),
                      ("Verificar firmwares", lambda: worker(lambda: do_verify(None, log))),
                      ("FLASHEAR FUNCION", on_flash),
                      ("Restaurar respaldo", on_restore)):
        styled_button(btns, text, cmd).pack(
            side="left", padx=4, pady=4, expand=True, fill="x")

    btns2 = tk.Frame(root, bg=BG)
    btns2.pack(fill="x", padx=16, pady=(0, 12))
    for text, cmd in (("Monitor MCU", open_monitor),
                      ("Calibrar pantalla", open_calibrate),
                      ("Visor SD / Unzip", open_sd)):
        styled_button(btns2, text, cmd).pack(
            side="left", padx=4, pady=4, expand=True, fill="x")

    refresh_ports()
    if keys:
        do_verify(None, log)
    root.mainloop()
    return 0


if __name__ == "__main__":
    result = cli(sys.argv[1:])
    if result is None:
        result = gui()
    sys.exit(result)
