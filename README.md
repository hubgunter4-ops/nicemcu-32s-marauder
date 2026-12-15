# Marauder para NiceMCU_32S DEV2.0 — Frijol Edition

ESP32 Marauder v1.21.1 adaptado a la placa **NiceMCU_32S DEV2.0**
(ESP32 clasico D0WD-V3, 4 MB flash, pantalla 2.8" 240x320 ST7789,
tactil capacitivo CST816D por I2C, CH340C USB-C, SD, LED RGB).

> Uso previsto: **solo laboratorio y redes propias o autorizadas.**

![Pantalla de arranque](pantalla-arranque.png)

*Vista previa de la pantalla de arranque (radar neon teal/magenta,
"FRIJOL EDITION"). En la placa la fuente es la pixelada de
TFT_eSPI, asi que se ve parecida, no identica.*

## Estado

- Compilado el 2026-12-15 con arduino-cli, core ESP32 2.0.11,
  placa `esp32:esp32:d32:PartitionScheme=min_spiffs` y las
  librerias en las versiones del CI de Marauder.
- App: 1.590.285 bytes (80% de la particion app0 de 0x1E0000).
- **Verificacion de flash hecha sin placa:** `esptool image-info`
  sobre la app da checksum y hash de validacion correctos, chip
  ESP32, flash 4 MB DIO. El merged trae bootloader en 0x1000
  (magic 0xE9), tabla de particiones en 0x8000 (magic 0x50AA:
  nvs, otadata, app0 0x10000/0x1E0000, app1, spiffs, coredump),
  boot_app0 en 0xE000 y app en 0x10000 (magic 0xE9).
- **Pendiente:** prueba en placa real (pantalla, tactil, SD).

## Ejecutable .deb para Ubuntu (recomendado)

`nicemcu-marauder_1.0.0_all.deb` trae todo junto: ventana grafica
fachera, firmware incluido, esptool integrado, respaldo del
Factory UI, flasheo, restauracion y verificacion. No necesitas
instalar esptool a mano.

```bash
sudo apt install ./nicemcu-marauder_1.0.0_all.deb
nicemcu-marauder
```

Tambien aparece en el menu de aplicaciones como **NiceMCU
Marauder**. Orden seguro en la ventana: **Detectar placa ->
1. Respaldo Factory UI -> 2. Flashear Marauder**. El respaldo se
verifica solo: debe pesar 4.194.304 bytes y muestra su SHA-256.
El paquete incluye regla udev para el CH340, asi que no necesitas
sudo para el puerto serie tras reconectar la placa.

CLI equivalente:

```bash
nicemcu-marauder ports
nicemcu-marauder detect  --port /dev/ttyUSB0
nicemcu-marauder backup  --port /dev/ttyUSB0 --out factory-ui-respaldo.bin
nicemcu-marauder flash   --port /dev/ttyUSB0
nicemcu-marauder restore --port /dev/ttyUSB0 --in factory-ui-respaldo.bin
nicemcu-marauder verify
```

SHA-256 del .deb 1.0.0:
`1edabc0a17c30472447fd972facdbd79417ac0af7c1a6fcad0a596f04e6a8201`

## Tutorial de instalacion manual

### Que necesitas

1. La placa NiceMCU_32S DEV2.0 y un cable USB-C **de datos**.
2. Una computadora con Python 3.
3. El archivo `firmware/marauder-nicemcu-32s-merged.bin` de este repo.

### Paso 1. Instala esptool

```bash
pip install esptool
```

En Linux, si pip se queja del entorno, usa `pipx install esptool`
o un venv. En Windows, en PowerShell o CMD igual: `pip install esptool`.

### Paso 2. Conecta la placa y encuentra el puerto

- Windows: Administrador de dispositivos, busca un puerto **COMx**
  (CH340). Si no aparece, instala el driver CH340 y cambia el
  cable: muchos cables USB-C son solo de carga.
- Linux: `ls /dev/ttyUSB*` suele dar `/dev/ttyUSB0`. Si da
  permiso denegado: `sudo usermod -aG dialout $USER` y re-login.

### Paso 3. Respaldo del Factory UI (obligatorio)

Antes de tocar nada, guarda el firmware de fabrica completo:

```bash
esptool --chip esp32 --port COMx read-flash 0x0 0x400000 factory-ui-respaldo.bin
```

En Linux cambia `COMx` por `/dev/ttyUSB0`. El archivo debe pesar
exactamente **4.194.304 bytes**. Guardalo en dos lugares: con ese
respaldo la placa vuelve a fabrica cuando quieras.

### Paso 4. Flashea Marauder

```bash
esptool --chip esp32 --port COMx write-flash 0x0 firmware/marauder-nicemcu-32s-merged.bin
```

Si se queda en "Connecting..." con puntos: manten presionado el
boton **BOOT** de la placa, pulsa **RST** (o reconecta el USB),
suelta BOOT cuando empiece a escribir. Al terminar, pulsa RST.

Alternativa por partes (offsets verificados):

