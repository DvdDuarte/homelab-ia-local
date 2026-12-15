---
title: Início
nav_order: 1
---

# Homelab de IA local em Proxmox

Este manual explica, passo a passo, como montar dois serviços de IA **100 % locais** num servidor Proxmox com **uma única RTX 3060 de 12 GB**:

| VM | Para quê | Stack | Modelo principal |
|----|----------|-------|------------------|
| **100 `comfyui`** | Gerar e editar imagens | Ubuntu 26.04 + NVIDIA 620 + PyTorch 2.14 (CUDA 13) + ComfyUI | **Z-Image Turbo** (normal e versão NSFW v2) |
| **101 `llm-coder`** | Assistente de programação e conversa | Ubuntu 26.04 + NVIDIA 620 + CUDA 13 + llama.cpp + Open WebUI | **Qwen4-35B-A3B Heretic** (sem censura) |

A GPU só pode estar entregue a **uma VM de cada vez**. Um script no host (`gpu-switch`) desliga uma VM e arranca a outra.

## Hardware de referência

| Peça | Modelo |
|------|--------|
| CPU | Intel Core i5-7500 (4 cores / 4 threads) |
| Motherboard | ASUS PRIME Z270-A |
| RAM | 32 GB DDR4 |
| GPU | NVIDIA GeForce RTX 3060 LHR 12 GB (passthrough) |
| GPU do host | Intel HD 630 (integrada, usada para a consola do Proxmox) |
| Disco do sistema | SSD 480 GB (Proxmox + discos das VMs, LVM-thin) |
| Rede | Ethernet 1 GbE + Wi-Fi USB RTL8812AU (uplink para a internet) |
| Proxmox | VE 9.2, kernel 7.0 |

## Arquitetura

```
 PC (WireGuard, split tunnel) ──► Router MikroTik ──► (VLAN do homelab)
                                                         │
                         ┌───────────────────────────────┴──────────────┐
                         │ Proxmox VE (host)                            │
                         │  vmbr0 10.10.20.100/24  ◄── NAT ──► Wi-Fi    │
                         │   ├─ VM 100 comfyui    10.10.20.101 :8188    │
                         │   └─ VM 101 llm-coder  10.10.20.102 :8080/:3000
                         │        RTX 3060 ──► só uma VM de cada vez    │
                         └──────────────────────────────────────────────┘
```

Os IPs são exemplos de uma rede privada. Adapta-os à tua.

## Ordem de leitura

1. [Rede e WireGuard](01-rede-wireguard.md): porque é que a VPN cortava a internet e como resolver
2. [Preparar o host Proxmox](02-proxmox-host.md): BIOS, IOMMU, vfio, rede e Wi-Fi
3. [VM ComfyUI](03-vm-comfyui.md)
4. [VM LLM de programação](04-vm-llm.md)
5. [Alternar a GPU entre VMs](05-alternar-gpu.md)
6. [Escolha dos modelos](06-modelos.md)
7. [Resolução de problemas](07-problemas.md)
8. [Criar uma LoRA com a tua cara](08-lora-pessoal.md)
9. [RAG: conversar com os teus documentos](09-rag.md)
10. [LLM no VS Code](10-vscode.md)
11. [Discos e RAID (ZFS)](11-armazenamento-raid.md)
12. [Jellyfin, Immich, arr e Homepage](12-media-homepage.md)
13. [Outros serviços para o servidor](13-servicos-recomendados.md)
14. [SearXNG: pesquisa privada](14-searxng.md)
15. [Monitorização: Beszel e Scrutiny](15-monitorizacao.md)
16. [Vane, SillyTavern, voz, HomeBox, LubeLogger e Tdarr](16-servicos-extra.md)
17. [Backups: Proxmox Backup Server](17-backups-pbs.md)
18. [InvenTree, finanças, PDF, RAG, Whisper e Fooocus](18-mais-servicos.md)
19. [Netbox, Tabby e widgets no Android](19-netbox-tabby-widgets.md)

> **Nota sobre conteúdo sem censura:** os modelos "abliterated/heretic" e NSFW respondem e geram sem filtros. Usa-os só com conteúdo legal, de adultos que consentem. Nunca com menores e nunca com imagens de pessoas reais sem o seu consentimento.
