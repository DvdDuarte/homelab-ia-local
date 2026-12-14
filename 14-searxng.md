---
title: 14. SearXNG (pesquisa privada)
nav_order: 15
---

# 14. SearXNG: pesquisa na web privada, também para o LLM

O [SearXNG](https://docs.searxng.org) é um **metamotor de pesquisa**: envia a tua pesquisa a vários motores (Google, Bing, DuckDuckGo, Wikipedia, GitHub, StackOverflow...), junta os resultados e devolve-os sem anúncios. Os motores veem o pedido a sair do servidor, não do teu browser, sem *cookies* nem perfil teu.

Aqui tem dois usos:

1. **Pesquisa no dia a dia** em `http://10.10.20.120:8888` (podes pô-lo como motor por defeito no browser).
2. **Dar internet ao Qwen4:** o Open WebUI usa-o para pesquisar e meter os resultados no contexto antes de responder (é RAG com a web, capítulo 9).

## 14.1 Instalar (contentor `media`)

`/opt/stack/searxng/docker-compose.yml`:

```yaml
services:
  searxng:
    image: docker.io/searxng/searxng:latest
    container_name: searxng
    restart: unless-stopped
    ports: ["8888:8080"]
    environment:
      - SEARXNG_BASE_URL=http://10.10.20.120:8888/
    volumes:
      - ./config:/etc/searxng
    depends_on: [valkey]
  valkey:
    image: docker.io/valkey/valkey:8-alpine
    container_name: searxng-valkey
    restart: unless-stopped
    command: valkey-server --save "" --appendonly no
```

`/opt/stack/searxng/config/settings.yml` (o essencial):

```yaml
use_default_settings: true
general:
  instance_name: "Pesquisa Homelab"
search:
  safe_search: 0
  default_lang: "pt-PT"
  formats:
    - html
    - json        # obrigatório para o Open WebUI
server:
  secret_key: "<openssl rand -hex 32>"
  limiter: false  # só para uso em casa; ligar se o expuseres à internet
  image_proxy: true
valkey:
  url: valkey://searxng-valkey:6379/0
```

```bash
cd /opt/stack/searxng && docker-compose up -d
curl "http://localhost:8888/search?q=proxmox&format=json" | head -c 300
```

## 14.2 Ligar ao Open WebUI

Em **Admin Panel → Settings → Web Search**:

| Opção | Valor |
|-------|-------|
| Web Search | Ligado |
| Engine | `searxng` |
| Searxng Query URL | `http://10.10.20.120:8888/search?q=<query>&format=json` |
| Search Result Count | 5 |

> As definições do Open WebUI ficam guardadas na base de dados dele e sobrepõem-se às variáveis de ambiente (`ENABLE_WEB_SEARCH`, `SEARXNG_QUERY_URL`...). Se mudares uma variável e nada acontecer, muda-a no Admin Panel.

## 14.3 Usar no chat

- Carrega no **+** (ou no ícone do globo) por baixo da caixa de mensagem e ativa **Web Search** para essa conversa.
- O Open WebUI gera a pesquisa, vai buscar as páginas e o Qwen4 responde com **citações** clicáveis.
- Bom para: notícias, documentação recente, preços, "qual é a última versão de X". Para conhecimento geral não precisas: é mais rápido sem.

## 14.4 Usar no browser

Em Firefox, Chrome ou Edge, abre `http://10.10.20.120:8888`, depois vai às definições → *Motor de pesquisa* → adicionar (o SearXNG anuncia-se via OpenSearch). Em `!` tens atalhos: `!gh docker` pesquisa só no GitHub, `!w` na Wikipedia, `!yt` no YouTube.
