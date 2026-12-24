# NiceMCU_32S — Frijol 2.3.0 (Marauder / Panel ContaIA / Bruce / Media OS)

Paquete unificado por funciones para NiceMCU_32S DEV2.0 (ESP32 clásico, ST7789, CST816D, SD).

## Novedades 2.3.0 — Visor SD en el panel

- Botón **«Visor SD / Unzip»** en NiceMCU Frijol: detecta SD montadas (`/media/<usuario>`, `/run/media/<usuario>`), lista archivos/carpetas con tamaño, navega (doble clic, Subir) y **descomprime ZIP igual que Media OS en placa**: a `<carpeta>/<nombre>/`, CRC verificado, anti path-traversal, sin cifrado.
- CLI: `nicemcu-frijol sd list [ruta]` y `nicemcu-frijol sd unzip archivo.zip`.
- Incluye Media OS 1.2.0: deslizar izquierda/derecha pasa de archivo en visor JPG, video MJPEG y menú.

## Instalación (HP 205)

Paquete `nicemcu-frijol_2.3.0_all.deb` (4827778 bytes, SHA-256 `563e0f2dc51f8cfdce80fbea4d57268786f557183dd503ede1b5d2296fa1b442`), en partes base64:

```bash
git pull
cat nicemcu-frijol_2.3.0_all.deb.b64.part* | base64 -d > nicemcu-frijol_2.3.0_all.deb
sha256sum -c nicemcu-frijol_2.3.0_all.deb.sha256
sudo apt install ./nicemcu-frijol_2.3.0_all.deb
nicemcu-frijol
```

## Funciones

| Función | Versión |
|---|---|
| marauder | Marauder Frijol 1.3.0 |
| panel | Panel ContaIA 1.0.0 |
| bruce | Bruce 1.17 adaptado |
| media | Frijol Media OS 1.2.0 (JPG/MJPEG/unzip, deslizar izq/der) |

Flujo: Detectar placa → Respaldo 4 MB → elegir función → FLASHEAR. Flashear reemplaza el firmware actual.
