#!/data/data/com.termux/files/usr/bin/bash
# Instala os atalhos de controlo e a notificação de monitorização do Homelab.
set -e
ORIG=$(cd "$(dirname "$0")" && pwd)
pkg install -y termux-api python >/dev/null 2>&1 || { yes | pkg upgrade -o Dpkg::Options::=--force-confnew; pkg install -y termux-api python; }
mkdir -p ~/.homelab ~/.shortcuts
cp "$ORIG/comum.sh" "$ORIG/estado.sh" ~/.homelab/
for f in "GPU - LLM" "GPU - ComfyUI" "GPU - Desligar" "Estado" "Monitor - ligar" "Monitor - desligar"; do cp "$ORIG/$f" ~/.shortcuts/; done
chmod +x ~/.homelab/*.sh ~/.shortcuts/*
# A notificação fixa é opcional: liga-a com o atalho "Monitor - ligar".
echo WIDGETS_OK
