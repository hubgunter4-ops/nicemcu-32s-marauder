# Marauder Frijol 1.3.0 — Horus + Paneles (NiceMCU_32S)

Version vigente: **1.3.0**. Splash **Horus neon** predeterminado
(barrido + barra teal/magenta); el cachorro FrijolosoEdition queda
como alterna historica, sin borrar.

## Menu separado por categorias

- **WiFi**: Sniffers / Scanners / Attacks / General (existentes) +
  Panel Canales 2.4 + Panel Red Defensiva.
- **Bluetooth**: Sniffers / Attacks (existentes) + Panel BLE Defensivo.
- **Paneles**: ContaIA, Reloj NTP, Canales 2.4, Red Defensiva,
  BLE Defensivo, Sistema/SD, Frijoloso, Sensores I2C,
  Modulos CC1101/LoRa/NFC, Calibracion Touch, Ayuda, Acerca de.
- **Recon**: WiFi/BLE existentes.
- **Sistema**: actualizacion, archivos, brillo, info, ajustes,
  Panel Sistema/SD, calibracion, ayuda, acerca de.
- **Reboot**.

## Navegacion

- Tocar una fila entra directo. Mantener tercio superior/inferior
  desplaza con repeticion. Deslizar arriba/abajo cambia de pagina,
  deslizar derecha regresa. Tocar el banner pagina arriba; el borde
  inferior, pagina abajo. La lista gira al final (wrap), muestra
  contador posicion/total y barra de desplazamiento, y recuerda
  donde estabas al volver. BOOT corto entra, BOOT largo regresa.
  Un scroll nunca selecciona por accidente.

## Paneles

Defensivos y de utilidad, con datos reales o aviso honesto:
canales 1-13 con recomendado 1/6/11; red defensiva con linea base
en NVS (AP nuevos, SSID gemelos, abiertas); BLE con aviso de
rastreadores; ContaIA mide conexion TCP al puerto 443 de
contaia.site, academy.contaia.site y api.contaia.site usando el
WiFi guardado en la placa (ninguna clave va en el firmware);
reloj NTP America/Mexico_City; sistema/SD; sensores I2C
(SDA33/SCL32, BME280 0x76/0x77); modulos CC1101/LoRa/NFC como
"no detectado" con cableado, sin datos inventados.

## Flasheo

Instala el .deb y flashea desde la ventana o CLI. Al flashear debe
decir **Wrote 1808224 bytes**. Merged 1.808.224 bytes,
SHA-256 `80568761e029c327736ef99ff67d3c98123c5a53fb6ed2f38da873dab244a85d`.
App 1.736.945 bytes (88% de la particion de 1.966.080).

---

---

# Historial


ESP32 Marauder v1.21.1 adaptado a la placa **NiceMCU_32S DEV2.0**
(ESP32 clasico D0WD-V3, 4 MB flash, pantalla 2.8" 240x320 ST7789,
tactil capacitivo CST816D por I2C, CH340C USB-C, SD, LED RGB).

> Uso previsto: **solo laboratorio y redes propias o autorizadas.**

## Release anterior: 1.2.0

**`nicemcu-marauder_1.2.0_all.deb.b64`** (en la raiz de `main`) — splash cachorro
FrijolosoEdition predeterminado, touch espejado y BOOT = entrar.
Decodificar e instalar como se indica abajo.

## Splash anterior: el cachorro FrijolosoEdition (alterna en 1.3.0)

El splash **predeterminado** es el **cachorro neon teal sobre negro**
con el texto **FrijolosoEdition**, revelado por barrido y barra de
carga teal a magenta. Es el que trae el firmware vigente y el .deb
1.2.0.

Las imagenes anteriores quedan como **alternas**, no como
predeterminadas:

- **Horus neon** — alterna.
- **Tiburon / radar neon** — alterna (la de las primeras versiones).

## Estado

- Placa encendida y probada en mano de Manuel (2026-12-17):
  respaldo Factory UI de exactamente **4.194.304 bytes** hecho
  antes de flashear, Marauder corriendo en la placa.
- Tactil CST816D corregido: ejes espejados (`x = 239 - x`,
  `y = 319 - y`) para que el toque caiga donde se ve.
- Navegacion: desplazamiento con el tactil (tercio superior sube,
  tercio inferior baja) y **boton BOOT (GPIO0) para entrar** a la
  opcion seleccionada. RST no puede ser OK: es reset por hardware
  (pin EN) y reinicia la placa.
- Compilado con arduino-cli, core ESP32 2.0.11, placa
  `esp32:esp32:d32:PartitionScheme=min_spiffs`.

## Ejecutable .deb para Ubuntu (recomendado)

`nicemcu-marauder_1.2.0_all.deb` trae todo junto: ventana grafica,
firmware FrijolosoEdition incluido (cachorro predeterminado,
BOOT = entrar), esptool integrado, respaldo del Factory UI,
flasheo, restauracion y verificacion.

En este repo el .deb va en base64 (la API de GitHub solo acepta
texto UTF-8):

