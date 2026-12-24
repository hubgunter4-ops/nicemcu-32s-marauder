# Evidencia nicemcu-frijol 2.2.0
- Foto Manuel 2026-12-24: app 2.1.0, ERROR Permission denied manifest.json. Causa: dirs del .deb drwxrwx--- root.
- Fix: dirs 755, archivos 644, bin 755. Verificado como usuario nobody: list muestra 4 funciones, verify media OK.
- Nueva funcion media: Frijol Media OS 1.1, 467552 bytes, SHA 93e69196...d56e4a (JPG/MJPEG SD /media, unzip en placa).
- .deb 2.2.0: 4820062 bytes SHA 2eea09e3...528bb. Instalar: base64 -d nicemcu-frijol_2.2.0_all.deb.b64 > nicemcu-frijol_2.2.0_all.deb && sudo apt install ./nicemcu-frijol_2.2.0_all.deb
