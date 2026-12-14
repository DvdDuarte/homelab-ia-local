---
title: 12. Jellyfin, Immich, arr e Homepage
nav_order: 13
---

# 12. Media server, fotos, arr suite e Homepage

Todos estes serviços correm em Docker num único contentor LXC (`media`, 10.10.20.120). Um LXC partilha o kernel do host, por isso gasta muito menos RAM do que uma VM e pode usar a **GPU Intel integrada** (Quick Sync) para converter vídeo, deixando a RTX 3060 livre para a IA.

| Serviço | Porta | Para quê |
|---------|-------|----------|
| **Homepage** | 3000 | Página inicial com tudo |
| Painel da GPU | 8099 | Botões para dar a RTX 3060 ao ComfyUI ou ao LLM |
| **Jellyfin** | 8096 | Ver filmes, séries e música (app para TV, telemóvel e browser) |
| **Immich** | 2283 | Fotos e vídeos do telemóvel, tipo Google Fotos |
| **Seerr** | 5055 | Pedir um filme ou série com um clique |
| **Sonarr** / **Radarr** | 8989 / 7878 | Gerem séries / filmes: procuram, mandam descarregar, renomeiam e organizam |
| **Prowlarr** | 9696 | Gere os indexadores (fontes de pesquisa) para o Sonarr e o Radarr |
| **Bazarr** | 6767 | Descarrega legendas (PT e EN) |
| **qBittorrent** | 8080 | Cliente de torrents |
| FlareSolverr | 8191 | Ajuda o Prowlarr com sites protegidos por Cloudflare |

## 12.1 Como as peças encaixam

```
Seerr ──pedido──► Sonarr/Radarr ──pesquisa──► Prowlarr ──► indexadores
                        │
                        └──manda descarregar──► qBittorrent ──► /data/torrents/tv|movies
                                                                     │
Sonarr/Radarr ◄──acabou──────────────────────────────────────────────┘
      │ hardlink + renomear
      ▼
/data/media/tv|movies ──► Jellyfin ──► TV / telemóvel
                       └─► Bazarr (legendas)
```

Pastas no pool ZFS (capítulo 11), iguais dentro de todos os contentores:

```
/data
├── torrents/{movies,tv,music}   ← o qBittorrent descarrega aqui
├── media/{movies,tv,music}      ← a biblioteca do Jellyfin
└── photos/immich                ← fotos do Immich (dataset tank/photos)
```

> **Uso legal:** a arr suite é só uma ferramenta de automação. Usa-a com conteúdo que tens direito a descarregar: obras em domínio público, conteúdo com licença livre, ou cópias das tuas próprias compras, conforme a lei do teu país.

## 12.2 Criar o contentor

No host:

```bash
pct create 120 local:vztmpl/debian-13-standard_13.6-1_amd64.tar.zst \
  --hostname media --cores 4 --memory 5120 --swap 2048 --rootfs local-lvm:40 \
  --net0 name=eth0,bridge=vmbr0,ip=10.10.20.120/24,gw=10.10.20.100 \
  --nameserver "1.1.1.1 9.9.9.9" --unprivileged 1 --features nesting=1,keyctl=1 --onboot 1

# GPU Intel (Quick Sync). O gid tem de ser o do grupo render DENTRO do contentor (getent group render)
pct set 120 --dev0 /dev/dri/renderD128,gid=992 --dev1 /dev/dri/card0,gid=44

# Pool ZFS. uid 1000 no contentor = 101000 no host (contentor sem privilégios)
chown -R 101000:101000 /tank/data /tank/photos
pct set 120 --mp0 /tank/data,mp=/data --mp1 /tank/photos,mp=/data/photos
pct start 120
```

Dentro do contentor:

```bash
apt install -y docker.io docker-compose vainfo
useradd -u 1000 -M -s /usr/sbin/nologin media
```

