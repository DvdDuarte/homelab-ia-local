---
title: Início
nav_order: 1
---

# Homelab em Proxmox: IA local e serviços de casa

Manual de um servidor caseiro que corre **IA 100 % local** (imagens e um LLM sem censura numa RTX 3060 de 12 GB) e os **serviços da casa** (filmes, fotos, monitorização, inventários), com backups.

Um capítulo por tema. Começa pela visão geral; depois vai direto ao tema que precisas.

## Base

| | Capítulo | O que tem |
|---|----------|-----------|
| 1 | [Visão geral](01-visao-geral.html) | Hardware, o que corre onde, memória, passwords |
| 2 | [Proxmox](02-proxmox.html) | BIOS, IOMMU, reservar a GPU, imagem cloud, contentores |
| 3 | [Rede](03-rede.html) | Wi-Fi USB, IP fixo, NAT, WireGuard, passagem para o MikroTik |
| 4 | [Acesso](04-acesso.html) | Chegar aos serviços do PC e do telemóvel, widgets do Android, todos os endereços |
| 5 | [Discos](05-discos.html) | ZFS RAIDZ2, datasets, manutenção |
| 6 | [Backups](06-backups.html) | Proxmox Backup Server, retenção, restaurar, cópias fora de casa |

## Inteligência artificial

| | Capítulo | O que tem |
|---|----------|-----------|
| 7 | [Partilhar a GPU](07-gpu.html) | Trocar a RTX 3060 entre imagens e LLM, painel, proteção de RAM |
| 8 | [Imagens](08-imagens.html) | VM do ComfyUI, Z-Image Turbo, workflows, Fooocus |
| 9 | [Vídeo e modelos 3D](09-video-3d.html) | Pixal3D, TRELLIS.2, LTX-2 e Wan 2.2 no ComfyUI (ainda por instalar) |
| 10 | [LoRA com a tua cara](10-lora.html) | Treinar o modelo de imagem com fotos tuas |
| 11 | [LLM](11-llm.html) | VM do LLM, Qwen4 Heretic, llama.cpp |
| 12 | [Chat, documentos e pesquisa](12-chat-pesquisa.html) | Open WebUI, RAG, AnythingLLM, SearXNG, Vane |
| 13 | [Programar](13-programacao.html) | VS Code (Continue, Cline), Tabby |
| 14 | [Voz](14-voz.html) | Kokoro (texto → voz) e Whisper (voz → texto) |

## Serviços da casa

| | Capítulo | O que tem |
|---|----------|-----------|
| 15 | [Contentor dos serviços](15-contentor-servicos.html) | Como estão organizados, portas, memória, atualizar |
| 16 | [Filmes e séries](16-multimedia.html) | Jellyfin, Sonarr, Radarr, Prowlarr, Bazarr, qBittorrent, Seerr, Tdarr; [como pedir filmes e séries](16-pedir-filmes.html) |
| 17 | [Fotos](17-fotos.html) | Immich |
| 18 | [Homepage](18-homepage.html) | A página inicial com tudo, e botões para ligar e desligar serviços |
| 19 | [Monitorização](19-monitorizacao.html) | Beszel, Scrutiny, Uptime Kuma |
| 20 | [Casa, carro e hobbies](20-casa.html) | HomeBox, InvenTree, Spoolman, LubeLogger, Ghostfolio, Monica |
| 21 | [Ferramentas](21-ferramentas.html) | IT-Tools, CyberChef, Stirling-PDF, NetBox |

## Manutenção

| | Capítulo | O que tem |
|---|----------|-----------|
| 22 | [Problemas e soluções](22-problemas.html) | Tudo o que já correu mal e como se resolveu |
| 23 | [Próximos passos](23-proximos-passos.html) | O que falta fazer e serviços que valem a pena |

## Num relance

```
 Router MEO ── Wi-Fi ── Proxmox 192.168.1.245 / 10.10.20.100
                          ├─ VM 100 comfyui  .101  imagens  ┐ RTX 3060:
                          ├─ VM 101 llm      .102  LLM      ┘ uma de cada vez
                          ├─ CT 120 media    .120  todos os serviços (Docker)
                          ├─ CT 130 pbs      .130  backups
                          └─ pool ZFS tank   4 × 2 TB RAIDZ2
```

Ficheiros de configuração: pasta [`ferramentas/`](https://github.com/DvdDuarte/homelab-ia-local/tree/main/ferramentas). Workflows do ComfyUI: pasta [`workflows/`](https://github.com/DvdDuarte/homelab-ia-local/tree/main/workflows).

> **Conteúdo sem censura:** os modelos "heretic" e NSFW respondem e geram sem filtros. Usa-os só com conteúdo legal e de adultos que consentem. Nunca com menores, e nunca com imagens de pessoas reais sem o seu consentimento.
