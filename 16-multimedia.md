---
title: 16. Filmes e séries
nav_order: 17
has_children: true
---

# 16. Filmes e séries: Jellyfin e a "arr suite"

| Serviço | Porta | Para quê |
|---------|-------|----------|
| **Jellyfin** | 8096 | Ver filmes, séries e música (TV, telemóvel e browser) |
| **Seerr** | 5055 | Pedir um filme ou série com um clique |
| **Sonarr** / **Radarr** | 8989 / 7878 | Gerem séries / filmes: procuram, mandam descarregar, renomeiam e organizam |
| **Prowlarr** | 9696 | Gere os indexadores (fontes de pesquisa) do Sonarr e do Radarr |
| **Bazarr** | 6767 | Legendas em português e inglês |
| **qBittorrent** | 8080 | Cliente de torrents |
| FlareSolverr | 8191 | Ajuda o Prowlarr com sites protegidos por Cloudflare |
| **Tdarr** | 8265 | Converte a biblioteca para HEVC para poupar espaço |

Todos no contentor `media`: os primeiros em [`/opt/stack/media`](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/media/docker-compose.yml), o Tdarr em `/opt/stack/extras`.

> **Uso legal:** a arr suite é só automação. Usa-a com conteúdo que tens direito a descarregar: domínio público, licenças livres, ou cópias das tuas próprias compras, conforme a lei do teu país.


## Como pedir um filme ou uma série

Os pedidos fazem-se no **Seerr** (`http://10.10.20.120:5055`), não no Jellyfin nem no Sonarr/Radarr. Entras com a conta do Jellyfin, procuras o título e carregas em **Pedir**. O resto é automático: o Seerr passa o pedido ao Radarr (filmes) ou ao Sonarr (séries), que o procuram pelo Prowlarr e o mandam descarregar no qBittorrent; no fim o ficheiro vai para a biblioteca, o Bazarr junta as legendas e o filme aparece no Jellyfin.

O Jellyfin só **mostra** o que já está na biblioteca. O Sonarr e o Radarr também aceitam pedidos diretos (*Add New*), mas o Seerr é mais simples e é o que as outras pessoas da casa devem usar.

Guia completo, passo a passo: [Pedir filmes e séries](16-pedir-filmes.html).

## 16.1 Como as peças encaixam

```
Seerr ──pedido──► Sonarr/Radarr ──pesquisa──► Prowlarr ──► indexadores
                        │
                        └──manda descarregar──► qBittorrent ──► /data/torrents/tv|movies
Sonarr/Radarr ◄──acabou─────────────────────────────────────────────┘
      │ hardlink + renomear
      ▼
/data/media/tv|movies ──► Jellyfin ──► TV / telemóvel
                       └─► Bazarr (legendas)
```

As pastas são iguais dentro de todos os contentores:

```
/data
├── torrents/{movies,tv,music}   ← o qBittorrent descarrega aqui
└── media/{movies,tv,music}      ← a biblioteca do Jellyfin
```

`torrents` e `media` estão no mesmo dataset ZFS para os *hardlinks* funcionarem ([capítulo 5.3](05-discos.html)).

## 16.2 Jellyfin

```bash
cd /opt/stack/media && docker-compose up -d
```

1. Abre `http://10.10.20.120:8096` e faz o assistente (Português, utilizador admin).
2. Bibliotecas: **Filmes** → `/data/media/movies`, **Séries** → `/data/media/tv`, **Música** → `/data/media/music`.
3. **Painel → Geral → Nome do servidor:** `Homelab` (sem isto aparece o código do contentor, por exemplo `69009a262763`).
4. **Painel → Reprodução → Transcodificação:** *Intel QuickSync (QSV)*, dispositivo `/dev/dri/renderD128`, descodificação para H264, HEVC e VP9, e *tone mapping*.

Confirma que vê a GPU Intel:

```bash
docker exec jellyfin /usr/lib/jellyfin-ffmpeg/vainfo --display drm --device /dev/dri/renderD128
```

