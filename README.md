# NiceMCU_32S — Frijol 2.1.0 (Marauder / Panel ContaIA / Bruce)

Paquete unificado por funciones para la placa **NiceMCU_32S DEV2.0**
(ESP32 clásico D0WD-V3, 4 MB flash, pantalla 2.8" 240×320 ST7789,
táctil CST816D por I2C, CH340C USB-C, SD, LED RGB, BOOT=entrar).

> Uso previsto: **solo laboratorio y redes propias o autorizadas.**

## Descarga e instalación (Ubuntu / HP 205)

El paquete vigente es **`nicemcu-frijol_2.1.0_all.deb`**
(4,678,556 bytes, SHA-256
`be4bea6ae35b9181131e20baafe58eaea519cb52ffdb037d4bb1a4673b7b84b6`).
```bash
sha256sum -c nicemcu-frijol_2.1.0_all.deb.sha256
sudo apt install ./nicemcu-frijol_2.1.0_all.deb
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

Flujo seguro en la ventana Tkinter: **Detectar placa → Respaldo
4 MB** (exactamente 4,194,304 bytes) → elegir función →
**FLASHEAR FUNCION**. Para volver: flashea otra función o
**Restaurar respaldo**.

CLI equivalente:

```bash
nicemcu-frijol list
nicemcu-frijol verify
nicemcu-frijol flash --port /dev/ttyUSB0 --function bruce
```

## Monitor del MCU desde Ubuntu (nuevo en 2.1.0)

Botón **Monitor MCU** en la ventana principal, o por CLI
`nicemcu-frijol monitor --port /dev/ttyUSB0 [--baud 115200]
[--log archivo] [--send CMD ...] [--reset]`: salida serial en vivo,
envío de comandos, Ctrl-C limpio, registro a archivo, reinicio de la
placa por DTR/RTS y comandos rápidos de Marauder (`help`, `scanap`,
`list -a`, `stopscan`). Solo biblioteca estándar de Python.

## Calibrar pantalla con cualquier firmware (nuevo en 2.1.0)

Botón **Calibrar pantalla**, o `nicemcu-frijol calibrate`
(interactivo o con opciones `--firmware`, `--touch-tl`, `--touch-tr`,
`--inverted/--no-inverted`, `--swap-rb/--no-swap-rb`,
`--edge-loss/--no-edge-loss`; `--show` y `--export` para el perfil
guardado en `~/.config/nicemcu-frijol/pantalla.json`). Tocas las
esquinas superior izquierda y derecha, dices dónde respondió el
firmware instalado (marauder/panel/bruce/otro) y calcula la
corrección de mapeo del CST816D, inversión y orden RGB, con
exportación para Bruce, Marauder y Panel/User_Setup.

**Limitación honesta:** los firmwares precompilados no leen el perfil
al arrancar; los valores exportados se aplican al recompilar cada
firmware. Los tres firmwares y el esptool vendorizado de la 2.1.0 son
exactamente los de la 2.0.1; solo cambian la app, el control del
paquete y la documentación.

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
- `tests/` — pruebas del monitor (pty) y del calibrador
  (`python3 -m unittest discover -s tests`).
- `parche/` — parche Marauder para la NiceMCU_32S (recompilar).
- [`GUIA-MARAUDER.md`](GUIA-MARAUDER.md) — guía rápida de
  Marauder en esta placa: opciones WiFi/BLE, paneles, comandos
  del monitor desde Ubuntu y flujo defensivo.

Detalle completo: `nicemcu-frijol/README-NICEMCU-FRIJOL.md`.
