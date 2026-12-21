# Guía rápida — Marauder en la NiceMCU_32S

Marauder Frijol 1.3.0 en la NiceMCU_32S DEV2.0 (ESP32 clásico,
ST7789 240×320, táctil CST816D, BOOT = entrar). Esta guía lista
**cada opción de los menús, su función y su uso**.

> Uso previsto: **solo laboratorio y redes propias o autorizadas.**
> Las opciones marcadas «upstream» vienen del Marauder original;
> su nombre exacto puede variar según la versión base. Las
> opciones Frijol son propias de esta placa y están verificadas
> en `parche/MenuFunctions.cpp.patch` y `parche/Panels.cpp`.

## Límites de la placa

- Wi-Fi solo **2.4 GHz** (el ESP32 clásico no tiene 5 GHz).
- Bluetooth solo **BLE**: escucha anuncios; no hace Bluetooth
  clásico (audio/SPP) ni se conecta a dispositivos BLE.
- Una sola radio: Wi-Fi y BLE se turnan, no escuchan a la vez.
- Sin GPS ni batería: wardriving geolocalizado y geofences no
  aplican tal cual.
- No es un analizador de espectro RF: no hay FFT ni cascada.
  Lo más parecido es el conteo de paquetes por canal.

## Menú principal «Marauder Frijol»

| Opción | Función | Uso |
|---|---|---|
| WiFi | Abre el menú Wi-Fi 2.4 GHz | Escanear, escuchar y auditar redes propias |
| Bluetooth | Abre el menú BLE | Ver dispositivos y rastreadores cercanos |
| Paneles | Paneles propios de Frijol | ContaIA, reloj, canales, red defensiva, BLE, sistema, sensores |
| Recon | Agrupa reconocimiento (scanners/sniffers) | Ir directo a observar el aire sin pasar por cada categoría |
| Sistema | Ajustes e información del dispositivo | Brillo, SD, calibración touch, ayuda, acerca de |
| Reboot (upstream) | Reinicia la placa | Salir de un estado raro sin desconectar el USB |

## WiFi

| Opción | Función | Uso |
|---|---|---|
| Panel Canales 2.4 (Frijol) | Cuenta redes por canal y recomienda canal | Elegir el canal menos saturado para tu AP |
| Panel Red Defensiva (Frijol) | Compara APs vistos contra una línea base guardada en NVS; cuenta redes abiertas, AP nuevos y SSID gemelos | Detectar AP nuevos o un gemelo de tu SSID en tu entorno |
| Sniffers | Submenú de escucha pasiva | Ver tabla siguiente |
| Scanners | Submenú de búsqueda activa/pasiva de APs y clientes | Inventario de redes y estaciones |
| Attacks (upstream) | Submenú de ataques Wi-Fi | Solo laboratorio con tu propio equipo y red |
| General (upstream) | Join WiFi, selección de AP/estaciones, canal, listas | Preparar objetivos de auditoría y conectar a tu red |

### WiFi → Sniffers (escucha pasiva, no transmite)

| Opción | Función | Uso |
|---|---|---|
| Packet Monitor | Gráfica de paquetes por canal en vivo | Ver qué canal está cargado; «espectro» básico de actividad |
| Beacon Sniff | Escucha anuncios (beacon) de APs | Inventario pasivo de redes sin escanear activamente |
| Probe Sniff | Escucha probe requests de clientes | Saber qué SSID buscan los equipos cercanos (fuga de nombres de redes conocidas) |
| Deauth Sniff | Detecta tramas de desautenticación | Avisar si alguien expulsa clientes de tu red, paso típico antes de capturar handshakes o montar un gemelo malvado |
| PMKID / EAPOL Sniff | Captura tramas PMKID/EAPOL de handshakes WPA | Auditar la robustez de tu propia clave; la captura se analiza fuera de la placa |
| Raw Sniff / captura | Captura paquetes crudos a la SD en `.pcap` | Analizar después en Wireshark con calma |
| Station/AP Sniff (upstream) | Escucha estaciones y su AP asociado | Relacionar clientes con redes sin conectarse |

### WiFi → Scanners

