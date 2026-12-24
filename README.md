# NiceMCU_32S — Frijol 2.5.0 (Marauder / Panel ContaIA / Bruce / Media OS)

Paquete unificado por funciones para NiceMCU_32S DEV2.0 (ESP32 clásico, ST7789, CST816D, SD).

## Novedades 2.5.0 — Manejo directo de la tarjeta (sin calibración táctil)

- Nuevo botón **«Manejo directo MCU»** en el panel: ventana con cruceta **▲▼◀▶**, **OK/Abrir**, **Atrás**, **Swipe ◀/▶ simulado**, Listar, Ping y **Calibración guiada**. También con flechas del teclado, Enter=abrir, Esc=atrás.
- Protocolo serial nuevo en **Frijol Media OS 1.3.0**: `nav up|down|left|right|ok|back|next|prev|swipe-left|swipe-right`, `list`, `ping`, `calibrate`. La placa responde `[state] sel=.. n=.. file=..` y `[file] ..`; funciona en menú, visor JPG y video MJPEG.
- **Calibración guiada**: la placa muestra cruces en las 4 esquinas; tocar cada una reporta `[cal] paso=.. esquina=.. target=.. mapped=.. raw=.. error=..` y el panel guía paso a paso (OK=omitir, Atrás=cancelar).
- CLI: `nicemcu-frijol control --port /dev/ttyUSB0 down ok swipe-left` (acciones: up down left right ok back next prev swipe-left swipe-right list ping calibrate).
- Honesto: el manejo directo requiere la función **media** (Media OS 1.3.0+) en la placa; Marauder/Bruce no aceptan este protocolo (para ellos, Monitor MCU con su CLI).
- Incluye 2.4.0: visor manual JPG/video/ZIP **sin detección automática** de SD (`nicemcu-frijol-visor`), unzip con CRC y anti path-traversal.

## Instalación (HP 205)

Paquete `nicemcu-frijol_2.5.0_all.deb` (5683514 bytes, SHA-256 `c1d0c4e16538f63a132704d61655a72271f50b05d6102d656545a7c6940a7d54`), en partes base64:

```bash
git pull
cat nicemcu-frijol_2.5.0_all.deb.b64.part* | base64 -d > nicemcu-frijol_2.5.0_all.deb
sha256sum -c nicemcu-frijol_2.5.0_all.deb.sha256
sudo apt install ./nicemcu-frijol_2.5.0_all.deb
nicemcu-frijol
```

Luego flashea la función **media** y abre **Manejo directo MCU** → Conectar.

## Funciones instalables en placa

| Función | Versión |
|---|---|
| marauder | Marauder Frijol 1.3.0 |
| panel | Panel ContaIA 1.0.0 |
| bruce | Bruce 1.17 NiceMCU |
| media | Frijol Media OS 1.3.0 (JPG/MJPEG en SD `/media`, unzip en placa, deslizar, manejo directo por serial y calibración guiada; MP4 convertido en PC, sin audio) |

Flashear reemplaza el firmware actual: respaldo completo 4 MB antes desde el panel.
