# NiceMCU_32S — Frijol 2.2.2 (Marauder / Panel ContaIA / Bruce / Media OS)

Paquete unificado por funciones para NiceMCU_32S DEV2.0 (ESP32 clásico, ST7789, CST816D, SD).

## Novedades 2.2.2 — deslizar para pasar archivo

- **Frijol Media OS 1.2.0**: deslizar **izquierda = siguiente**, **derecha = anterior** en visor JPG, video MJPEG y menú (salta ZIP al pasar). Toque/BOOT sale del visor o abre en menú. Umbral 40 px.
- JPG + MJPEG (~12 fps) desde SD `/media`, unzip en placa. MP4/H.264 no va directo sin PSRAM: convertir en PC a MJPEG 320×240. Sin audio.
- Compilado verde: Flash 417,452 B (13.3%), RAM 81,316 B (24.8%). Merged 483,392 B, SHA-256 `42df9ef8517112d73c094f569f639dbc2ffc228604e2f55b8d259eea5ccdca6a`.
- Sin probar aún en placa real el gesto (orientación táctil espejada: si sale invertido, se corrige el signo).

## Instalación (HP 205)

Paquete vigente `nicemcu-frijol_2.2.2_all.deb` (4824668 bytes, SHA-256 `7885b9f85fc81e7ec47823b5a3624b00da92b528acd6ab9a3df99f7fb73d4254`), en partes base64 en este repo:

```bash
git pull
cat nicemcu-frijol_2.2.2_all.deb.b64.part* | base64 -d > nicemcu-frijol_2.2.2_all.deb
sha256sum -c nicemcu-frijol_2.2.2_all.deb.sha256
sudo apt install ./nicemcu-frijol_2.2.2_all.deb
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
