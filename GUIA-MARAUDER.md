# Guía rápida — Marauder en la NiceMCU_32S

Marauder Frijol 1.3.0 en la NiceMCU_32S DEV2.0 (ESP32 clásico,
ST7789 240×320, táctil CST816D, BOOT = entrar). Menú por
categorías: **WiFi / Bluetooth / Paneles / Recon / Sistema**.

> Uso previsto: **solo laboratorio y redes propias o autorizadas.**

## Límites de la placa

- Wi-Fi solo **2.4 GHz** (el ESP32 clásico no tiene 5 GHz).
- Bluetooth solo **BLE**: escucha anuncios, no hace Bluetooth
  clásico (audio/SPP) ni se conecta a dispositivos BLE.
- Una sola radio: Wi-Fi y BLE se turnan, no escuchan a la vez.
- Sin GPS ni batería: el wardriving geolocalizado no aplica
  tal cual.
- No es un analizador de espectro RF: no hay FFT ni cascada.
  Lo más parecido es el conteo de paquetes por canal.

## WiFi

| Opción | Qué hace | Para qué sirve |
|---|---|---|
| Scanners (AP) | Busca puntos de acceso: SSID, BSSID, canal, RSSI, cifrado | Inventario de tu red; elegir el canal menos saturado; detectar un AP gemelo (tu SSID con otro BSSID) |
| Scanners (estaciones) | Busca clientes asociados a cada AP | Ver quién está conectado a tu red; clientes desconocidos |
| Sniffer beacon / probe | Escucha pasiva de tramas de anuncio y de búsqueda de redes | Saber qué redes anuncian los equipos cercanos y qué SSID buscan |
| Sniffer deauth | Detecta tramas de desautenticación | Avisar si alguien expulsa clientes de tu red (paso típico antes de capturar handshakes o montar un gemelo malvado) |
| Sniffer crudo / captura | Captura paquetes a la SD en `.pcap` | Analizar después en Wireshark |
| Packet count por canal | Cuenta paquetes por canal (1, 6, 11…) | Ver qué canal está cargado antes de mover tu AP |
| Join WiFi (General) | Conecta a una red guardada | Requisito de los paneles ContaIA y Reloj NTP |
| Ataques (upstream) | Deauth, spam de beacons/probes, portal cautivo, etc. | Solo en laboratorio, contra tu propio equipo y tu propia red |

## Bluetooth (BLE)

| Opción | Qué hace | Para qué sirve |
|---|---|---|
| BLE scan / sniff | Lista dispositivos BLE que anuncian: nombre, MAC, RSSI | Ver qué hay alrededor; dispositivos desconocidos cerca |
| FindMy sniff | Escucha anuncios tipo AirTag/FindMy | Detectar rastreadores cercanos |
| Panel BLE Defensivo | Resumen en pantalla de los BLE vistos (propio de Frijol) | Vistazo rápido sin entrar al sniffer |

## Paneles (propios de Frijol)

- **ContaIA:** semáforo de contaia.site / academy / api usando
  el Wi-Fi guardado.
- **Reloj NTP:** hora por red (requiere Join WiFi antes).
- **BLE Defensivo:** ver tabla Bluetooth.
- **Sistema / SD:** MAC, tamaño de SD detectada, estado Wi-Fi.
- **Módulos CC1101/LoRa/NFC:** informativo; sin módulo
  conectado esas funciones no hacen nada.
- **Ayuda Navegación:** cómo moverse por los menús.

## Recon y Sistema

- **Recon** agrupa scanners y sniffers para ir directo a
  reconocimiento sin pasar por cada categoría.
- **Sistema:** información del dispositivo, SD, ajustes y
  reinicio.

## Uso desde Ubuntu (monitor, nicemcu-frijol ≥ 2.1.0)

Con la placa por USB (CH340C, normalmente `/dev/ttyUSB0`) y
Marauder corriendo, a **115200 baudios**:

```bash
nicemcu-frijol monitor --port /dev/ttyUSB0 --send help
```

O la ventana **Monitor MCU** de la app Tkinter. Comandos
útiles de la CLI de Marauder:

| Comando | Qué hace |
|---|---|
| `help` | Lista todos los comandos |
| `scanap` | Busca puntos de acceso |
| `list -a` | Muestra los AP encontrados |
| `stopscan` | Detiene el escaneo en curso |
| `channel` + `packetcount` | Actividad de paquetes por canal |
| `sniffdeauth` | Vigila expulsiones de clientes (deauth) |
| `sniffesp` | Detecta otros ESP en modo promiscuo |
| `blescan` | Lista dispositivos BLE cercanos |

El monitor guarda registro a archivo con `--log` (o el botón
de guardar en la ventana), así que cada sesión de escaneo
queda documentada.

## Flujo defensivo típico

1. `scanap` + `list -a`: inventario de APs; anota tu BSSID y
   canal. Si tu SSID aparece con otro BSSID, sospecha gemelo.
2. `packetcount` en canales 1, 6 y 11: elige el menos cargado
   para tu AP.
3. `sniffdeauth` un rato: si hay ráfagas de deauth contra tu
   red, alguien está probando herramientas cerca.
4. `blescan`: BLE desconocidos persistentes cerca de tu
   equipo merecen una segunda mirada.
5. Guarda el registro del monitor con fecha: es tu evidencia
   de qué había en el aire y cuándo.

## Pantalla y táctil

Si el toque responde en otra esquina o los colores se ven
invertidos, usa el calibrador de la app de Ubuntu
(`nicemcu-frijol calibrate` o el botón **Calibrar pantalla**):
el CST816D es capacitivo absoluto y lo que se ajusta es el
mapeo (swap X/Y, espejos), la inversión y el orden RGB. El
perfil resultante se aplica al recompilar el firmware; los
binarios ya compilados no lo leen al arrancar.
