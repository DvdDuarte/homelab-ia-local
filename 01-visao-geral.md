---
title: 1. Visão geral
nav_order: 2
---

# 1. Visão geral do servidor

Um só PC com Proxmox faz três coisas:

1. **IA local, sem censura**: gerar imagens (ComfyUI) e conversar e programar com um LLM (Qwen4), na RTX 3060.
2. **Serviços de casa**: filmes e séries, fotos, monitorização, inventários e ferramentas, em Docker.
3. **Backups** de tudo isto, no próprio servidor.

## Hardware

| Peça | Modelo |
|------|--------|
| CPU | Intel Core i5-7500 (4 cores / 4 threads) |
| Motherboard | ASUS PRIME Z270-A |
| RAM | 32 GB DDR4 (a motherboard aceita até 64 GB) |
| GPU para a IA | NVIDIA RTX 3060 12 GB, entregue às VMs (passthrough) |
| GPU do host | Intel HD 630: consola do Proxmox e conversão de vídeo (Quick Sync) |
| SSD | 480 GB: Proxmox, VMs e contentores (LVM-thin) |
| HDDs | 4 × 2 TB em ZFS RAIDZ2 (pool `tank`, ~3,4 TB úteis) |
| Rede | Wi-Fi USB RTL8812AU (ligação à internet) + Ethernet 1 GbE |
| Proxmox | VE 9.2, kernel 7.0 |

## O que corre onde

```
 Router MEO (192.168.1.254) ── Wi-Fi ── host Proxmox 192.168.1.245
                                          │  vmbr0 10.10.20.100 (NAT para o Wi-Fi)
        ┌─────────────────┬───────────────┼────────────────┬─────────────────┐
   VM 100 comfyui    VM 101 llm-coder   CT 120 media      CT 130 pbs      CT 102 dispatch
   10.10.20.101      10.10.20.102       10.10.20.120      10.10.20.130    10.10.20.110
   ComfyUI, Fooocus  Qwen4, Open WebUI, Docker: todos     Backups         (projeto à parte)
        └── RTX 3060: só uma das duas ──┘ os serviços
```

| Máquina | IP | O que tem | Capítulo |
|---------|----|-----------|----------|
| Host Proxmox | `192.168.1.245` (Wi-Fi), `10.10.20.100` | Interface web `:8006`, scripts da GPU e do Wi-Fi | [2](02-proxmox.html), [3](03-rede.html) |
| VM 100 `comfyui` | `10.10.20.101` | ComfyUI `:8188`, Fooocus `:7865` | [8](08-imagens.html) |
| VM 101 `llm-coder` | `10.10.20.102` | llama-server `:8080`, Open WebUI `:3000`, Tabby `:8070` | [11](11-llm.html) |
| CT 120 `media` | `10.10.20.120` | Todos os serviços em Docker (lista no [capítulo 15](15-contentor-servicos.html)) | 15 a 21 |
| CT 130 `pbs` | `10.10.20.130` | Proxmox Backup Server `:8007` | [6](06-backups.html) |
| CT 102 `dispatch` | `10.10.20.110` | Outro projeto, documentado à parte | — |

As duas VMs usam a mesma RTX 3060, por isso **só uma está ligada de cada vez**. Troca-se no painel da GPU ([capítulo 7](07-gpu.html)).

## Memória: o limite deste servidor

Os 32 GB estão quase todos ocupados:

| O quê | RAM |
|-------|-----|
| VM de IA ligada (ComfyUI **ou** LLM) | 20 GB |
| CT 120 `media` (serviços) | 8 GB |
| CT 130 `pbs` + CT 102 `dispatch` | 2,5 GB |
| Cache do ZFS (ARC) | 2 GB |
| Proxmox | ~1,5 GB |

Ligar uma VM de 22 GB com tudo o resto a correr já esgotou a memória uma vez: o servidor deixou de responder. Por isso o painel da GPU recusa ligar uma VM se não houver RAM livre para ela. Antes de juntar serviços pesados, mede com `free -h` no host. Mais RAM resolve isto de vez.

## Passwords e chaves

Nada de passwords neste manual nem no repositório. As credenciais de cada serviço estão no ficheiro **`credenciais-servicos.txt`**, no PC. Os segredos dos serviços (passwords de bases de dados, chaves de API) estão nos ficheiros `.env` ao lado de cada `docker-compose.yml`, com `chmod 600`.

## Convenções

- Os IPs `10.10.20.x` e `192.168.1.x` são os desta casa. Adapta-os à tua rede.
- `pvew`, `media`, `comfyui` e `llm` são atalhos SSH do PC (`~/.ssh/config`) para o host, o CT 120 e as duas VMs.
- Os ficheiros de configuração completos estão na pasta [`ferramentas/`](https://github.com/DvdDuarte/homelab-ia-local/tree/main/ferramentas) do repositório.
