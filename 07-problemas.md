---
title: 7. Resolução de problemas
nav_order: 8
---

# 7. Resolução de problemas

Problemas reais encontrados ao montar este homelab, com a respetiva correção.

| Sintoma | Causa | Correção |
|---------|-------|----------|
| Com a VPN ligada, o PC perde a internet | `AllowedIPs = 0.0.0.0/0` (full tunnel) e o Endpoint num IP público que já mudou | Split tunnel `10.10.0.0/16` e Endpoint pelo nome DDNS. Ver [capítulo 1](01-rede-wireguard.md) |
| O servidor não responde a nada, mas o router responde | `vmbr0` ligado a `nic0`, que já não existe depois de mudar de motherboard | `sed -i 's/\bnic0\b/enp0s31f6/g' /etc/network/interfaces && ifreload -a` |
| A VM antiga não arranca ("no such device 03:00.0") | A GPU mudou de endereço PCI (`03:00` → `02:00`) | `qm set <id> --hostpci0 0000:02:00,pcie=1` |
| `/sys/kernel/iommu_groups` vazio, `grep -c vmx /proc/cpuinfo` = 0 | VT-x e VT-d desligados na BIOS | Ligar na BIOS ([capítulo 2.1](02-proxmox-host.md)) |
| GPU sem `Kernel driver in use: vfio-pci` | Sem IOMMU ativo, ou módulos vfio fora do initramfs | Ver [capítulo 2.3](02-proxmox-host.md) |
| Wi-Fi USB não liga (fica em AUTHENTICATING) | O RTL8812AU com `rtw88` falha a autenticar a 5 GHz | `freq_list` só com canais de 2,4 GHz |
| Wi-Fi ligado mas sem rota por defeito | `ifreload` apagou a rota antiga e o dhclient não a repôs | `ifdown <wlan>; ifup <wlan>` |
| Depois de reiniciar, o host não aparece na rede (Wi-Fi só com IPv6) | O DHCP foi pedido antes de o Wi-Fi acabar de associar | `dhclient -v <wlan>` na consola; para resolver de vez, usa o serviço `wifi-dhcp-retry` (capítulo 2) |
| Ficheiros do `aria2c` com nomes tipo hash | Redireção do Hugging Face para a CDN | Usar sempre `-o <nome>` |
| "Host key verification failed" ao entrar numa VM nova | A VM foi recriada com o mesmo IP | `ssh-keygen -R <ip>` |
| `nvidia-smi` sem GPU na VM | Secure Boot ativo ou driver errado | `pre-enrolled-keys=0` no efidisk e driver `*-open` (≥ 595) |
| VM não arranca: "PCI device already in use" | A outra VM tem a GPU | `gpu-switch <vm>` |

## Comandos úteis

```bash
# Host
qm list; gpu-switch status
lspci -nnk -s 02:00
journalctl -u wpa_supplicant@<wlan> -n 50
ip route

# VM ComfyUI
journalctl -u comfyui -f
nvidia-smi -l 2

# VM LLM
journalctl -u llama-server -f
curl -s localhost:8080/v1/models
```
