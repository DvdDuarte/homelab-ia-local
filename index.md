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
| 9 | [LoRA com a tua cara](09-lora.html) | Treinar o modelo de imagem com fotos tuas |
| 10 | [LLM](10-llm.html) | VM do LLM, Qwen4 Heretic, llama.cpp |
| 11 | [Chat, documentos e pesquisa](11-chat-pesquisa.html) | Open WebUI, RAG, AnythingLLM, SearXNG, Vane |
| 12 | [Programar](12-programacao.html) | VS Code (Continue, Cline), Tabby |
| 13 | [Voz](13-voz.html) | Kokoro (texto → voz) e Whisper (voz → texto) |

## Serviços da casa

| | Capítulo | O que tem |
|---|----------|-----------|
| 14 | [Contentor dos serviços](14-contentor-servicos.html) | Como estão organizados, portas, memória, atualizar |
| 15 | [Filmes e séries](15-multimedia.html) | Jellyfin, Sonarr, Radarr, Prowlarr, Bazarr, qBittorrent, Seerr, Tdarr |
| 16 | [Fotos](16-fotos.html) | Immich |
| 17 | [Homepage](17-homepage.html) | A página inicial com tudo |
| 18 | [Monitorização](18-monitorizacao.html) | Beszel, Scrutiny, Uptime Kuma |
| 19 | [Casa, carro e hobbies](19-casa.html) | HomeBox, InvenTree, Spoolman, LubeLogger, Ghostfolio, Monica |
| 20 | [Ferramentas](20-ferramentas.html) | IT-Tools, CyberChef, Stirling-PDF, NetBox |

## Manutenção

| | Capítulo | O que tem |
|---|----------|-----------|
| 21 | [Problemas e soluções](21-problemas.html) | Tudo o que já correu mal e como se resolveu |
| 22 | [Próximos passos](22-proximos-passos.html) | O que falta fazer e serviços que valem a pena |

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