| Opción | Función | Uso |
|---|---|---|
| AP Scanner | Busca puntos de acceso: SSID, BSSID, canal, RSSI, cifrado | Inventario; detectar AP gemelo (tu SSID, otro BSSID); elegir canal |
| Station Scanner | Busca clientes/estaciones y su AP | Ver quién está conectado a tu red; clientes desconocidos |
| AP + Station / Scan All (upstream) | APs, clientes y quién está conectado a qué, en una pasada | Foto completa del entorno 2.4 GHz |
| Signal / RSSI (upstream) | Fuerza de señal de un AP o cliente | Localizar físicamente un AP acercándote o alejándote |

### WiFi → General

| Opción | Función | Uso |
|---|---|---|
| Join WiFi | Conecta a una red y guarda la credencial | Requisito de Panel ContaIA y Reloj NTP; la clave no va en el firmware |
| Select APs / Stations | Marca objetivos de las listas escaneadas | Acotar una auditoría a tu propio AP/cliente |
| Clear Lists | Vacía listas de APs/estaciones/SSID | Empezar una sesión limpia |
| Channel | Fija el canal de escucha | Concentrar sniffers en el canal de tu red |
| Info (upstream) | Detalle del AP/estación seleccionado | Revisar BSSID, canal, cifrado y clientes antes de actuar |

### WiFi → Attacks (upstream, solo laboratorio propio)

| Opción | Función | Uso |
|---|---|---|
| Deauth | Envía desautenticaciones a un objetivo | Comprobar en tu red si tus clientes se reconectan y si tu monitoreo lo detecta |
| Beacon Spam (random/list/clone) | Anuncia muchos SSID falsos | Ver cómo reaccionan tus equipos y tu escáner ante ruido de SSID |
| Probe Spam / Flood | Inunda probe requests | Probar resiliencia de tu AP en laboratorio |
| Evil Portal | Portal cautivo falso | Entrenar reconocimiento de portales falsos con tu propio equipo |
| Rickroll / Funny (upstream) | Beacons con SSID de broma | Demostración inofensiva en tu laboratorio |

## Bluetooth (BLE)

| Opción | Función | Uso |
|---|---|---|
| Panel BLE Defensivo (Frijol) | Resumen de BLE cercanos y rastreadores vistos | Vistazo rápido sin entrar al sniffer |
| Sniffers | Submenú de escucha BLE | Ver tabla siguiente |
| Attacks (upstream) | Spam de anuncios BLE | Solo laboratorio propio |

### Bluetooth → Sniffers

| Opción | Función | Uso |
|---|---|---|
| BLE Sniff | Lista anuncios BLE: nombre, MAC, RSSI | Ver qué dispositivos hay alrededor; desconocidos persistentes |
| FindMy Sniff | Escucha anuncios tipo AirTag/FindMy | Detectar rastreadores cercanos |
| Skimmer Sniff (upstream) | Busca firmas BLE de skimmers de tarjetas | Revisión defensiva en cajeros/gasolineras, sin tocar nada |
| Flipper / dispositivo (upstream) | Detecta anuncios de dispositivos conocidos | Saber si hay otra herramienta similar cerca |

### Bluetooth → Attacks (upstream, solo laboratorio propio)

| Opción | Función | Uso |
|---|---|---|
| BLE Spam (Apple/Samsung/Google/Windows) | Anuncios que disparan avisos de emparejamiento en teléfonos | Comprobar en tus propios teléfonos que no aceptan emparejamientos solos |

## Paneles (Frijol)