```bash
base64 -d nicemcu-marauder_1.2.0_all.deb.b64 > nicemcu-marauder_1.2.0_all.deb
sudo apt install ./nicemcu-marauder_1.2.0_all.deb
nicemcu-marauder
```

Orden seguro en la ventana: **Detectar placa ->
1. Respaldo Factory UI -> 2. Flashear Marauder**. El respaldo debe
pesar 4.194.304 bytes. Al flashear, el registro debe decir
**1778224 bytes** (firmware vigente); si dice 1661568, es el
firmware viejo pre-Horus.

SHA-256 del .deb 1.2.0:
`f6cd9d04c845d8f44e82e0c7e3a1eeac8008a24a1012d4e175daaa4ae75aded0`

La **release vigente es la 1.2.0**, en la **raiz de `main`**
(fuera de `releases/`). El .deb 1.0.0 (radar) fue borrado del
repo; la 1.1.0 queda en `releases/` como historico.

## Firmware vigente

El binario vigente va en base64 en `firmware/`:

```bash
cd firmware
base64 -d marauder-nicemcu-32s-merged.bin.b64 > marauder-nicemcu-32s-merged.bin
sha256sum marauder-nicemcu-32s-merged.bin
```

| Archivo | Bytes | SHA-256 |
|---------|-------|---------|
| firmware/marauder-nicemcu-32s-merged.bin (decodificado) | 1.778.224 | 550f41512b8be8cee107721a3a0846b117f8209b6469c9845e2ad2ea6fb0a9c3 |

Ojo: el `firmware/marauder-nicemcu-32s-merged.bin` directo que
sigue en el repo es el viejo pre-Horus (1.661.568 bytes); el bueno
y vigente es el `.b64`. Reemplazar el .bin directo requiere subida
por la web de GitHub.

## Tutorial de instalacion manual

### Que necesitas

1. La placa NiceMCU_32S DEV2.0 y un cable USB-C **de datos**.
2. Una computadora con Python 3.
3. El firmware decodificado de arriba.

### Paso 1. Instala esptool

En Ubuntu 24.04 `pip install esptool` truena por PEP 668; usa el
.deb de arriba (recomendado), `pipx install esptool` o un venv.

### Paso 2. Conecta la placa y encuentra el puerto

- Windows: Administrador de dispositivos, puerto **COMx** (CH340).
- Linux: `ls /dev/ttyUSB*` suele dar `/dev/ttyUSB0`. Si da permiso
  denegado: `sudo usermod -aG dialout $USER` y re-login.

El ESP32 clasico no tiene USB nativo: el USB-C va a un puente
CH340C (`1a86:7523`) y eso es lo unico que ve la computadora.

### Paso 3. Respaldo del Factory UI (obligatorio)

```bash
esptool --chip esp32 --port /dev/ttyUSB0 read-flash 0x0 0x400000 factory-ui-respaldo.bin
```

El archivo debe pesar exactamente **4.194.304 bytes**. Guardalo en
dos lugares: con ese respaldo la placa vuelve a fabrica cuando
quieras. La microSD no sirve para flashear, solo para datos.

### Paso 4. Flashea Marauder

```bash
esptool --chip esp32 --port /dev/ttyUSB0 write-flash 0x0 marauder-nicemcu-32s-merged.bin
```

Si se queda en "Connecting...": manten presionado **BOOT**, pulsa
**RST**, suelta BOOT cuando empiece a escribir. Al terminar, pulsa
RST. La pantalla se apaga durante la lectura/escritura de flash:
es normal, el firmware no esta corriendo en modo descarga.

### Paso 5. Primera prueba (solo tu red)

1. Debe verse el splash del cachorro **FrijolosoEdition** con su
   animacion de carga y luego el menu.
2. Desplazate con el tactil y entra a una opcion con **BOOT**.
3. Entra al escaneo WiFi y confirma que aparece **tu** red.
4. Monitor serie a **115200**: debe salir
   `[Touch] CST816D NiceMCU init (SDA33 SCL32 INT36)`.

### Volver al Factory UI

```bash
esptool --chip esp32 --port /dev/ttyUSB0 write-flash 0x0 factory-ui-respaldo.bin
```

### Problemas comunes

| Sintoma | Causa probable |
|---------|----------------|
| No aparece puerto COM | Cable solo de carga o falta driver CH340 |
| "Connecting..." infinito | Entra en modo descarga con BOOT + RST |
| Splash radar viejo | Flasheaste el firmware viejo (1661568 bytes); usa el .deb 1.2.0 |
| Tocar no entra | Entrar es con BOOT; el tactil solo desplaza |
| Pantalla apagada al flashear | Normal en modo descarga |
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
| BOOT (entrar / OK) | 0 |
| SD (hipotesis, sin confirmar) | VSPI 18/19/23, CS 5 |
| GPS (conector I2C) | TX 21, RX 22 |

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
NiceMCU-01. Adaptacion NiceMCU_32S y splash FrijolosoEdition para
la placa de Manuel.
