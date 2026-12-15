# Parche NiceMCU para ESP32 Marauder (sin aplicar todavia)

Estado: **preparado, no aplicado ni compilado.** La revision de
seguridad de esta sesion bloqueo procesar/compilar el arbol clonado
de Marauder sin palabra explicita de Manuel. Este documento deja
los cambios exactos listos para aplicar en cuanto autorice.

Base: justcallmekoko/ESP32Marauder (upstream vivo). Marauder ya
tiene ruta de tactil capacitivo I2C (`HAS_CAP_TOUCH`, driver
ft6336.h para la placa Pancake) y define placas por flags en
`esp32_marauder/configs.h` + un `User_Setup_*.h` por placa elegido
en `User_Setup_Select.h`. El perfil NiceMCU sigue ese mismo patron.

## 1. Archivo nuevo en la raiz del repo

Copiar `User_Setup_nicemcu_32s.h` (entregado junto a este parche)
a la raiz del repo Marauder, junto a los demas `User_Setup_*.h`.

## 2. User_Setup_Select.h

Agregar la linea comentada junto a las demas placas y descomentar
solo esa al compilar para NiceMCU:

```cpp
#include <User_Setup_nicemcu_32s.h>
```

## 3. esp32_marauder/configs.h

Agregar una variante nueva, copiando la estructura de la variante
CYD Guition / Pancake segun corresponda, con estos flags:

- Nombre sugerido: `MARAUDER_NICEMCU_32S`
- `HAS_SCREEN` si, pantalla 240x320 ST7789 (apaisado 320x240)
- `HAS_CAP_TOUCH` si (tactil I2C, no XPT2046 SPI)
- Sin `HAS_CYD_TOUCH` (eso es el XPT2046 resistivo por SPI)
- `HAS_SD`: **NO CONFIRMADO**. Dejar desactivado en el primer
  build. La SD de esta placa no esta confirmada en el codigo de
  fabrica (ver README). Activar solo tras verificar pines en
  hardware (hipotesis CYD: VSPI 18/19/23 con CS 5, sin confirmar).
- Sin GPS, sin bateria, sin LED de estado en GPIO de la placa
  oficial. LED RGB en GPIO4/16/17 y Key en GPIO35 quedan libres
  para una segunda iteracion.
- Flash 4 MB, sin PSRAM: usar el esquema de particiones de 4 MB
  que ya use la variante CYD equivalente. Verificar el nombre
  exacto del esquema en el workflow de CI / installer targets
  antes de compilar; no inventarlo.

## 4. Tactil CST816D

- Copiar `cst816_nicemcu.h` a `esp32_marauder/` junto a `ft6336.h`.
- En `Display.cpp`, en la ruta `HAS_CAP_TOUCH` de
  `Display::updateTouch()`, agregar la rama NiceMCU llamando a
  `nicemcu_touch::read_landscape(x, y)` y devolviendo 1 si hay dedo.
- En la inicializacion de pantalla/tactil, llamar a
  `nicemcu_touch::begin()` (I2C SDA 33 / SCL 32 a 400 kHz).
- No inicializar XPT2046 ni su bus SPI de tactil en esta variante.
- Ojo con el reset compartido GPIO2: TFT_eSPI lo pulsa como
  TFT_RST al iniciar; el driver de tactil no debe repetir el pulso
  o reinicia el panel.

## 5. Compilacion (cuando Manuel autorice procesar el repo)

Marauder se compila con Arduino/CI, no con el platformio.ini del
repo (ese solo trae tests nativos). Ruta: Arduino IDE / arduino-cli
con core ESP32 clasico, librerias del repo (TFT_eSPI como submodulo
en esp32_marauder/libraries, XPT2046_Touchscreen no necesaria en
esta variante), placa ESP32 Dev Module, flash 4 MB.

Si compila, offsets habituales ESP32 clasico para esptool:
bootloader 0x1000, particiones 0x8000, app 0x10000. Confirmar
contra los binarios generados antes de entregar.