| Opción | Función | Uso |
|---|---|---|
| ContaIA | Mide conexión TCP 443 a contaia.site/academy/api con el Wi-Fi guardado | Semáforo de tus servicios en la pantalla de la placa |
| Reloj NTP | Sincroniza hora por NTP (America/Mexico_City) | Reloj de escritorio; requiere Join WiFi |
| Canales 2.4 GHz | Redes por canal y canal recomendado | Mover tu AP al canal libre |
| Red Defensiva | Línea base de APs en NVS; AP nuevos, abiertos y SSID gemelos | Vigilancia de cambios en tu entorno Wi-Fi |
| BLE Defensivo | BLE cercanos y conteo de rastreadores | Contra-vigilancia rápida |
| Sistema / SD | Firmware, heap libre, tiempo encendida, temperatura del chip, MAC, SD y estado Wi-Fi | Diagnóstico de la placa |
| Frijoloso | Estado tipo mascota según Wi-Fi/SD/BLE vistos | Vistazo simpático del estado general |
| Sensores I2C | Escanea el bus I2C (SDA33/SCL32), marca el táctil 0x15 y busca BME280 | Verificar sensores conectados sin multímetro |
| Modulos CC1101/LoRa/NFC | Pinout esperado de cada módulo; sin sonda no inventa datos | Referencia de cableado antes de conectar módulos |
| Calibracion Touch | 4 cruces en esquinas; mide desvío promedio X/Y y guarda en NVS | Comprobar el mapeo del CST816D en la propia placa |
| Ayuda Navegacion | Resumen de navegación por menús | Recordatorio sin salir a la guía |
| Acerca de | Versión Frijol, base Marauder, placa y pantalla | Identificar qué firmware corre |

## Recon

| Opción | Función | Uso |
|---|---|---|
| Scanners / Sniffers agrupados | Acceso directo a reconocimiento Wi-Fi/BLE | Observación rápida del aire: APs, clientes, deauth, BLE |
| Wardriving (upstream, con GPS) | Registro de redes con posición | No aplica en esta placa sin GPS; sin posición solo queda el inventario |

## Sistema

| Opción | Función | Uso |
|---|---|---|
| Settings / Ajustes (upstream) | Brillo, guardar PCAP en SD, canal, LED y opciones de escaneo | Adaptar la placa a tu sesión antes de escanear |
| Panel Sistema/SD (Frijol) | Igual que Paneles → Sistema / SD | Diagnóstico sin salir de Sistema |
| Calibracion Touch (Frijol) | Igual que Paneles → Calibracion Touch | Medir desvío del táctil |
| Ayuda Navegacion (Frijol) | Ayuda en pantalla | Consulta rápida |
| Acerca de Frijol (Frijol) | Versión y placa | Identificar el firmware |
| Geofences (upstream, con GPS) | Zonas geográficas para acciones | No aplica sin GPS en esta placa |

## Uso desde Ubuntu (monitor, nicemcu-frijol ≥ 2.1.0)

Con la placa por USB (CH340C, normalmente `/dev/ttyUSB0`) y
Marauder corriendo, a **115200 baudios**:

```bash
nicemcu-frijol monitor --port /dev/ttyUSB0 --send help
```

O la ventana **Monitor MCU** de la app Tkinter, con botones
rápidos `help`, `scanap`, `list -a` y `stopscan`, envío de
comandos, Ctrl-C, reinicio de placa y registro a archivo.

Comandos CLI habituales (la lista exacta de tu build la da
`help`; en versiones upstream recientes `scanap`/`scansta` se
sustituyeron por `sniffbeacon`/`scanall`):

| Comando | Función | Uso |
|---|---|---|
| `help` | Lista comandos | Confirmar qué acepta tu build |
| `scanap` / `sniffbeacon` | Busca/anuncia APs | Inventario de redes |
| `scanall` | APs, clientes y asociaciones | Foto completa 2.4 GHz |
| `list -a` | Lista APs encontrados | Revisar SSID/BSSID/canal/RSSI |
| `list -c` / `list -s` | Lista clientes/estaciones | Clientes de tu red |
| `select` | Marca objetivos por índice | Acotar la auditoría a lo tuyo |
| `channel` | Fija o muestra el canal | Escuchar el canal de tu AP |
| `packetcount` | Paquetes por canal | Canal cargado vs libre |
| `sniffdeauth` | Vigila desautenticaciones | Detectar expulsiones en tu red |
| `sniffprobe` | Escucha probe requests | SSID que buscan los clientes |
| `sniffpmkid` | Captura PMKID/EAPOL | Auditoría de tu propia clave |
| `sniffraw` | Captura cruda a SD | PCAP para Wireshark |
| `sniffesp` | Detecta otros ESP en promiscuo | Herramientas similares cerca |
| `blescan` | Lista BLE cercanos | Dispositivos y rastreadores |
| `stopscan` | Detiene lo que esté en marcha | Parar cualquier escaneo/sniffer |
| `clearlist` | Vacía listas | Sesión limpia |
| `reboot` | Reinicia la placa | Recuperar un estado raro |

