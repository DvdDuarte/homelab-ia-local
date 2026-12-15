---
title: 23. Próximos passos
nav_order: 24
---

# 23. Próximos passos e ideias

## Por fazer

| O quê | Porquê |
|-------|--------|
| **Mais RAM** (até 64 GB) | É o limite atual: com 32 GB não cabem as duas VMs nem mais serviços pesados |
| **Cabo para o MikroTik** | Acaba com o NAT pelo Wi-Fi e dá acesso pela VPN de fora de casa ([capítulo 3.5](03-rede.html)) |
| **Cópia das fotos fora de casa** | O único dado insubstituível ainda não tem cópia externa ([capítulo 6.5](06-backups.html)) |
| **Indexadores no Prowlarr** | Sem eles, os pedidos do Seerr ficam à espera |
| **Notificações** no Uptime Kuma e no Beszel | Para saberes quando algo vai abaixo sem abrir a página |
| Reserva do `.245` no router | Para o router não dar esse IP a outro aparelho |

## Serviços que valem a pena

| Serviço | Para quê | RAM |
|---------|----------|-----|
| **[Tailscale](https://tailscale.com)** | Aceder a tudo fora de casa sem abrir portas, mesmo antes do cabo para o MikroTik (*subnet router*) | ~50 MB |
| **[Vaultwarden](https://github.com/dani-garcia/vaultwarden)** | Gestor de passwords compatível com as apps do Bitwarden; substitui o `credenciais-servicos.txt` | ~50 MB |
| **[AdGuard Home](https://github.com/AdguardTeam/AdGuardHome)** | Bloqueia anúncios em toda a casa e dá nomes aos serviços (`jellyfin.casa`) | ~100 MB |
| **[Caddy](https://caddyserver.com)** | HTTPS e nomes em vez de `IP:porta` (o Vaultwarden precisa de HTTPS) | ~50 MB |
| **[Paperless-ngx](https://docs.paperless-ngx.com)** | Arquivar papelada com OCR e pesquisa; combina bem com o RAG | ~1 GB |
| **[Home Assistant](https://www.home-assistant.io)** | Domótica, alertas do homelab no telemóvel e consumo da impressora no Spoolman | VM de 2 a 4 GB |
| **[Syncthing](https://syncthing.net)** | Sincronizar pastas entre aparelhos | ~100 MB |
| **[n8n](https://n8n.io)** | Automatizações com o LLM local: resumir emails, classificar documentos | ~300 MB |
| [Navidrome](https://www.navidrome.org), [Audiobookshelf](https://www.audiobookshelf.org) | Música e audiolivros, melhores do que o Jellyfin para isso | ~100 MB |
| [Mealie](https://mealie.io), [Actual Budget](https://actualbudget.org), [Karakeep](https://karakeep.app) | Receitas, orçamento, guardar links com tags feitas pelo LLM | pouca |

Ordem sugerida: **Tailscale** → **cópia das fotos** → **AdGuard + Caddy + Vaultwarden** → o resto.

## Para não instalar

- **Plex / Emby:** o Jellyfin faz o mesmo sem contas nem pagamentos.
- **Kubernetes (k3s):** muita complexidade para um só servidor.
- **LocalAI, "Deep Research":** já cobertos pelo llama-server, Kokoro, Whisper, ComfyUI e o modo *Quality* do Vane.
- **Mais VMs:** prefere Docker no contentor `media`, e mede com `free -h` antes de juntar coisas.
