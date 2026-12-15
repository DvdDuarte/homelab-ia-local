---
title: 14. Contentor dos serviços
nav_order: 15
---

# 14. O contentor dos serviços (CT 120 `media`)

Todos os serviços que não precisam da RTX 3060 correm em **Docker** num único contentor LXC, `media` (`10.10.20.120`). Um LXC partilha o kernel do host, por isso gasta muito menos RAM do que uma VM, e pode usar a **GPU Intel** (Quick Sync) para converter vídeo e para o reconhecimento de fotos.

| | |
|---|---|
| Sistema | Debian 13, sem privilégios, `nesting` e `keyctl` ligados |
| Recursos | 4 cores, **8 GB** de RAM + 2 GB de swap, disco de **70 GB** no SSD |
| Dados | `/data` = `/tank/data` (filmes, séries, downloads), `/data/photos` = `/tank/photos` |
| Configurações | `/opt/stack/<grupo>/`, uma pasta com um `docker-compose.yml` por grupo |

## 14.1 Criar o contentor

No host:

```bash
pct create 120 local:vztmpl/debian-13-standard_13.6-1_amd64.tar.zst \
  --hostname media --cores 4 --memory 8192 --swap 2048 --rootfs local-lvm:70 \
  --net0 name=eth0,bridge=vmbr0,ip=10.10.20.120/24,gw=10.10.20.100 \
  --nameserver "1.1.1.1 9.9.9.9" --unprivileged 1 --features nesting=1,keyctl=1 --onboot 1

# GPU Intel (Quick Sync). O gid tem de ser o do grupo render DENTRO do contentor (getent group render)
pct set 120 --dev0 /dev/dri/renderD128,gid=992 --dev1 /dev/dri/card0,gid=44

# Pool ZFS. uid 1000 no contentor = 101000 no host
pct set 120 --mp0 /tank/data,mp=/data,backup=0 --mp1 /tank/photos,mp=/data/photos,backup=0
pct start 120
```

Dentro do contentor:

```bash
apt install -y docker.io docker-compose vainfo
useradd -u 1000 -M -s /usr/sbin/nologin media
```

## 14.2 Organização

| Pasta em `/opt/stack` | Serviços | Capítulo |
|-----------------------|----------|----------|
| `media` | Jellyfin, qBittorrent, Prowlarr, FlareSolverr, Sonarr, Radarr, Bazarr, Seerr | [15](15-multimedia.html) |
| `immich` | Immich (servidor, ML, Postgres, Redis) | [16](16-fotos.html) |
| `homepage` | Homepage, painel da GPU, `jf-compat` | [17](17-homepage.html), [7](07-gpu.html) |
| `monitor` | Beszel, Scrutiny, Uptime Kuma | [18](18-monitorizacao.html) |
| `searxng` | SearXNG + Valkey | [11](11-chat-pesquisa.html) |
| `extras` | Vane, Kokoro, HomeBox, LubeLogger, Tdarr, Spoolman | 11, 13, 15, 19 |
| `apps` | Ghostfolio, Monica, Stirling-PDF, AnythingLLM, Whisper | 11, 13, 19, 20 |
| `inventree` | InvenTree | [19](19-casa.html) |
| `netbox` | NetBox | [20](20-ferramentas.html) |
| `tools` | IT-Tools, CyberChef | [20](20-ferramentas.html) |

Os `docker-compose.yml` estão em [`ferramentas/`](https://github.com/DvdDuarte/homelab-ia-local/tree/main/ferramentas). Os segredos (passwords de bases de dados, chaves de API) ficam num `.env` ao lado de cada compose, com `chmod 600`, e nunca vão para o git.

## 14.3 Portas

| Porta | Serviço | Porta | Serviço |
|-------|---------|-------|---------|
| 2283 | Immich | 8010 | InvenTree |
| 3000 | Homepage | 8080 | qBittorrent |
| 3001 | Vane | 8081 | Scrutiny |
| 3002 | Uptime Kuma | 8082 | IT-Tools |
| 3003 | AnythingLLM | 8083 | CyberChef |
| 3333 | Ghostfolio | 8084 | LubeLogger |
| 5055 | Seerr | 8085 | Monica |
| 6767 | Bazarr | 8086 | Stirling-PDF |
| 7745 | HomeBox | 8087 | Whisper |
| 7878 | Radarr | 8088 | NetBox |
| 7912 | Spoolman | 8090 | Beszel |
| 8096 | Jellyfin | 8098 / 8099 | Painel da GPU |
| 8191 | FlareSolverr | 8265 | Tdarr |
| 8880 | Kokoro | 8888 | SearXNG |
| 8989 | Sonarr | 9696 | Prowlarr |

## 14.4 Memória e disco

Os 8 GB chegam para tudo, com o Immich e o Tdarr como maiores consumidores. Os serviços mais pesados que entraram por último (InvenTree e NetBox, cada um com Postgres e Redis) obrigaram a subir de 6 para 8 GB.

As imagens Docker ocupam mais de 30 GB, por isso o disco passou de 40 para 70 GB:

```bash
pct resize 120 rootfs +30G      # no host
docker system df                # dentro do contentor: o que ocupa espaço
```

Antes de juntar mais serviços, vê a RAM do host (`free -h`) e do contentor (Beszel). Ver também o [capítulo 7.3](07-gpu.html).

## 14.5 Atualizar

Uma pasta de cada vez:

```bash
cd /opt/stack/media && docker-compose pull && docker-compose up -d
docker image prune -f
```

Lê antes as notas da versão do **Immich**, do **InvenTree** e do **NetBox**: às vezes pedem passos manuais (migrações de base de dados). O backup diário do contentor ([capítulo 6](06-backups.html)) permite voltar atrás se uma atualização correr mal.
