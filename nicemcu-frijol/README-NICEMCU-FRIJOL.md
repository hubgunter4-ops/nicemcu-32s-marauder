# NiceMCU Frijol 2.0.0 — funciones en un solo .deb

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

## Instalar y usar (HP 205)

```bash
sudo apt install ./nicemcu-frijol_2.0.0_all.deb
nicemcu-frijol            # ventana Tkinter: elige función y FLASHEAR FUNCION
nicemcu-frijol list
nicemcu-frijol verify
nicemcu-frijol flash --port /dev/ttyUSB0 --function bruce
```

Flujo seguro: **Detectar placa → Respaldo 4 MB** (debe pesar
4,194,304 bytes) → elegir función → **FLASHEAR FUNCION**. El log debe
decir `Wrote <tamaño> bytes` con el tamaño de la función elegida.
Para volver: flashea otra función o **Restaurar respaldo**.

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

**Estado honesto:** Bruce compila para la placa y el paquete se
verificó por dentro (hashes del manifest), pero **aún no se prueba en
la placa real**: pantalla, orientación/touch y SD se confirman al
primer flasheo. Si el touch sale espejado o la SD no monta, foto/log
y se ajusta la tabla de rotación o el CS.

Uso previsto: solo laboratorio y redes propias o autorizadas.
