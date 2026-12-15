---
title: 17. Homepage
nav_order: 18
---

# 17. Homepage: a página inicial com tudo

A [Homepage](https://gethomepage.dev) (`http://10.10.20.120:3000`) junta todos os serviços numa página, com o estado de cada contentor e widgets: o que está a passar no Jellyfin, a fila do Sonarr e do Radarr, fotos no Immich, CPU e temperatura do servidor.

```
/opt/stack/homepage/
├── docker-compose.yml     # homepage + gpu-control + jf-compat
├── .env                   # chaves das APIs (nunca no git)
└── config/
    ├── services.yaml      # os cartões e links
    ├── settings.yaml      # tema, idioma, separadores
    ├── widgets.yaml       # cabeçalho: CPU, RAM, tempo, pesquisa
    ├── bookmarks.yaml     # links para o manual
    └── custom.css         # estilo
```

Todos os ficheiros estão em [`ferramentas/homepage`](https://github.com/DvdDuarte/homelab-ia-local/tree/main/ferramentas/homepage).

## 17.1 Organização

| Separador | Grupos |
|-----------|--------|
| **Início** | IA (botões da GPU, ComfyUI, chat, API do LLM, SearXNG), Media (Jellyfin, Immich, Seerr), Sistema (Beszel, Uptime Kuma, Scrutiny, PBS, Proxmox, Dispatch) |
| **Downloads** | Downloads (Sonarr, Radarr, Prowlarr, Bazarr, qBittorrent) e Conversão (Tdarr) |
| **Extras** | IA extra (Tabby, AnythingLLM, Whisper, Fooocus, Vane, Kokoro), Casa (InvenTree, Ghostfolio, Monica, HomeBox, Spoolman, LubeLogger), Ferramentas (NetBox, Stirling-PDF, IT-Tools, CyberChef) |

Os separadores definem-se com `tab:` em `layout` no `settings.yaml`, com um ícone `mdi-*` por grupo.

**Cabeçalho** (`widgets.yaml`): CPU, RAM, disco do sistema e do pool, temperatura, uptime, hora, tempo em Braga (Open-Meteo, sem chave) e pesquisa pelo SearXNG. Começa a escrever em qualquer sítio da página para procurar um serviço; se não houver, pesquisa no SearXNG.

**Estilo** (`custom.css`): cores sólidas e neutras, cartões com borda fina e uma só cor de destaque. As cores estão em variáveis no topo do ficheiro (`--bg`, `--card`, `--accent`…). Para voltar ao estilo original, esvazia o ficheiro.

## 17.2 Chaves das APIs

Vão para o `.env` como `HOMEPAGE_VAR_<NOME>` e usam-se no YAML como `{{HOMEPAGE_VAR_<NOME>}}`:

| Variável | Onde a tiras |
|----------|--------------|
| `HOMEPAGE_VAR_JELLYFIN_KEY` | Jellyfin → Painel → Chaves de API → + |
| `HOMEPAGE_VAR_IMMICH_KEY` | Immich → Conta → Chaves de API |
| `HOMEPAGE_VAR_SONARR_KEY`, `RADARR_KEY`… | Settings → General → API Key |
| `HOMEPAGE_VAR_BESZEL_PW` | Password do superuser do Beszel (17.3) |

```bash
cd /opt/stack/homepage && docker-compose up -d
```

## 17.3 Widgets que precisaram de correção

- **Jellyfin:** o widget da Homepage ainda chama `/emby/...`, que o Jellyfin 12 já não aceita (*Unexpected end of JSON input*). Um nginx minúsculo, `jf-compat`, traduz `/emby/x` para `/x`, e o widget aponta para `url: http://jf-compat` ([configuração](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/homepage/jf-compat/default.conf)). Quando a Homepage corrigir isto, volta a `url: http://10.10.20.120:8096` e apaga o `jf-compat`.
- **Beszel:** o widget entra como **superuser**, não como utilizador normal. Cria um com `docker exec beszel /beszel superuser upsert <email> <password> --dir /beszel_data`, usa em `systemId` o ID do sistema (está no URL do sistema no Beszel) e põe `version: 2`.
- **Uptime Kuma:** o widget lê a página de estado `homelab` (`slug: homelab`).

## 17.4 Painel da GPU

Os botões **LLM / ComfyUI / Desligar** do separador Início vêm do `gpu-control`, explicado no [capítulo 7](07-gpu.html).