## Flujo defensivo típico

1. `scanap` + `list -a` (o Panel Red Defensiva): inventario de
   APs; anota tu BSSID y canal. Si tu SSID aparece con otro
   BSSID, sospecha gemelo. Guarda la línea base de tu casa.
2. Panel Canales 2.4 o `packetcount` en 1, 6 y 11: elige el
   canal menos cargado para tu AP.
3. `sniffdeauth` un rato: ráfagas de deauth contra tu red =
   alguien probando herramientas cerca.
4. `blescan` o Panel BLE Defensivo: BLE desconocidos
   persistentes o rastreadores merecen segunda mirada.
5. Guarda el registro del monitor con fecha: evidencia de qué
   había en el aire y cuándo.

## Leer Scan AP/STA y rastrear una MAC

En **Scan AP/STA** la pantalla mezcla dos listas por color:

- **Verde = puntos de acceso (AP):** `#número RSSI canal SSID`
  (ej. `#18 -94 11 casa`: AP 18, señal -94 dBm, canal 11).
  Escala RSSI: -30 excelente, -50 bueno, -70 débil, -90 o
  menos apenas se oye (lejos o con paredes).
- **Amarillo = estaciones/clientes:** `MAC -> SSID`, un cliente
  hablando con ese AP. Las MAC `01:00:5e:` y `33:33:` son
  multicast IPv4/IPv6 (descubrimiento), no un aparato.
- Arriba, `CH:` es el canal que escucha en ese momento; va
  saltando de canal mientras escanea. Toca la pantalla para
  salir.

Rastrear una MAC no es seguirla por GPS: es seguir su **señal
(RSSI)** y su **presencia**. Solo con equipos propios o redes
autorizadas:

1. **Identifica la MAC.** Amarillo = cliente; la MAC de un AP
   se llama BSSID y es estable. Los primeros 3 bytes son el
   fabricante (OUI); si el segundo dígito es 2, 6, A o E, es
   MAC aleatoria/privada: los teléfonos la rotan, así que
   sirve para presencia temporal, no para seguir a una persona.
2. **Fija el canal de su red.** Busca el SSID asociado en la
   lista verde y su canal; desde el monitor de Ubuntu:
   `channel -s 11`, luego `scanall` y `list -c` para ver el
   cliente y su RSSI. Sin fijar canal, la placa solo lo oye
   a ratos mientras salta de canal.
3. **Proximidad (frío/caliente).** Camina despacio mirando el
   RSSI de esa MAC: -90 lejos, -70 misma zona con paredes,
   -50 misma habitación, -30 encima del aparato. Cada +6 dB
   es, a ojo, la mitad de distancia. Tu cuerpo apantalla:
   gira sobre ti mismo y hacia donde sube el RSSI está el
   equipo. Tres mediciones desde puntos distintos acotan la
   zona (triangulación casera); una Yagi lo hace direccional.
4. **Presencia en el tiempo.** Deja el monitor grabando
   (`--log sesion.txt`) y repite en distintos momentos:
   cuándo aparece la MAC, a qué SSID se asocia y con qué
   RSSI. Así se detecta, por ejemplo, un cliente desconocido
   que aparece cada noche en tu red. El Panel Red Defensiva
   hace lo equivalente con APs y su línea base.
5. **BLE igual:** `blescan` lista MAC y RSSI; caminas y sigues
   el RSSI. Muchos BLE rotan su dirección, así que un
   rastreador tipo AirTag se detecta mejor por su anuncio
   FindMy que por su MAC.

## Pantalla y táctil

En la placa: **Paneles → Calibracion Touch** mide el desvío en
4 esquinas. Desde Ubuntu: `nicemcu-frijol calibrate` o el botón
**Calibrar pantalla** calcula el mapeo completo (swap X/Y,
espejos, inversión, orden RGB) para cualquier firmware y lo
exporta para recompilar. El CST816D es capacitivo absoluto: no
se calibra como un resistivo, se ajusta su mapeo; los binarios
ya compilados no leen el perfil al arrancar.
