# NiceMCU Frijol 2.1.0 — funciones en un solo .deb

Integra los `.deb` concluidos de la NiceMCU_32S DEV2.0 (ESP32 clásico,
ST7789 240×320, CST816D) con selección por función desde Tkinter, junto
con Bruce adaptado a la placa. Reemplaza a los paquetes sueltos
`nicemcu-marauder` y `nicemcu-panel-contaia` (los declara en
Conflicts/Replaces: al instalar este, apt retira los viejos).

## Funciones (selector Tkinter / `--function`)

| Función | Versión | Qué es |
|---|---|---|
| `marauder` | Marauder Frijol 1.3.0 | Categorías WiFi/Bluetooth/Paneles/Recon/Sistema, splash Horus, touch CST816D, BOOT=entrar |
| `panel` | Panel ContaIA 1.0.0 | Semáforo contaia.site / academy / api, reloj, WiFi; setup AP `ContaIA-Panel-Setup` la primera vez |
| `bruce` | Bruce 1.17 NiceMCU | Bruce compilado para esta placa (ver compatibilidad abajo) |

El paquete vigente es `nicemcu-frijol_2.1.0_all.deb`
(4,678,556 bytes, SHA-256 `be4bea6ae35b9181131e20baafe58eaea519cb52ffdb037d4bb1a4673b7b84b6`).

## Instalar y usar (HP 205)

```bash
sha256sum -c nicemcu-frijol_2.1.0_all.deb.sha256
sudo apt install ./nicemcu-frijol_2.1.0_all.deb
nicemcu-frijol            # ventana Tkinter: elige función y FLASHEAR FUNCION
nicemcu-frijol list
nicemcu-frijol verify
nicemcu-frijol flash --port /dev/ttyUSB0 --function bruce
```

Flujo seguro: **Detectar placa → Respaldo 4 MB** (debe pesar
4,194,304 bytes) → elegir función → **FLASHEAR FUNCION**. El log debe
decir `Wrote <tamaño> bytes` con el tamaño de la función elegida.
Para volver: flashea otra función o **Restaurar respaldo**.

## Monitor del MCU desde Ubuntu (nuevo en 2.1.0)

Botón **Monitor MCU** en la ventana principal, o por CLI:

```bash
nicemcu-frijol monitor --port /dev/ttyUSB0
nicemcu-frijol monitor --port /dev/ttyUSB0 --baud 115200 \
  --log monitor.log --send help --reset
```

Salida serial en vivo, envío de comandos (Enter), Ctrl-C para salir
limpio, `--log` guarda la salida, `--send` envía comandos al conectar
y `--reset` reinicia la placa por DTR/RTS. En la ventana: conectar/
desconectar, terminal, enviar, Ctrl-C, reiniciar placa, limpiar,
guardar registro y comandos rápidos de Marauder (`help`, `scanap`,
`list -a`, `stopscan`). Sin dependencias nuevas: solo la biblioteca
estándar de Python (termios). Solo laboratorio y redes propias o
autorizadas.

## Calibrar pantalla con cualquier firmware (nuevo en 2.1.0)

Botón **Calibrar pantalla**, o por CLI:

```bash
nicemcu-frijol calibrate            # asistente interactivo
nicemcu-frijol calibrate --firmware bruce --rotation 3 \
  --touch-tl superior-derecha --touch-tr inferior-derecha \
  --no-inverted --no-swap-rb --edge-loss
nicemcu-frijol calibrate --show
nicemcu-frijol calibrate --export calibracion.txt
```

El CST816D es capacitivo absoluto: no hay calibración resistiva; lo
que se corrige es el mapeo táctil (intercambio X/Y y espejos), la
inversión de color y el orden RGB. El asistente pide tocar las
esquinas superior izquierda y derecha y decir en qué esquina
respondió el firmware instalado (marauder, panel, bruce u otro),
deduce el mapeo actual, calcula la corrección inversa y guarda el
perfil en `~/.config/nicemcu-frijol/pantalla.json`. La exportación
trae la tabla SwapXY/MirrorX/MirrorY de Bruce para las 4 rotaciones,
la fórmula de mapeo de Marauder (apaisado 320×240) y los defines
`TFT_RGB_ORDER`/`TFT_INVERSION` para Panel/User_Setup.

**Limitación honesta:** los firmwares precompilados no leen el perfil
al arrancar; los valores exportados se aplican al recompilar cada
firmware. El monitor y el calibrador funcionan aunque no haya
manifest de firmwares presente.

## Compatibilidad Bruce ↔ NiceMCU_32S (verificado en código)

Bruce **no** trae esta placa de fábrica y el binario CYD **no** sirve
tal cual. Se creó la variante `boards/nicemcu-32s` en Bruce 1.17
(commit `2b6ba4d`) con el pinout real:

- ESP32 clásico (no S3): sin BadUSB nativo, WiFi solo 2.4 GHz.
- ST7789: MOSI 13, SCLK 14, CS 15, **DC 12** (CYD usa 2), RST 2,
  **BL 25** (CYD usa 27), RGB + inversión, SPI 24 MHz (valor fábrica).
- Touch CST816D I2C: SDA 33, SCL 32, **INT 36** (CYD usa 21),
  dirección 0x15, reset compartido GPIO2 (no se pulsa aparte).
- BOOT (GPIO0) = OK, igual que en Marauder Frijol.
- SD: CS 5 sobre VSPI es **hipótesis heredada**, sin confirmar en placa.
- Módulos externos (CC1101/NRF24/PN532/IR) quedan en bus genérico
  VSPI 18/19/23 reconfigurable en el menú de Bruce; sin módulo
  conectado esas funciones no hacen nada.

**Estado honesto:** Bruce ya corrió en placa (pantalla, teclado y SD
256GB listando). La 2.0.1 corrige los reinicios al ejecutar opciones
con esa SD: el listado se topa a 400 entradas, View File solo carga
48KB/600 líneas (antes cargaba el archivo entero a RAM) y el touch es
un toque = una pulsación (antes mantener el dedo repetía letras y
opciones). SD 256GB: va en exFAT (las libs de Bruce traen soporte
exFAT); FAT32 en 256GB exigiría formateo especial y no hace falta.
Probado en placa por Manuel el 2026-12-19: pasa.

Uso previsto: solo laboratorio y redes propias o autorizadas.
