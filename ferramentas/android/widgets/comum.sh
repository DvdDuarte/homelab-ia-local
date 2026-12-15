#!/data/data/com.termux/files/usr/bin/bash
# Funções partilhadas pelos atalhos do Homelab (Termux:Widget + Termux:API).
SERVIDOR=root@192.168.1.245
CHAVE=$HOME/.ssh/homelab_android
PAINEL=http://localhost:8099

# Garante um túnel para o painel GPU (porta 8099). Se o atalho "Homelab" já estiver aberto, reaproveita-o.
tunel() {
  curl -s -m 3 -o /dev/null "$PAINEL/api/status" && return 0
  # Duas tentativas: o Wi-Fi do telemóvel pode estar a acordar quando o atalho corre.
  for _ in 1 2; do
    ssh -i "$CHAVE" -o ConnectTimeout=10 -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
        -f -N -L 8099:10.10.20.120:8099 "$SERVIDOR" 2>/dev/null && break
    sleep 2
  done
  for _ in 1 2 3 4 5; do curl -s -m 3 -o /dev/null "$PAINEL/api/status" && return 0; sleep 1; done
  return 1
}

aviso() { command -v termux-toast >/dev/null && termux-toast -s "$1" || echo "$1"; }
