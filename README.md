# NiceMCU_32S — Frijol 2.2.1 (Marauder / Panel ContaIA / Bruce / Media OS)

Paquete unificado por funciones para la placa **NiceMCU_32S DEV2.0**
(ESP32 clásico D0WD-V3, 4 MB flash, pantalla 2.8" 240×320 ST7789,
táctil CST816D por I2C, CH340C USB-C, SD, LED RGB, BOOT=entrar).

> Uso previsto: **solo laboratorio y redes propias o autorizadas.**

## Novedades 2.2.0

- Nueva función instalable **`media` — Frijol Media OS 1.1.1**:
  visor JPG y reproductor de video MJPEG (~12 fps) desde la SD en
  `/media`, con **unzip dentro del firmware** (tocar un `.zip` lo
  descomprime a `/media/<nombre>/`, stored + deflate, CRC32 por
  archivo, anti path-traversal; sin zip64 ni cifrado).
  MP4/H.264 **no** va directo en el ESP32 clásico sin PSRAM: se
  convierte antes en la PC a MJPEG 320×240. Sin audio en esta versión.
- **Arreglo de permisos del .deb:** la 2.1.0 traía carpetas
  `drwxrwx---` de root y sin root la app no leía
  `/usr/share/nicemcu-frijol/firmware/manifest.json`
  (`ERROR: [Errno 13] Permission denied`). La 2.2.0 instala
  directorios 755, archivos 644 y binario 755; verificado como
  usuario sin privilegios: `list` muestra las 4 funciones y
  `verify --function media` pasa.

## Descarga e instalación (Ubuntu / HP 205)

El paquete vigente es **`nicemcu-frijol_2.2.1_all.deb`**
(4,820,062 bytes, SHA-256
`2eea09e3cc2cfa2da1fe05ebe47d685da842385e0f531fa2fba3301956d528bb`).

En este repo el `.deb` va en partes base64
(`nicemcu-frijol_2.2.1_all.deb.b64.part00` … `part07`) por el límite
de tamaño de subida. Tras `git pull`, reconstrúyelo y verifica:

```bash
git pull
cat nicemcu-frijol_2.2.1_all.deb.b64.part* | base64 -d > nicemcu-frijol_2.2.1_all.deb
sha256sum -c nicemcu-frijol_2.2.1_all.deb.sha256
sudo apt install ./nicemcu-frijol_2.2.1_all.deb
nicemcu-frijol
```

Reemplaza los `.deb` sueltos `nicemcu-marauder` y
`nicemcu-panel-contaia` (Conflicts/Replaces: apt retira los viejos).

## Funciones (selector Tkinter / `--function`)

| Función | Versión | Log de flasheo esperado |
|---|---|---|
| `marauder` | Marauder Frijol 1.3.0 (WiFi/Bluetooth/Paneles/Recon/Sistema, splash Horus, touch CST816D, BOOT=entrar) | `Wrote 1808224 bytes` |
| `panel` | Panel ContaIA 1.0.0 (semáforo contaia.site/academy/api, reloj, WiFi; setup AP `ContaIA-Panel-Setup`) | `Wrote 1021648 bytes` |
| `bruce` | Bruce 1.17 adaptado a la placa | `Wrote 3979008 bytes` |
| `media` | Frijol Media OS 1.1.1 (JPG/MJPEG desde SD `/media`, unzip en placa) | `Wrote 467552 bytes` |

Flujo seguro en la ventana Tkinter: **Detectar placa → Respaldo
4 MB** (exactamente 4,194,304 bytes) → elegir función →
**FLASHEAR FUNCION**. Flashear reemplaza el firmware actual de la
placa. Para volver: flashea otra función o **Restaurar respaldo**.

CLI equivalente:

```bash
nicemcu-frijol list
nicemcu-frijol verify
nicemcu-frijol verify --function media
nicemcu-frijol flash --port /dev/ttyUSB0 --function media
```

## Frijol Media OS 1.1.1 (nuevo en 2.2.0)

Interfaz 320×240 apaisada: menú de `/media` en la SD (JPG, MJPEG,
ZIP), tocar selecciona y tocar de nuevo o BOOT abre; visor JPG y
video MJPEG a pantalla completa (tocar/BOOT sale); tocar un `.zip`
lo descomprime en la propia placa a `/media/<nombre>/` y reporta
«UNZIP listo / N ok, N fallos».