Os ficheiros `docker-compose.yml` estão na pasta [`ferramentas/`](https://github.com/DvdDuarte/homelab-ia-local/tree/main/ferramentas) deste repositório. Ficam em `/opt/stack/media`, `/opt/stack/immich` e `/opt/stack/homepage`. As configurações vivem no SSD (`/opt/stack/*/config`) e os dados no pool.

## 12.3 Jellyfin

```bash
cd /opt/stack/media && docker-compose up -d
```

1. Abre `http://10.10.20.120:8096` e entra (ou faz o assistente: idioma Português, utilizador admin).
2. Bibliotecas: **Filmes** → `/data/media/movies`, **Séries** → `/data/media/tv`, **Música** → `/data/media/music`.
3. **Painel → Reprodução → Transcodificação:** *Intel QuickSync (QSV)*, dispositivo `/dev/dri/renderD128`, ativa a descodificação para H264, HEVC, VP9 e o *tone mapping*.

Confirma que o contentor vê a GPU:

```bash
docker exec jellyfin /usr/lib/jellyfin-ffmpeg/vainfo --display drm --device /dev/dri/renderD128
```

**Apps:** Jellyfin para Android/iOS, Android TV, LG/Samsung, ou **Findroid**/**Swiftfin**. Servidor: `http://10.10.20.120:8096`.

## 12.4 qBittorrent, Prowlarr, Sonarr, Radarr e Bazarr

Já ficam ligados entre si. Se os fizeres de raiz:

| Onde | O quê |
|------|-------|
| **qBittorrent** → Opções → Downloads | Pasta `/data/torrents`; categorias `tv` → `/data/torrents/tv`, `movies` → `/data/torrents/movies`. Muda a password do `admin` (a temporária está em `docker logs qbittorrent`). |
| **Sonarr** → Settings → Media Management | Root folder `/data/media/tv`; ativa *Rename Episodes* e *Use Hardlinks instead of Copy* |
| **Sonarr** → Settings → Download Clients | qBittorrent, host `qbittorrent`, porta `8080`, categoria `tv` |
| **Radarr** | Igual, com root `/data/media/movies` e categoria `movies` |
| **Prowlarr** → Settings → Apps | Sonarr (`http://sonarr:8989`) e Radarr (`http://radarr:7878`) com as respetivas API keys (Settings → General) |
| **Prowlarr** → Settings → Indexers | Proxy FlareSolverr `http://flaresolverr:8191` |
| **Prowlarr** → Indexers → Add | Os indexadores que quiseres usar. São sincronizados sozinhos para o Sonarr e o Radarr. |
| **Bazarr** → Settings → Sonarr/Radarr | Host `sonarr` / `radarr`, com as API keys. Languages: crie um perfil "Português, English". |

Na primeira visita, o Sonarr, o Radarr, o Prowlarr e o Bazarr pedem para criares um utilizador e uma password: escolhe *Forms* e "Disabled for local addresses", se não quiseres login dentro de casa.

**Qualidade recomendada** (Settings → Profiles): *HD-1080p* para não encher o disco. Um filme 1080p tem 2 a 10 GB, e 3,4 TB dão para ~500 filmes.

## 12.5 Seerr (pedidos)

1. Abre `http://10.10.20.120:5055` e escolhe **Jellyfin**.
2. URL `http://jellyfin:8096`, entra com a conta do Jellyfin e sincroniza as bibliotecas.
3. Em **Services** junta o Sonarr (`sonarr`, 8989) e o Radarr (`radarr`, 7878) com as API keys e as pastas raiz.

A partir daí, quem tem conta no Jellyfin pode pedir filmes no Seerr e eles aparecem sozinhos no Jellyfin.

## 12.6 Immich (fotos)

Usa o `docker-compose.yml` oficial da [última versão](https://github.com/immich-app/immich/releases/latest), com três mudanças no `.env` e no compose:

```bash
UPLOAD_LOCATION=/data/photos/immich             # no pool ZFS
DB_DATA_LOCATION=/opt/stack/immich/postgres     # base de dados no SSD
DB_PASSWORD=<aleatória>
```

E ativa a aceleração Intel (descomenta os blocos `extends`):

- `immich-server` → `hwaccel.transcoding.yml`, serviço `quicksync`
- `immich-machine-learning` → `hwaccel.ml.yml`, serviço `openvino`, e imagem com o sufixo `-openvino`

Depois:

1. Abre `http://10.10.20.120:2283` e cria a conta de administrador.
2. No telemóvel instala a app **Immich**, servidor `http://10.10.20.120:2283`, e ativa o **backup automático** das fotos.
3. **Administração → Trabalhos:** o reconhecimento facial e a pesquisa inteligente ("praia ao pôr do sol") correm na GPU Intel.

> As fotos são o dado mais valioso do servidor. Faz backup fora de casa (capítulo 11.6).

## 12.7 Homepage e painel da GPU

A [Homepage](https://gethomepage.dev) junta tudo numa página, com o estado de cada contentor e widgets (o que está a passar no Jellyfin, a fila do Sonarr e do Radarr, número de fotos no Immich).

```
/opt/stack/homepage/
├── docker-compose.yml     # homepage + gpu-control
├── .env                   # chaves das APIs (nunca no git)
└── config/
    ├── services.yaml      # os cartões e links
    ├── settings.yaml      # tema, idioma, grupos
    ├── widgets.yaml       # CPU, RAM, data
    └── bookmarks.yaml     # links para o manual
```

As chaves vão para o `.env` como `HOMEPAGE_VAR_<NOME>` e usam-se no YAML como `{{HOMEPAGE_VAR_<NOME>}}`:

| Variável | Onde a tiras |
|----------|--------------|
| `HOMEPAGE_VAR_JELLYFIN_KEY` | Jellyfin → Painel → Chaves de API → + |
| `HOMEPAGE_VAR_IMMICH_KEY` | Immich → Conta → Chaves de API |
| `HOMEPAGE_VAR_SONARR_KEY` / `RADARR_KEY` | Settings → General → API Key |

### Botão para trocar a GPU

O painel `gpu-control` (porta 8099) é uma pequena app Python (`ferramentas/gpu-control/app.py`) que faz o mesmo que o `gpu-switch`, mas pela API do Proxmox: desliga uma VM, espera, e liga a outra. Mostra também o estado de cada uma e os links para o ComfyUI e o chat.

Usa um token do Proxmox que **só pode ligar e desligar as VMs 100 e 101**:

```bash
pveum role add GPUSwitch -privs "VM.PowerMgmt VM.Audit"
pveum user add gpuswitch@pve --comment "Painel da GPU"
pveum acl modify /vms/100 -user gpuswitch@pve -role GPUSwitch
pveum acl modify /vms/101 -user gpuswitch@pve -role GPUSwitch
pveum user token add gpuswitch@pve panel --privsep 0
```

Põe o `PVE_TOKEN_ID=gpuswitch@pve!panel` e o `PVE_TOKEN_SECRET` no `.env` e arranca:

```bash
cd /opt/stack/homepage && docker-compose up -d --build
```

## 12.8 Aceder a partir de casa

O servidor está na rede 10.10.20.x, atrás do Wi-Fi do host (192.168.1.245). Para os aparelhos da rede de casa chegarem lá, há duas opções:

**No router (recomendado: serve para TVs e telemóveis):** cria uma rota estática *10.10.20.0/24 via 192.168.1.245*. Nos routers da MEO fica em *Rede local → Encaminhamento / Rotas estáticas*.

**Só no PC (Windows, PowerShell como administrador):**

```powershell
route -p add 10.10.20.0 mask 255.255.255.0 192.168.1.245
```

Depois abre `http://10.10.20.120:3000`.

## 12.9 Memória

O host tem 32 GB. Distribuição pensada para correr tudo ao mesmo tempo, com **uma** VM de IA de cada vez:

| O quê | RAM |
|-------|-----|
| VM de IA ligada (ComfyUI 20 GB **ou** LLM 22 GB) | 20 a 22 GB |
| Contentor `media` | 5 GB |
| Outros contentores pequenos | ~1 GB |
| Cache do ZFS (ARC) | 2 GB |
| Proxmox | ~1,5 GB |

Com 22 GB o LLM continua a gerar ~10 *tokens*/s.

## 12.10 Atualizar

```bash
cd /opt/stack/media    && docker-compose pull && docker-compose up -d
cd /opt/stack/homepage && docker-compose pull && docker-compose up -d
cd /opt/stack/immich   && docker-compose pull && docker-compose up -d   # lê antes as notas da versão do Immich
docker image prune -f
```

## Widgets do Jellyfin e do Beszel (correções)

- **Jellyfin 12 + Homepage 2.10:** o widget do Homepage ainda chama `/emby/...`, caminho que o Jellyfin 12 já não aceita (dá *Unexpected end of JSON input*). Um nginx minúsculo (`jf-compat`, no compose da homepage) traduz `/emby/x` para `/x`, e o widget aponta para `url: http://jf-compat`. Configuração em [`ferramentas/homepage/jf-compat/default.conf`](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/homepage/jf-compat/default.conf). Quando o Homepage corrigir isto, volta a pôr `url: http://10.10.20.120:8096` e apaga o `jf-compat`.
- **Beszel:** o widget entra como **superuser** (coleção `_superusers`), não como utilizador normal. Cria um com `docker exec beszel /beszel superuser upsert <email> <password> --dir /beszel_data` , em `systemId`, usa o **ID** do sistema (vê-o no URL do sistema no Beszel) e põe `version: 2`: o Beszel recente usa o login de superuser do PocketBase 0.23+.

## Seerr (já configurado)

O assistente inicial foi feito por API, com a conta de administrador do Jellyfin:

1. `POST /api/v1/auth/jellyfin` com o utilizador do Jellyfin, `hostname: jellyfin`, `port: 8096` e `serverType: 2`.
2. `POST /api/v1/settings/jellyfin/library/sync` e depois ativar **Filmes** e **Séries** (`PUT /settings/jellyfin/library/<id>` com `{"enabled":true}`).
3. Sonarr (`sonarr:8989`, `/data/media/tv`) e Radarr (`radarr:7878`, `/data/media/movies`), ambos com o perfil **HD-1080p** e marcados como servidor por defeito.
4. `POST /api/v1/settings/initialize`. Idioma `pt` e região `PT` para o "Descobrir".

Entra em `http://10.10.20.120:5055` com a conta do Jellyfin. Outras pessoas com conta no Jellyfin podem entrar também. Em *Users → Import Jellyfin Users* dás-lhes permissão para pedir.

Fluxo completo: pedes um filme no Seerr → o Radarr procura-o nos indexadores do Prowlarr → o qBittorrent descarrega para `/data/torrents/movies` → o Radarr cria um *hardlink* em `/data/media/movies` → o Jellyfin mostra-o → o Bazarr junta as legendas.

> Falta só adicionares **indexadores no Prowlarr**: sem eles, os pedidos ficam à espera.

## Aspeto da homepage

- **Separadores:** *Início* (IA, Media, Sistema), *Downloads* (arr, qBittorrent, Tdarr) e *Extras* (IA extra, Casa, Ferramentas). Definidos com `tab:` em `layout` no `settings.yaml`, com um ícone `mdi-*` por grupo.
- **Cabeçalho** (`widgets.yaml`): CPU, RAM, disco do sistema e do pool `/data` (montado só de leitura na homepage), temperatura e uptime; hora, data, tempo em Braga (Open-Meteo, sem chave) e pesquisa pelo SearXNG. A *quicklaunch* (começa a escrever em qualquer sítio da página) também procura serviços e, se não encontrar, pesquisa no SearXNG.
- **Estilo** (`custom.css`): cores sólidas e neutras, cartões com borda fina, uma só cor de destaque e separadores sublinhados. Sem gradientes, sombras nem desfoque. As cores estão em variáveis no topo do ficheiro (`--bg`, `--card`, `--accent`...). Para voltar ao estilo original, esvazia o `custom.css`.

## Aceder do telemóvel Android (atalho com túnel)

O telemóvel, tal como o PC, não sabe chegar à rede `10.10.20.x`. Há duas soluções:

- **Rota estática no router** (`10.10.20.0/24` via `192.168.1.245`): resolve para todos os aparelhos da casa e dispensa túneis.
- **Atalho com túnel SSH no Termux**, igual ao do PC:

1. Instala o **Termux** e o **Termux:Widget** a partir do **F-Droid** (as versões da Play Store estão desatualizadas). Opcionalmente instala também o **Termux:API**, que mostra os avisos.
2. No Termux, corre `curl -fsSL https://raw.githubusercontent.com/DvdDuarte/homelab-ia-local/main/ferramentas/android/setup.sh | bash`. Atualiza o Termux, instala o `openssh`, copia os dois atalhos para `~/.shortcuts`, gera a chave `~/.ssh/homelab_android` e mostra a chave pública.
3. Junta a chave pública ao `/root/.ssh/authorized_keys` do host Proxmox, **limitada aos túneis**, para que essa chave não abra uma shell nem chegue a outros destinos:
   ```
   restrict,port-forwarding,command="/usr/sbin/nologin",permitopen="10.10.20.120:3000",permitopen="10.10.20.120:8099",... ssh-ed25519 AAAA... android
   ```
   Põe um `permitopen` para cada serviço do atalho.
4. No ecrã inicial: toque longo → *Widgets* → **Termux:Widget** → escolhe **Homelab**.

Ao tocar em **Homelab**, abre os túneis e a página `http://localhost:8099/links`, com todos os serviços em `localhost:<porta>`. **Homelab-fechar** fecha os túneis. Só funciona no Wi-Fi de casa: fora de casa precisas de uma VPN (Tailscale ou WireGuard) até ao servidor.
