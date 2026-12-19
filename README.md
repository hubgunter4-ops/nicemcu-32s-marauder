# NiceMCU_32S — Frijol 2.0.0 (Marauder / Panel ContaIA / Bruce)

Paquete unificado por funciones para la placa **NiceMCU_32S DEV2.0**
(ESP32 clásico D0WD-V3, 4 MB flash, pantalla 2.8" 240×320 ST7789,
táctil CST816D por I2C, CH340C USB-C, SD, LED RGB, BOOT=entrar).

> Uso previsto: **solo laboratorio y redes propias o autorizadas.**

## Descarga e instalación (Ubuntu / HP 205)

El paquete vigente es **`nicemcu-frijol_2.0.0_all.deb`**
(4,669,728 bytes, SHA-256
`63f81586446ee1d1dc0edd91687b82c3561185d895db59e350a7281b78e70e63`).
```bash
sha256sum -c nicemcu-frijol_2.0.0_all.deb.sha256
sudo apt install ./nicemcu-frijol_2.0.0_all.deb
nicemcu-frijol
```

Reemplaza los `.deb` sueltos `nicemcu-marauder` y
`nicemcu-panel-contaia` (Conflicts/Replaces: apt retira los viejos).

## Funciones (selector Tkinter / `--function`)

| Función | Versión | Log de flasheo esperado |
|---|---|---|
| `marauder` | Marauder Frijol 1.3.0 (WiFi/Bluetooth/Paneles/Recon/Sistema, splash Horus, touch CST816D, BOOT=entrar) | `Wrote 1808224 bytes` |
| `panel` | Panel ContaIA 1.0.0 (semáforo contaia.site/academy/api, reloj, WiFi; setup AP `ContaIA-Panel-Setup`) | `Wrote 1021648 bytes` |
| `bruce` | Bruce 1.17 adaptado a la placa | `Wrote 3978208 bytes` |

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

## Bruce en esta placa

Bruce no trae la NiceMCU_32S de fábrica y el binario CYD no sirve
tal cual. La variante de placa está en
`nicemcu-frijol/bruce-board-nicemcu-32s/` (`nicemcu-32s.ini` +
`interface.cpp`): ST7789 MOSI13/SCLK14/CS15/**DC12**/RST2/**BL25**,
touch CST816D SDA33/SCL32/**INT36** (0x15), BOOT=OK, ESP32 clásico
(sin BadUSB nativo, WiFi solo 2.4 GHz). SD CS5/VSPI es hipótesis
heredada. **Estado honesto:** Bruce compila y el paquete se
verificó por dentro (hashes del manifest); aún no se prueba en la
placa real — pantalla, orientación/touch y SD se confirman al
primer flasheo.

## Código en este repo

- `nicemcu-frijol/` — app Tkinter/CLI (`nicemcu-frijol.py`),
  `build-deb.sh`, README del paquete y variante Bruce de la placa.
- `parche/` — parche Marauder para la NiceMCU_32S (recompilar).

Detalle completo: `nicemcu-frijol/README-NICEMCU-FRIJOL.md`.
