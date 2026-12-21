#!/bin/bash
# Construye nicemcu-frijol_2.1.0_all.deb (unificado por funciones,
# con monitor del MCU y calibrador de pantalla).
# Requiere bruce-nicemcu-32s-merged.bin junto a este script.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(mktemp -d)"
trap 'rm -rf "$ROOT"' EXIT
PKG="$ROOT/nicemcu-frijol_2.1.0_all"
mkdir -p "$PKG/DEBIAN" "$PKG/usr/bin" "$PKG/usr/lib/nicemcu-frijol" \
  "$PKG/usr/share/nicemcu-frijol/firmware" \
  "$PKG/usr/share/applications" "$PKG/usr/share/doc/nicemcu-frijol" \
  "$PKG/lib/udev/rules.d"

# App Tkinter/CLI
install -m 0755 "$HERE/nicemcu-frijol.py" "$PKG/usr/bin/nicemcu-frijol"

# esptool vendorizado (del .deb Marauder 1.3.0 ya verificado)
VENDOR_SRC="$(mktemp -d)"
dpkg-deb -x "$HOME/workspace/your_files/nicemcu-marauder/nicemcu-marauder_1.3.0_all.deb" "$VENDOR_SRC"
cp -a "$VENDOR_SRC/usr/lib/nicemcu-marauder/vendor" "$PKG/usr/lib/nicemcu-frijol/vendor"
rm -rf "$VENDOR_SRC"

# Firmwares por funcion
cp "$HOME/workspace/your_files/nicemcu-marauder/marauder-nicemcu-32s-1.3.0-merged.bin" \
   "$PKG/usr/share/nicemcu-frijol/firmware/marauder-frijol-1.3.0-merged.bin"
cp "$HOME/workspace/your_files/panel-contaia/panel-contaia-nicemcu-32s-merged.bin" \
   "$PKG/usr/share/nicemcu-frijol/firmware/panel-contaia-1.0.0-merged.bin"
cp "$HERE/bruce-nicemcu-32s-merged.bin" \
   "$PKG/usr/share/nicemcu-frijol/firmware/bruce-1.17-nicemcu-merged.bin"

# Manifest con tamanos/hashes reales
python3 - "$PKG/usr/share/nicemcu-frijol/firmware" <<'PY'
import hashlib, json, os, sys
base = sys.argv[1]
meta = {
  "marauder": ("Marauder Frijol", "1.3.0", "marauder-frijol-1.3.0-merged.bin",
               "Categorias WiFi/Bluetooth/Paneles/Recon/Sistema, splash Horus, "
               "touch CST816D y BOOT=entrar. El .deb nicemcu-marauder 1.3.0.",
               "Marauder Frijol 1.3.0 (splash Horus)"),
  "panel": ("Panel ContaIA", "1.0.0", "panel-contaia-1.0.0-merged.bin",
            "Semaforo contaia.site / academy / api, reloj y WiFi. "
            "El .deb nicemcu-panel-contaia 1.0.0.",
            "Panel ContaIA (setup AP ContaIA-Panel-Setup la 1a vez)"),
  "bruce": ("Bruce", "1.17 NiceMCU", "bruce-1.17-nicemcu-merged.bin",
            "Bruce 1.17 NiceMCU 2.0.1: anti-reinicio SD 256GB exFAT "
            "(listado tope 400, View File tope 48KB), touch un toque=una pulsacion.",
            "Bruce 1.17 (menu Bruce)"),
}
out = {"board": "NiceMCU_32S DEV2.0 (ESP32 clasico, 4MB)", "functions": {}}
for key, (name, ver, fname, desc, hint) in meta.items():
    p = os.path.join(base, fname)
    data = open(p, "rb").read()
    out["functions"][key] = {
        "name": name, "version": ver, "file": fname, "desc": desc,
        "boot_hint": hint, "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    print(key, len(data), out["functions"][key]["sha256"])
json.dump(out, open(os.path.join(base, "manifest.json"), "w"), indent=2, ensure_ascii=False)
PY

cat > "$PKG/DEBIAN/control" <<'EOF'
Package: nicemcu-frijol
Version: 2.1.0
Section: electronics
Priority: optional
Architecture: all
Depends: python3 (>= 3.10), python3-tk
Conflicts: nicemcu-marauder, nicemcu-panel-contaia
Replaces: nicemcu-marauder, nicemcu-panel-contaia
Maintainer: Manuel (hubgunter4-ops)
Description: Funciones NiceMCU_32S en un solo paquete (Marauder/Panel/Bruce)
 Selector Tkinter por funcion para la NiceMCU_32S DEV2.0 (ESP32
 clasico, ST7789, CST816D): Marauder Frijol 1.3.0, Panel ContaIA
 1.0.0 y Bruce 1.17 adaptado a la placa, con respaldo/restauracion
 de 4 MB y esptool incluido. La 2.1.0 anade monitor del MCU desde
 Ubuntu y calibrador de pantalla valido con cualquier firmware.
 Reemplaza los .deb sueltos nicemcu-marauder y nicemcu-panel-contaia.
 Uso previsto: solo laboratorio y redes propias o autorizadas.
EOF

cat > "$PKG/usr/share/applications/nicemcu-frijol.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=NiceMCU Frijol - Funciones
Comment=Marauder / Panel ContaIA / Bruce para NiceMCU_32S
Exec=nicemcu-frijol
Terminal=false
Categories=Utility;Electronics;
EOF

cat > "$PKG/lib/udev/rules.d/99-nicemcu-frijol.rules" <<'EOF'
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="7523", MODE="0666", GROUP="dialout"
EOF

cp "$HERE/README-NICEMCU-FRIJOL.md" "$PKG/usr/share/doc/nicemcu-frijol/README.md"
chmod 0755 "$PKG/DEBIAN"
dpkg-deb --build --root-owner-group "$PKG" "$HERE/nicemcu-frijol_2.1.0_all.deb"
ls -l "$HERE/nicemcu-frijol_2.1.0_all.deb"
sha256sum "$HERE/nicemcu-frijol_2.1.0_all.deb"
