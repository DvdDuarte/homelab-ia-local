#!/data/data/com.termux/files/usr/bin/bash
# Instala o atalho Homelab no Termux. Ver capítulo 12 do manual.
set -e
R=https://raw.githubusercontent.com/DvdDuarte/homelab-ia-local/main/ferramentas/android
echo "A atualizar o Termux (pode demorar uns minutos)..."
yes | pkg upgrade -y -o Dpkg::Options::=--force-confnew >/dev/null 2>&1 || true
pkg install -y openssh termux-tools >/dev/null
mkdir -p ~/.shortcuts ~/.ssh
for f in Homelab Homelab-fechar; do curl -fsSL "$R/$f.sh" -o ~/.shortcuts/$f; chmod +x ~/.shortcuts/$f; done
[ -f ~/.ssh/homelab_android ] || ssh-keygen -q -t ed25519 -f ~/.ssh/homelab_android -N "" -C android
ssh-keyscan -T 5 192.168.1.245 >> ~/.ssh/known_hosts 2>/dev/null || true
echo; echo "Chave pública (autoriza-a no servidor):"; cat ~/.ssh/homelab_android.pub
# Cópia para a pasta Transferências, para se poder ler pelo PC via USB (precisa da permissão de armazenamento)
[ -d ~/storage/downloads ] || termux-setup-storage
sleep 4; cp ~/.ssh/homelab_android.pub ~/storage/downloads/ 2>/dev/null && echo "Copiada para Transferências." || true
echo SETUP_OK
