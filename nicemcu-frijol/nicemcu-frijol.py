#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NiceMCU Frijol - selector unificado de funciones para NiceMCU_32S DEV2.0.
Integra los .deb concluidos (Marauder Frijol 1.3.0, Panel ContaIA 1.0.0)
y Bruce 1.17 adaptado a la placa, con seleccion desde Tkinter.

Sin argumentos abre la ventana grafica. CLI:
  nicemcu-frijol list
  nicemcu-frijol verify [--function marauder|panel|bruce]
  nicemcu-frijol ports
  nicemcu-frijol detect  --port /dev/ttyUSB0
  nicemcu-frijol backup  --port /dev/ttyUSB0 [--out respaldo.bin]
  nicemcu-frijol flash   --port /dev/ttyUSB0 --function marauder|panel|bruce
  nicemcu-frijol restore --port /dev/ttyUSB0 --in respaldo.bin
Uso previsto: solo laboratorio y redes propias o autorizadas.
"""
import argparse
import glob
import hashlib
import json
import os
import subprocess
import sys
import threading

APP = "nicemcu-frijol"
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


def cli(argv):
    p = argparse.ArgumentParser(prog=APP, description=__doc__)
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("list")
    sub.add_parser("ports")
    sp = sub.add_parser("verify")
    sp.add_argument("--function", choices=list(functions()))
    sp = sub.add_parser("detect")
    sp.add_argument("--port", required=True)
    sp = sub.add_parser("backup")
    sp.add_argument("--port", required=True)
    sp.add_argument("--out", default="factory-ui-respaldo.bin")
    sp = sub.add_parser("flash")
    sp.add_argument("--port", required=True)
    sp.add_argument("--function", required=True, choices=list(functions()))
    sp = sub.add_parser("restore")
    sp.add_argument("--port", required=True)
    sp.add_argument("--in", dest="infile", required=True)
    a = p.parse_args(argv)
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
    return None


def gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    BG, PANEL, TEAL, MAG, TXT = (
        "#040a12", "#0a1622", "#00e5c0", "#ff00ff", "#e8fff9")
    fns = functions()
    keys = list(fns)

    root = tk.Tk()
    root.title("NiceMCU Frijol - Funciones")
    root.configure(bg=BG)
    root.geometry("780x680")
    root.minsize(660, 560)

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
    fn_var = tk.StringVar(value=keys[0])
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
    desc_var.set(fns[keys[0]]["desc"])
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

    btns = tk.Frame(root, bg=BG)
    btns.pack(fill="x", padx=16, pady=(0, 12))
    for text, cmd in (("Refrescar puertos", refresh_ports),
                      ("Detectar placa", on_detect),
                      ("Respaldo 4 MB", on_backup),
                      ("Verificar firmwares", lambda: worker(lambda: do_verify(None, log))),
                      ("FLASHEAR FUNCION", on_flash),
                      ("Restaurar respaldo", on_restore)):
        tk.Button(btns, text=text, command=cmd, bg=PANEL, fg=TEAL,
                  activebackground=TEAL, activeforeground=BG,
                  font=("DejaVu Sans", 10, "bold")).pack(
                      side="left", padx=4, pady=4, expand=True, fill="x")

    refresh_ports()
    do_verify(None, log)
    root.mainloop()
    return 0


if __name__ == "__main__":
    result = cli(sys.argv[1:])
    if result is None:
        result = gui()
    sys.exit(result)
