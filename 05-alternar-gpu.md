---
title: 5. Alternar a GPU
nav_order: 6
---

# 5. Alternar a GPU entre as VMs

As duas VMs têm a mesma RTX 3060 em `hostpci0`. O Proxmox **não deixa arrancar** uma VM se a GPU já estiver a ser usada pela outra. Além disso, 20 GB + 24 GB de RAM não cabem nos 32 GB do host. Por isso corre **uma VM de cada vez**.

## Script `gpu-switch` (no host)

`/usr/local/bin/gpu-switch`:

```bash
#!/bin/bash
# Alterna a RTX 3060 entre a VM do ComfyUI (100) e a VM do LLM (101).
# Uso: gpu-switch comfyui | llm | off | status
set -e
HOST_IP=$(ip -4 -o addr show scope global | grep -v vmbr0 | awk "{print \$4}" | cut -d/ -f1 | head -1)
info() {
  case "$1" in
    100) echo; echo "ComfyUI (imagens)"
         echo "  Rede 10.10.20.x (VPN/cabo): http://10.10.20.101:8188"
         echo "  Do PC por túnel SSH:        ssh -N -L 8188:10.10.20.101:8188 root@$HOST_IP"
         echo "                              e abre http://localhost:8188" ;;
    101) echo; echo "LLM Qwen4 (chat e programação)"
         echo "  Open WebUI (chat):          http://10.10.20.102:3000"
         echo "  API OpenAI (VS Code, etc.): http://10.10.20.102:8080/v1"
         echo "  Do PC por túnel SSH:        ssh -N -L 3000:10.10.20.102:3000 -L 8080:10.10.20.102:8080 root@$HOST_IP"
         echo "                              e abre http://localhost:3000" ;;
  esac
}
case "$1" in
  comfyui|img|100) ON=100; OFF=101 ;;
  llm|coder|101)   ON=101; OFF=100 ;;
  off)             ON="";  OFF="100 101" ;;
  status|"")       qm list | awk "NR==1||\$1==100||\$1==101"
                   for v in 100 101; do qm status $v | grep -q running && info $v; done; exit 0 ;;
  *) echo "Uso: gpu-switch comfyui|llm|off|status"; exit 1 ;;
esac
for v in $OFF; do
  if qm status $v | grep -q running; then
    echo ">> A desligar VM $v (até 120 s)..."
    qm shutdown $v --timeout 120 || { echo ">> Forçar paragem da VM $v"; qm stop $v; }
  fi
done
if [ -n "$ON" ]; then
  if qm status $ON | grep -q running; then echo ">> VM $ON já está a correr"; else
    echo ">> A arrancar VM $ON com a GPU..."; qm start $ON; fi
fi
qm list | awk "NR==1||\$1==100||\$1==101"
[ -n "$ON" ] && info $ON && echo && echo "(espera ~1 min até o serviço arrancar)"
exit 0
```

```bash
chmod +x /usr/local/bin/gpu-switch
gpu-switch comfyui   # imagens
gpu-switch llm       # programação / conversa
gpu-switch status    # mostra o que está ligado e os links para lá chegar
```

Do teu PC, sem abrir a interface do Proxmox:

```powershell
ssh root@<IP-do-host> gpu-switch llm
```

## Arranque automático

Para uma das VMs arrancar sozinha quando o servidor liga (por exemplo, o LLM):

```bash
qm set 101 --onboot 1
qm set 100 --onboot 0
```