**Apps:** Jellyfin para Android/iOS, Android TV, LG/Samsung, ou **Findroid**/**Swiftfin**. Servidor: `http://10.10.20.120:8096`.

## 16.3 qBittorrent, Prowlarr, Sonarr, Radarr e Bazarr

Já estão ligados entre si. Para os fazer de raiz:

| Onde | O quê |
|------|-------|
| **qBittorrent** → Opções → Downloads | Pasta `/data/torrents`; categorias `tv` → `/data/torrents/tv`, `movies` → `/data/torrents/movies`. Muda a password do `admin` (a temporária está em `docker logs qbittorrent`) |
| **Sonarr** → Settings → Media Management | Root folder `/data/media/tv`; *Rename Episodes* e *Use Hardlinks instead of Copy* |
| **Sonarr** → Settings → Download Clients | qBittorrent, host `qbittorrent`, porta `8080`, categoria `tv` |
| **Radarr** | Igual, com root `/data/media/movies` e categoria `movies` |
| **Prowlarr** → Settings → Apps | Sonarr (`http://sonarr:8989`) e Radarr (`http://radarr:7878`) com as API keys (Settings → General) |
| **Prowlarr** → Settings → Indexers | Proxy FlareSolverr `http://flaresolverr:8191` |
| **Prowlarr** → Indexers → Add | Os indexadores que quiseres. São passados sozinhos ao Sonarr e ao Radarr |
| **Bazarr** → Settings → Sonarr/Radarr | Hosts `sonarr` / `radarr` com as API keys; perfil de línguas "Português, English" |

Na primeira visita, Sonarr, Radarr, Prowlarr e Bazarr pedem utilizador e password: escolhe *Forms* e "Disabled for local addresses" para não pedir login dentro de casa.

**Qualidade** (Settings → Profiles): *HD-1080p* para não encher o disco. Um filme 1080p tem 2 a 10 GB; 3,4 TB dão para ~500 filmes.

> Falta adicionares **indexadores no Prowlarr**: sem eles, os pedidos ficam à espera.

## 16.4 Seerr (pedidos)

Já configurado com a conta de administrador do Jellyfin, as bibliotecas Filmes e Séries, o Sonarr e o Radarr com o perfil HD-1080p, e idioma e região de Portugal.

Entra em `http://10.10.20.120:5055` com a conta do Jellyfin. Para outras pessoas: *Users → Import Jellyfin Users* e dá-lhes permissão para pedir.

Fluxo: pedes um filme no Seerr → o Radarr procura-o pelo Prowlarr → o qBittorrent descarrega → o Radarr cria um *hardlink* em `/data/media/movies` → aparece no Jellyfin → o Bazarr junta as legendas.

Para o refazer de raiz: abre o Seerr, escolhe **Jellyfin** (URL `http://jellyfin:8096`), entra com a conta do Jellyfin, sincroniza as bibliotecas e junta em **Services** o Sonarr (`sonarr`, 8989) e o Radarr (`radarr`, 7878).

## 16.5 Tdarr: poupar espaço com HEVC

O Tdarr percorre a biblioteca e reconverte cada ficheiro segundo regras (*flows*). Passar H.264 para **HEVC** poupa normalmente **40 a 50 %** sem perda visível, e com a GPU Intel não carrega o CPU.

1. Abre `http://10.10.20.120:8265` → **Libraries → Library +**.
2. **Source:** `/media/movies` (e outra biblioteca para `/media/tv`). **Transcode cache:** `/temp`.
3. **Transcode options → Flows:** um flow de exemplo de HEVC com o encoder `hevc_qsv`, ou o plugin clássico *Boosh-Transcode Using QSV GPU & FFMPEG*.
4. **Nodes:** no nó `media-qsv` põe **1 worker de GPU** e 0 de CPU.
5. Testa primeiro com uma pasta pequena e confirma no Jellyfin que o ficheiro abre.

> O Tdarr **substitui** o ficheiro original. Começa com uma biblioteca de teste. O Sonarr e o Radarr veem o ficheiro novo na análise seguinte (*Refresh & Scan*).
