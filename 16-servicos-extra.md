---
title: 16. Vane, SillyTavern, voz, HomeBox, LubeLogger, Tdarr
nav_order: 17
---

# 16. Serviços extra

Todos correm no contentor `media` (10.10.20.120), num único compose em `/opt/stack/extras` ([ficheiro completo](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/extras/docker-compose.yml)). Para caberem, a RAM do contentor subiu para **6 GB** (`pct set 120 --memory 6144`).

| Serviço | Porta | Para quê | Precisa da VM do LLM? |
|---------|-------|----------|:--:|
| **Vane** (ex-Perplexica) | 3001 | Perguntas respondidas com pesquisa na web e fontes | Sim |
| **SillyTavern** | 8000 | Personagens, roleplay e histórias com o Qwen4 | Sim |
| **Kokoro TTS** | 8880 | Voz realista (inclui português) para o chat e o SillyTavern | Não |
| **HomeBox** | 7745 | Inventário da casa: onde está, garantias, n.º de série, faturas | Não |
| **LubeLogger** | 8084 | Manutenção, combustível e despesas do carro | Não |
| **Tdarr** | 8265 | Converter filmes e séries para HEVC com a GPU Intel e poupar espaço | Não |

```bash
cd /opt/stack/extras && docker-compose up -d
```

## 16.1 Vane: um "Perplexity" local

O Vane (antes chamado **Perplexica**) faz a pergunta ao SearXNG (capítulo 14), lê os resultados e o Qwen4 escreve a resposta com as fontes numeradas. É o mesmo que o Web Search do Open WebUI, mas com uma interface feita para pesquisa: modos *Speed*, *Balanced* e *Quality*, e focos (web, académico, YouTube, Reddit...).

Usa a imagem `slim`, que aproveita o SearXNG que já existe (`SEARXNG_API_URL=http://10.10.20.120:8888`).

Configuração (já feita): **Settings → Model providers → Add → OpenAI**
- Base URL: `http://10.10.20.102:8080/v1`
- API key: qualquer texto (o llama-server não pede)
- Modelo de chat: `qwen4`
- Embeddings: os locais (*Transformers*, `all-MiniLM-L6-v2`)

> Só responde com a **VM do LLM ligada** (botão "LLM" na homepage). Com o ComfyUI ligado dá erro de ligação.

## 16.2 SillyTavern

Interface para conversar com **personagens** (cartões com personalidade, cenário e exemplos de diálogo), com memória longa, *lorebooks* e conversas de grupo. Com o Qwen4 Heretic não há recusas.

Já está ligado: **API → Chat Completion → Custom (OpenAI-compatible)**, URL `http://10.10.20.102:8080/v1`, modelo `qwen4`, contexto 32k.

- **Personagens:** importa cartões `.png` (por exemplo de chub.ai) no ícone de cartão → *Import*.
- **Acesso:** só aceita ligações da rede de casa (`192.168.1.0/24`) e da rede interna, via `SILLYTAVERN_WHITELIST`. Não tem password: se um dia o expuseres fora de casa, ativa contas em `config/config.yaml` (`basicAuthMode: true`).
- **Voz:** *Extensions → TTS* → já está escolhido o *OpenAI Compatible* a apontar para o Kokoro. Liga **Enabled** e atribui uma voz a cada personagem.

## 16.3 Kokoro: vozes

