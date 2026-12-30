#!/bin/sh
# Coloca o "Flatpak no HD Externo" no menu de aplicativos (não use sudo)
set -e
cd "$(dirname "$0")"
DADOS="${XDG_DATA_HOME:-$HOME/.local/share}"
mkdir -p "$DADOS/flatpak-no-hd-externo" "$DADOS/applications"
cp flatpak_hd.py "$DADOS/flatpak-no-hd-externo/"
cat > "$DADOS/applications/flatpak-no-hd-externo.desktop" <<FIM
[Desktop Entry]
Type=Application
Name=Flatpak no HD Externo
Comment=Instale Flatpaks em outros HDs
Exec=python3 "$DADOS/flatpak-no-hd-externo/flatpak_hd.py"
Icon=drive-harddisk
Terminal=false
Categories=System;
FIM
echo "Pronto! Procure por 'Flatpak no HD Externo' no menu."