**Limitaciones honestas:** MP4/H.264 no se reproduce directo
(ESP32 clásico sin PSRAM); convierte el MP4 en la PC a MJPEG
320×240 antes de copiarlo a la SD. Sin audio en esta versión.
Sin probar aún en placa real: orientación táctil y colores se
confirman al primer arranque.

## Monitor del MCU desde Ubuntu (desde 2.1.0)

Botón **Monitor MCU** en la ventana principal, o por CLI
`nicemcu-frijol monitor --port /dev/ttyUSB0 [--baud 115200]
[--log archivo] [--send CMD ...] [--reset]`: salida serial en vivo,
envío de comandos, Ctrl-C limpio, registro a archivo, reinicio de la
placa por DTR/RTS y comandos rápidos de Marauder (`help`, `scanap`,
`list -a`, `stopscan`). Solo biblioteca estándar de Python.

## Calibrar pantalla con cualquier firmware (desde 2.1.0)

Botón **Calibrar pantalla**, o `nicemcu-frijol calibrate`
(interactivo o con opciones `--firmware`, `--touch-tl`, `--touch-tr`,
`--inverted/--no-inverted`, `--swap-rb/--no-swap-rb`,
`--edge-loss/--no-edge-loss`; `--show` y `--export` para el perfil
guardado en `~/.config/nicemcu-frijol/pantalla.json`). Tocas las
esquinas superior izquierda y derecha, dices dónde respondió el
firmware instalado (marauder/panel/bruce/media/otro) y calcula la
corrección de mapeo del CST816D, inversión y orden RGB, con
exportación para Bruce, Marauder y Panel/User_Setup.

**Limitación honesta:** los firmwares precompilados no leen el perfil
al arrancar; los valores exportados se aplican al recompilar cada
firmware.

## Bruce en esta placa

Bruce no trae la NiceMCU_32S de fábrica y el binario CYD no sirve
tal cual. La variante de placa está en
`nicemcu-frijol/bruce-board-nicemcu-32s/` (`nicemcu-32s.ini` +
`interface.cpp`): ST7789 MOSI13/SCLK14/CS15/**DC12**/RST2/**BL25**,
touch CST816D SDA33/SCL32/**INT36** (0x15), BOOT=OK, ESP32 clásico
(sin BadUSB nativo, WiFi solo 2.4 GHz). SD CS5/VSPI confirmado en placa con SD de 256 GB en exFAT.
**Estado:** Bruce 2.0.1 probado en placa por Manuel (2026-12-19) y
pasa: corrige los reinicios al ejecutar opciones (listado topado a
400 entradas, View File 48 KB/600 líneas, touch un toque = una
pulsación). Los parches Bruce de la 2.0.1 están en
`nicemcu-frijol/bruce-patches/` (`sd_functions.cpp`, `touch.cpp`).

## Código en este repo

- `nicemcu-frijol/` — app Tkinter/CLI (`nicemcu-frijol.py`),
  `build-deb.sh`, README del paquete y variante Bruce de la placa.
- `docs/evidencia-nicemcu-frijol-2.2.0.md` — evidencia de la 2.2.0
  (arreglo de permisos, función `media`, SHA del .deb).
- `tests/` — pruebas del monitor (pty) y del calibrador
  (`python3 -m unittest discover -s tests`).
- `parche/` — parche Marauder para la NiceMCU_32S (recompilar).
- [`GUIA-MARAUDER.md`](GUIA-MARAUDER.md) — guía rápida de
  Marauder en esta placa: opciones WiFi/BLE, paneles, comandos
  del monitor desde Ubuntu y flujo defensivo.

Detalle completo: `nicemcu-frijol/README-NICEMCU-FRIJOL.md`.

## 2.2.1 — corrección pantalla Media OS

La 1.1 salía **pantalla azul/blanca sin texto** en placa: pines correctos
(MOSI 13, SCLK 14, CS 15, DC 12, RST 2, BL 25, inversión ON), pero faltaba
`LOAD_GLCD` (sin fuente, `drawString` no dibuja) y el SPI iba a 40 MHz.
La 1.1.1 usa el setup idéntico a Marauder/Panel: `LOAD_GLCD`+FONT2/4,
`TOUCH_CS=-1`, SPI 24 MHz, y splash antes de montar la SD.
