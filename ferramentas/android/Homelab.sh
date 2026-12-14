#!/data/data/com.termux/files/usr/bin/bash
# Atalho Homelab para Android (Termux + Termux:Widget): abre túneis SSH e a página de links.
SERVER=root@192.168.1.245
KEY=$HOME/.ssh/homelab_android
PAGE=http://localhost:8099/links

if pgrep -f "homelab_android" >/dev/null; then   # túnel já aberto
  termux-open-url "$PAGE"; exit 0
fi

ssh -f -N -i "$KEY" -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -o ConnectTimeout=8 \
  -L 3000:10.10.20.120:3000 -L 8099:10.10.20.120:8099 -L 8188:10.10.20.101:8188 \
  -L 3010:10.10.20.102:3000 -L 8096:10.10.20.120:8096 -L 2283:10.10.20.120:2283 \
  -L 5055:10.10.20.120:5055 -L 3001:10.10.20.120:3001 -L 8000:10.10.20.120:8000 \
  -L 3002:10.10.20.120:3002 "$SERVER" \
|| { command -v termux-toast >/dev/null && termux-toast -s "Homelab: sem ligação. Estás no Wi-Fi de casa?"; exit 1; }

command -v termux-toast >/dev/null && termux-toast "Homelab: túneis abertos"
sleep 1; termux-open-url "$PAGE"
