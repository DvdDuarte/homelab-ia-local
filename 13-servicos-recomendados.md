---
title: 13. Outros serviços para o servidor
nav_order: 14
---

# 13. Serviços recomendados para este servidor

Escolhidos para este hardware: i5-7500 de 4 *cores*, 32 GB de RAM já bem ocupados pela IA, pool de 3,4 TB e GPU Intel livre. Tudo corre bem em Docker no contentor `media`, ou num LXC próprio quando faz sentido separar.

## Prioridade alta (vale a pena já)

| Serviço | Para quê | RAM | Notas |
|---------|----------|-----|-------|
| **[Tailscale](https://tailscale.com)** ou WireGuard no host | Aceder a tudo fora de casa (Jellyfin no telemóvel, Immich a fazer backup na rua) sem abrir portas | ~50 MB | O servidor já não está ligado ao MikroTik, por isso a VPN atual não chega à rede 10.10.20.x. O Tailscale com *subnet router* resolve isso em 5 minutos. |
| **[Vaultwarden](https://github.com/dani-garcia/vaultwarden)** | Gestor de passwords compatível com as apps do Bitwarden | ~50 MB | Ideal para as credenciais todas deste homelab. Precisa de HTTPS (ver Caddy). |
| **[AdGuard Home](https://github.com/AdguardTeam/AdGuardHome)** | Bloqueia anúncios e rastreio em toda a casa, por DNS | ~100 MB | Também dá nomes bonitos aos serviços (`jellyfin.casa` → 10.10.20.120) |
| **[Caddy](https://caddyserver.com)** ou **Nginx Proxy Manager** | HTTPS e nomes em vez de `IP:porta` | ~50 MB | Com o AdGuard: `https://fotos.casa`, `https://filmes.casa`... |
| **Backups:** [Proxmox Backup Server](https://www.proxmox.com/en/proxmox-backup-server) ou `vzdump` para `tank/backups`, e **[Kopia](https://kopia.io)/restic** para a nuvem | Cópias das VMs, dos contentores e das fotos | ~200 MB a 1 GB | O passo mais importante depois de pôr fotos no Immich |
| **[Uptime Kuma](https://github.com/louislam/uptime-kuma)** | Avisa (Telegram, email) quando um serviço cai ou um disco falha | ~100 MB | |

## Úteis no dia a dia

| Serviço | Para quê |
|---------|----------|
| **[Paperless-ngx](https://docs.paperless-ngx.com)** | Digitaliza e arquiva papelada (faturas, contratos, garantias), com OCR e pesquisa. Combina bem com o RAG (capítulo 9). |
| **[Nextcloud](https://nextcloud.com)** ou **[Seafile](https://www.seafile.com)** | "Dropbox" próprio: sincronizar ficheiros entre PC e telemóvel, partilhar links |
| **[Syncthing](https://syncthing.net)** | Sincronização simples de pastas entre aparelhos, sem servidor central |
| **[Home Assistant](https://www.home-assistant.io)** (VM própria, 2 a 4 GB) | Domótica: luzes, tomadas, sensores, e alertas do homelab no telemóvel |
| **[Audiobookshelf](https://www.audiobookshelf.org)** | Audiolivros e podcasts, com app própria |
| **[Navidrome](https://www.navidrome.org)** | Streaming de música (API Subsonic), mais leve e melhor para música do que o Jellyfin |
| **[Mealie](https://mealie.io)** ou **[Tandoor](https://tandoor.dev)** | Receitas e listas de compras |
| **[Actual Budget](https://actualbudget.org)** | Orçamento pessoal, local |
| **[Stirling-PDF](https://github.com/Stirling-Tools/Stirling-PDF)** | Juntar, cortar, comprimir e converter PDFs sem os mandar para sites |

## Ligados à IA que já tens

| Serviço | Para quê |
|---------|----------|
| **[SearXNG](https://github.com/searxng/searxng)** | Instalado: ver [capítulo 14](14-searxng.html). |
| **[n8n](https://n8n.io)** | Automatizações com o LLM local: resumir emails, classificar documentos do Paperless, alertas |
| **[Whisper](https://github.com/ahmetoner/whisper-asr-webservice)** (`faster-whisper`) | Transcrição de áudio para texto, por exemplo para dar legendas ao Bazarr |
| **[Karakeep](https://karakeep.app)** | Guardar links e artigos, com tags automáticas feitas pelo LLM |

## Para não instalar agora

- **Plex / Emby:** o Jellyfin faz o mesmo sem contas nem pagamentos.
- **Kubernetes (k3s):** muita complexidade para um só servidor.
- **Mais VMs pesadas:** a RAM está no limite com a IA. Prefere contentores LXC ou Docker, e mede com `free -h` antes de juntar coisas.

## Por onde começar

1. **Tailscale**: acesso de fora, sem riscos.
2. **Backups** das fotos e dos `/opt/stack/*/config`.
3. **AdGuard Home + Caddy + Vaultwarden**: nomes, HTTPS e um sítio seguro para todas as passwords.
4. O resto à medida da vontade.

## Instalados: IT-Tools e CyberChef

| Serviço | Porta | Para quê |
|---------|-------|----------|
| **[IT-Tools](https://github.com/CorentinTh/it-tools)** | 8082 | ~80 utilitários: passwords, UUIDs, calculadora de subredes, JSON↔YAML, JWT, hashes, cron, regex, QR codes, datas |
| **[CyberChef](https://github.com/gchq/CyberChef)** | 8083 | "Receitas" que encadeiam operações (Base64, compressão, cifras, extrair IPs...) para analisar e transformar dados |

Os dois correm só no browser: o que colas não sai da tua rede.

`/opt/stack/tools/docker-compose.yml`:

```yaml
services:
  it-tools:
    image: ghcr.io/corentinth/it-tools:latest
    container_name: it-tools
    restart: unless-stopped
    ports: ["8082:80"]
  cyberchef:
    image: ghcr.io/gchq/cyberchef:latest
    container_name: cyberchef
    restart: unless-stopped
    ports: ["8083:8080"]   # a imagem do CyberChef escuta na 8080, não na 80
```
