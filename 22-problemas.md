---
title: 22. Problemas e soluções
nav_order: 23
---

# 22. Problemas e soluções

Problemas reais que aconteceram neste servidor, com a correção.

## Servidor e rede

| Sintoma | Causa | Correção |
|---------|-------|----------|
| Depois de reiniciar, o servidor não está em `192.168.1.245` (aparece em `.246` ou sem IP) | O Wi-Fi associou-se depois de o IP fixo ser aplicado e o DHCP deu outro | Serviço `wifi-dhcp-retry` ([capítulo 3.2](03-rede.html)) |
| O SSH (porta 22) e tudo o resto dão timeout, mas o servidor está ligado | Sem RAM: uma VM grande ligada com todos os serviços a correr; a carga sobe a 100 | Espera, e desliga a VM pela consola (`qm shutdown 101`). Prevenção: [capítulo 7.3](07-gpu.html) |
| O servidor não responde a nada, mas o router responde | `vmbr0` ligado a `nic0`, que deixou de existir depois de mudar de motherboard | `sed -i 's/\bnic0\b/enp0s31f6/g' /etc/network/interfaces && ifreload -a` |
| Wi-Fi USB não liga (fica em AUTHENTICATING) | O RTL8812AU falha a autenticar a 5 GHz | `freq_list` só com canais de 2,4 GHz ([capítulo 3.1](03-rede.html)) |
| Wi-Fi ligado mas sem rota por defeito | `ifreload` apagou a rota | `ip route replace default via 192.168.1.254 dev <wlan>` |
| Com a VPN ligada, o PC perde a internet | Full tunnel e Endpoint num IP público antigo | Split tunnel e DDNS ([capítulo 3.4](03-rede.html)) |
| "REMOTE HOST IDENTIFICATION HAS CHANGED" ao entrar numa VM | As VMs geram chave nova ao arrancar com cloud-init, ou foram recriadas | Confirma com `ssh-keyscan <ip>` a partir do host e depois `ssh-keygen -R <ip>` |
| O disco do contentor `media` enche (*no space left on device*) | As imagens Docker passaram os 40 GB | `pct resize 120 rootfs +30G` e `docker image prune -f` |

## GPU e VMs

| Sintoma | Causa | Correção |
|---------|-------|----------|
| VM não arranca: "PCI device already in use" | A outra VM tem a GPU | `gpu-switch <vm>` |
| O painel recusa ligar a VM ("RAM insuficiente") | O host não tem a RAM da VM + 1,5 GB livres | Desliga a outra VM, ou pára serviços pesados no contentor `media` |
| A VM não arranca ("no such device 03:00.0") | A GPU mudou de endereço PCI | `qm set <id> --hostpci0 0000:02:00,pcie=1` |
| `/sys/kernel/iommu_groups` vazio | VT-x e VT-d desligados na BIOS | [Capítulo 2.1](02-proxmox.html) |
| GPU sem `Kernel driver in use: vfio-pci` | Sem IOMMU, ou vfio fora do initramfs | [Capítulo 2.3](02-proxmox.html) |
| `nvidia-smi` sem GPU na VM | Secure Boot ligado ou driver errado | `pre-enrolled-keys=0` e driver `*-open` |
| Ficheiros do `aria2c` com nomes tipo hash | Redireção do Hugging Face | Usa sempre `-o <nome>` |

## Serviços

| Sintoma | Causa | Correção |
|---------|-------|----------|
| Widget do Jellyfin na homepage: *Unexpected end of JSON input* | A homepage usa `/emby/...`, que o Jellyfin 12 já não aceita | `jf-compat` ([capítulo 18.3](18-homepage.html)) |
| Widget do Beszel não entra | Precisa de um superuser e de `version: 2` | [Capítulo 18.3](18-homepage.html) |
| Ghostfolio não arranca (erro TLS ao Postgres) | O Postgres local não tem TLS | `sslmode=disable` no `DATABASE_URL` |
| Fooocus: erro do `libGL` | Várias versões do OpenCV instaladas | Só o `opencv-contrib-python-headless` ([capítulo 8.6](08-imagens.html)) |
| Fooocus: "localhost is not accessible" | Versões recentes do FastAPI/Gradio | Fixar `fastapi`, `starlette` e `pydantic` ([capítulo 8.6](08-imagens.html)) |
| Tabby reinicia sem parar (`libcuda.so.1`) | O Docker da VM não vê a GPU | `nvidia-container-toolkit` e `--gpus all` ([capítulo 13.4](13-programacao.html)) |
| Vane, AnythingLLM ou VS Code: erro de ligação | A GPU está no ComfyUI | `gpu-switch llm` |
| Monica em baixo no Uptime Kuma (redireciona para `https://`) | `APP_ENV=production` força HTTPS | `APP_ENV=local` e `APP_DEBUG=false` ([capítulo 20.6](20-casa.html)) |
| Uma definição do Open WebUI não muda com a variável de ambiente | As do *Admin Panel* têm prioridade | Muda-a no *Admin Panel* |
| ai-toolkit: `CUDA out of memory` ou `Killed` | ComfyUI ligado, ou falta de swap | [Capítulo 10.6](10-lora.html) |

## Comandos úteis

```bash
# Host
qm list; pct list; gpu-switch status
free -h; uptime                      # RAM livre e carga
ip -br a; ip route                   # IP do Wi-Fi e rota
zpool status -x
journalctl -u wpa_supplicant@<wlan> -n 50

# Contentor media
docker ps --format "table {{.Names}}\t{{.Status}}"
docker logs --tail 50 <serviço>
docker system df

# VMs
journalctl -u comfyui -f             # VM 100
journalctl -u llama-server -f        # VM 101
nvidia-smi
```
