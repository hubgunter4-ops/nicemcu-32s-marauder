# Evidencia — Manejo directo MCU (Frijol 2.5.0 / Media OS 1.3.0)

- Firmware Media OS 1.3.0 compilado verde: Flash 422,692 B (13.4%), RAM 81,388 B (24.8%).
  Merged 488,640 B, SHA-256 `8fc17e2f1a1e46b7e25090aeaab3ff0b4ef601835117dfe5bbcdd97230a581f1`.
- Protocolo serial: `nav up|down|left|right|ok|back|next|prev|swipe-left|swipe-right`,
  `list`, `ping`, `calibrate`; respuestas `[state]`, `[file]`, `[cal]`.
- Panel: ventana «Manejo directo MCU» (cruceta, OK/Abrir, Atrás, swipe simulado,
  Listar, Ping, Calibración guiada, flechas/Enter/Esc) + CLI `control`.
- Pruebas: py_compile OK; pty simulando placa: `nav down/ok/swipe-left` enviados y
  `[state]` leído (rc 0); GUI abierta en Xvfb y captura verificada;
  `nicemcu-frijol verify` 4/4 OK desde el staging del .deb; vendor esptool 5.3.0 arranca.
- .deb 2.5.0: 5683514 bytes, SHA-256 `c1d0c4e16538f63a132704d61655a72271f50b05d6102d656545a7c6940a7d54`.
- Sin probar en placa real: confirmar al reflashear media 1.3.0 y conectar el manejo directo.