O [Kokoro-FastAPI](https://github.com/remsky/Kokoro-FastAPI) é um modelo de voz pequeno (82M) que corre bem em **CPU**, para não roubar VRAM ao LLM. Fala a mesma API da OpenAI (`/v1/audio/speech`). Tem 72 vozes, incluindo português: `pf_dora` (feminina) e `pm_alex` e `pm_santa` (masculinas). São vozes com sotaque brasileiro.

**Open WebUI** (já configurado, em *Admin Panel → Settings → Audio*):

| Opção | Valor |
|-------|-------|
| Text-to-Speech Engine | OpenAI |
| API Base URL | `http://10.10.20.120:8880/v1` |
| API Key | qualquer texto |
| Model | `kokoro` |
| Voice | `pf_dora` |

No chat, carrega no ícone do altifalante por baixo de uma resposta para a ouvir, ou ativa *Settings → Audio → Auto-playback*.

Testar à mão:

```bash
curl -X POST http://10.10.20.120:8880/v1/audio/speech -H "Content-Type: application/json" \
  -d '{"model":"kokoro","voice":"pf_dora","input":"Olá, eu sou o teu servidor."}' -o ola.mp3
```

## 16.4 HomeBox

Inventário de tudo o que tens em casa: localização (sala → estante → caixa 3), quantidade, preço, data de compra, **garantia** (com aviso de fim de garantia), n.º de série, fotos e faturas em anexo. Cada item ou caixa pode ter uma **etiqueta QR** imprimível.

- Primeira visita: **Register** para criar a conta. Depois, se quiseres fechar novos registos, muda `HBOX_OPTIONS_ALLOW_REGISTRATION=false` e corre `docker-compose up -d homebox`.
- As versões recentes exigem `HBOX_AUTH_API_KEY_PEPPER` (32+ bytes). Está no `.env` ao lado do compose (`openssl rand -base64 48`). **Não o mudes:** invalida as chaves de API.

## 16.5 LubeLogger

Registo do carro (ou carros): manutenções, abastecimentos e consumo médio, impostos e seguros, e **lembretes** por data ou quilómetros ("mudar óleo aos 150 000 km"). Exporta para CSV.

Primeira visita: entra sem login e cria o veículo. Para pedir password: *Settings → Enable Authentication*.

## 16.6 Tdarr: poupar espaço com HEVC

O Tdarr percorre a biblioteca e reconverte cada ficheiro segundo regras (*flows*). Converter H.264 para **HEVC** costuma poupar **40–50 %** sem perda visível. Com a **GPU Intel (Quick Sync)** do servidor faz isto sem carregar o CPU.

O contentor já tem `/dev/dri` e o `ffmpeg` vê o `hevc_qsv`. Falta escolheres o que converter:

1. Abre `http://10.10.20.120:8265` → **Libraries → Library +**.
2. **Source:** `/media/movies` (e outra biblioteca para `/media/tv`). **Transcode cache:** `/temp`.
3. **Transcode options → Flows:** escolhe um dos flows de exemplo de HEVC e muda o encoder para `hevc_qsv`, ou usa nos Classic Plugins o *Boosh-Transcode Using QSV GPU & FFMPEG*.
4. **Nodes** (barra lateral): no nó `media-qsv` põe **1 worker de GPU** e 0 de CPU.
5. Faz primeiro um teste com uma pasta pequena e confirma no Jellyfin que o ficheiro abre bem.

> O Tdarr **substitui** o ficheiro original pelo convertido. Começa com uma biblioteca de teste e só depois aponta para a biblioteca toda.
> O Sonarr e o Radarr veem o ficheiro novo na análise seguinte (podes forçar com *Refresh & Scan*).

## 16.7 Spoolman: filamento da Bambu P2S

O [Spoolman](https://github.com/Donkie/Spoolman) (porta **7912**) é o inventário das bobines: fabricante, material, cor, preço, peso inicial e peso restante. Com isso calcula o **custo de cada impressão** e avisa quando uma bobine está a acabar.

```yaml
  spoolman:
    image: ghcr.io/donkie/spoolman:latest
    container_name: spoolman
    restart: unless-stopped
    ports: ["7912:8000"]
    environment: [TZ=Europe/Lisbon, PUID=1000, PGID=1000]
    volumes:
      - ./spoolman:/home/app/.local/share/spoolman
```

Como usar:
1. **Filaments:** cria os tipos (por exemplo *Bambu PLA Basic, preto, 1,24 g/cm³, 1 kg, 20 €*). Também os podes importar da base de dados externa (*SpoolmanDB*), com centenas de filamentos já preenchidos.
2. **Spools:** uma entrada por bobine física. Imprime a **etiqueta QR** (*Print labels*) e cola-a na bobine.
3. **Descontar o que gastas:** depois de cada impressão, desconta os gramas que o Bambu Studio ou o OrcaSlicer indicam. No telemóvel, lê o QR da bobine e escreve o peso.
4. **Automático:** a P2S não fala com o Spoolman diretamente. Para descontar sozinho, liga-o ao teu Home Assistant (integração *Spoolman* + *Bambu Lab*), que lê o consumo da impressora pela LAN.

Está na homepage, no separador *Extras*, com um widget que mostra o peso restante das bobines, e no Uptime Kuma.