```bash
esptool --chip esp32 --port COMx write-flash \
  0x1000  firmware/marauder-nicemcu-32s-bootloader.bin \
  0x8000  firmware/marauder-nicemcu-32s-partitions.bin \
  0xe000  firmware/boot_app0.bin \
  0x10000 firmware/marauder-nicemcu-32s-app.bin
```

### Paso 5. Primera prueba (solo tu red)

1. Debe verse la pantalla de arranque de arriba y luego el menu.
2. Toca las cuatro esquinas: el toque debe caer donde tocas.
   Si sale espejado o girado, anotalo: se corrige en el driver.
3. Entra al escaneo WiFi y confirma que aparece **tu** red.
4. Monitor serie a **115200**: debe salir
   `[Touch] CST816D NiceMCU init (SDA33 SCL32 INT36)` y responder
   el CLI de Marauder aunque el tactil falle.
5. Si tienes microSD (FAT32), metela y revisa si la detecta.
   La SD va con pinout hipotetico tipo CYD (VSPI 18/19/23, CS 5),
   todavia sin confirmar en esta placa.

### Volver al Factory UI

```bash
esptool --chip esp32 --port COMx write-flash 0x0 factory-ui-respaldo.bin
```

### Problemas comunes

| Sintoma | Causa probable |
|---------|----------------|
| No aparece puerto COM | Cable solo de carga o falta driver CH340 |
| "Connecting..." infinito | Entra en modo descarga con BOOT + RST |
| Pantalla negra, serie responde | Backlight/pantalla: revisa que sea esta placa exacta |
| Colores raros | Inversion RGB; reporta foto |
| Tactil espejado | Mapeo por corregir en el driver CST816D |
| SD no detectada | Pinout SD aun sin confirmar en esta placa |

## Pinout usado (fuente: fabricante)

Fuente: `NiceMCU-01/NiceMCU-32S-DEV_2.8IPS` commit `d4a4d29`.
Ojo: **no es el pinout CYD**; copiar el perfil CYD deja la
pantalla muerta (ahi DC=2 y BL=27).

| Funcion | GPIO |
|---------|------|
| Pantalla MOSI / SCLK / CS / DC | 13 / 14 / 15 / 12 |
| Reset compartido pantalla+tactil | 2 |
| Backlight | 25 |
| Tactil CST816D SDA / SCL / INT | 33 / 32 / 36 (I2C 0x15) |
| LED RGB | 4 / 16 / 17 |
| Key / VBAT | 35 / 34 |
| SD (hipotesis, sin confirmar) | VSPI 18/19/23, CS 5 |
| GPS (conector I2C) | TX 21, RX 22 |

## Binarios

| Archivo | Bytes | SHA-256 |
|---------|-------|---------|
| firmware/marauder-nicemcu-32s-merged.bin | 1.661.568 | 42df2f4f7a0c10486b0c291fa72d6a180699977f34d79948c6df1d6221b57db4 |
| firmware/marauder-nicemcu-32s-app.bin | 1.596.032 | 0626690f5e5256116ad87c91ddd016c43e3d068cbbee911c4323e00eb656865d |
| firmware/marauder-nicemcu-32s-bootloader.bin | 17.568 | 0fdc7cfec9ebdeabc63484b2569488f60b2100f34b01db323b03372132b0f5f1 |
| firmware/marauder-nicemcu-32s-partitions.bin | 3.072 | 0a8b5720e7b77ff11f1462458c3a509dee79224e5279898f26d6a2e3ae0517b7 |
| firmware/boot_app0.bin | 8.192 | f94c5d786a7a8fab06ac5d10e33bf37711a6697636dc037559ea19cc410a17f0 |

## Como se compilo (para reproducir)

1. Clona `justcallmekoko/ESP32Marauder` (master, v1.21.1).
2. Aplica `parche/nicemcu-marauder.patch` y copia
   `parche/User_Setup_nicemcu_32s.h` a la raiz del repo y a la
   libreria TFT_eSPI, seleccionandolo en `User_Setup_Select.h`.
3. Librerias en las versiones del workflow
   `.github/workflows/build_parallel.yml` (fila CYD Guition):
   TFT_eSPI V2.5.34, NimBLE-Arduino 1.3.8, ArduinoJson v6.18.2,
   etc., y los ajustes de `platform.txt` de ese workflow.
4. Compila:

```bash
arduino-cli compile --fqbn "esp32:esp32:d32:PartitionScheme=min_spiffs" \
  --warnings none \
  --build-property "compiler.cpp.extra_flags=-DMARAUDER_NICEMCU_32S" \
  esp32_marauder
```

La variante `MARAUDER_NICEMCU_32S` reutiliza la geometria de la
CYD Guition y cambia pantalla, tactil, splash y barra de estado.
Detalle en `parche/PARCHE-nicemcu.md`.

## Creditos y licencia

Firmware base: [ESP32 Marauder](https://github.com/justcallmekoko/ESP32Marauder)
de justcallmekoko, con su licencia. Pinout del repo del fabricante
NiceMCU-01. Adaptacion NiceMCU_32S y splash Frijol Edition para
la placa de Manuel.
