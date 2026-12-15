---
title: 11. Chat, documentos e pesquisa
nav_order: 12
---

# 11. Conversar com o LLM: chat, documentos e pesquisa na web

Três interfaces usam o Qwen4 ([capítulo 10](10-llm.html)), cada uma para um uso:

| Interface | Endereço | Melhor para |
|-----------|----------|-------------|
| **Open WebUI** | `http://10.10.20.102:3000` | Chat do dia a dia, tipo ChatGPT, com documentos, pesquisa e voz |
| **Vane** | `http://10.10.20.120:3001` | Perguntas respondidas com pesquisa na web e fontes, tipo Perplexity |
| **AnythingLLM** | `http://10.10.20.120:3003` | Espaços de trabalho com muitos documentos |

A pesquisa na web das três passa pelo **SearXNG** (11.4). Todas precisam da VM do LLM ligada.

## 11.1 Open WebUI

Corre em Docker na própria VM do LLM e fala com o `llama-server` por `127.0.0.1:8080`:

```bash
sudo apt install -y docker.io
sudo docker run -d --name open-webui --network host --restart unless-stopped \
  -v open-webui:/app/backend/data \
  -e PORT=3000 \
  -e OPENAI_API_BASE_URL=http://127.0.0.1:8080/v1 -e OPENAI_API_KEY=local \
  -e ENABLE_OLLAMA_API=false -e WEBUI_NAME="Homelab IA" \
  -e ANONYMIZED_TELEMETRY=false -e DO_NOT_TRACK=true \
  ghcr.io/open-webui/open-webui:main
```

**A primeira conta que criares fica como administrador.**

- **Settings → General → System Prompt:** personalidade e regras do assistente.
- **Reasoning effort** `low` ou `medium` para respostas rápidas; em `high` pensa muito antes de responder.
- **Voz:** carrega no altifalante por baixo de uma resposta, ou ativa *Settings → Audio → Auto-playback* ([capítulo 13](13-voz.html)).
- **Imagens:** arrasta uma imagem ou screenshot para o chat e pergunta sobre ela.
- **Backup das conversas:** `sudo docker run --rm -v open-webui:/d -v $PWD:/b alpine tar czf /b/openwebui.tgz -C /d .`
- **Atualizar:** `sudo docker pull ghcr.io/open-webui/open-webui:main && sudo docker rm -f open-webui` e repetir o `docker run`.

> As definições do Open WebUI ficam na base de dados dele e sobrepõem-se às variáveis de ambiente. Se mudares uma variável e nada acontecer, muda-a no *Admin Panel*.

## 11.2 Conversar com os teus documentos (RAG)

O Qwen4 só sabe o que aprendeu no treino e o que está na conversa, e o contexto (~50 páginas) não chega para uma pasta de PDFs. O **RAG** resolve isso em dois tempos:

1. **Indexar (uma vez):** cada documento é partido em pedaços de ~1000 caracteres, e cada pedaço recebe um vetor numérico que representa o significado (*embedding*).
2. **Perguntar:** a pergunta também vira vetor, os pedaços mais parecidos entram no prompt e o modelo responde a partir deles, citando a fonte.

```
documentos ──► pedaços ──► embeddings ──► base vetorial
pergunta ──► embedding ──► "os 5 pedaços mais parecidos" ──► Qwen4 ──► resposta com citações
```

Bom para documentação técnica, manuais, contratos e faturas ("quando acaba a garantia da máquina?"), apontamentos, ou este manual. Para resumir **um** documento inteiro, anexa-o diretamente ao chat: o RAG só vê os pedaços mais relevantes.

### Configurar (Admin Panel → Settings → Documents)

| Opção | Valor | Porquê |
|-------|-------|--------|
| Embedding Model | `intfloat/multilingual-e5-small` | O modelo por defeito só entende bem inglês; este entende português e é leve |
| Chunk Size / Overlap | 1000 / 100 | Bom equilíbrio para texto corrido |
| Top K | 5 | Quantos pedaços entram no prompt |
| Hybrid Search | Ligado | Junta pesquisa por palavras-chave: melhor para nomes, comandos e IPs |

> Se mudares o modelo de *embeddings* depois de já teres documentos, carrega em **Reindex**: vetores de modelos diferentes não são comparáveis.

### Usar

- **Ficheiro solto:** arrasta um PDF, `.docx`, `.md` ou código para o chat. Vale só para essa conversa.
- **Coleção permanente:** *Workspace → Knowledge → +*, arrasta os ficheiros e, num chat, escreve `#` e escolhe a coleção. As respostas mostram as **citações** por baixo.
- **Assistente com conhecimento fixo:** *Workspace → Models → +* junta o `qwen4`, um *system prompt* e uma coleção, por exemplo "Assistente do Homelab".

Dicas: pergunta com as palavras que estão nos documentos; coleções pequenas e temáticas funcionam melhor; PDFs digitalizados precisam de OCR (*Content Extraction Engine*, ou passa-os antes pelo Stirling-PDF, [capítulo 20](20-ferramentas.html)). Se a resposta falhar, abre as citações: se os excertos certos não aparecem, sobe o Top K; se aparecem e a resposta está errada, o problema é do modelo.

## 11.3 AnythingLLM

Alternativa ao RAG do Open WebUI, organizada por **Workspaces**: cria um, arrasta PDFs, Word ou páginas web, e pergunta. As respostas citam os excertos.

Corre no contentor `media` (`/opt/stack/apps`) e já vem configurado por variáveis de ambiente: LLM `generic-openai` → `http://10.10.20.102:8080/v1` (modelo `qwen4`), embeddings nativos, base vetorial LanceDB, voz pelo Kokoro e telemetria desligada. Para pedir password: *Settings → Security*.

## 11.4 SearXNG: pesquisa na web privada

O [SearXNG](https://docs.searxng.org) envia a pesquisa a vários motores (Google, Bing, DuckDuckGo, Wikipedia, GitHub…), junta os resultados e devolve-os sem anúncios nem rastreio. Os motores veem o pedido a sair do servidor, não do teu browser.

Dois usos: pesquisar no browser em `http://10.10.20.120:8888`, e dar internet ao Qwen4.

[`/opt/stack/searxng`](https://github.com/DvdDuarte/homelab-ia-local/tree/main/ferramentas/searxng): SearXNG + Valkey. O essencial do `settings.yml`:

```yaml
use_default_settings: true
search:
  default_lang: "pt-PT"
  formats: [html, json]     # o json é obrigatório para o Open WebUI e o Vane
server:
  secret_key: "<openssl rand -hex 32>"
  limiter: false            # só para uso em casa
valkey:
  url: valkey://searxng-valkey:6379/0
```

**No browser:** abre o SearXNG e adiciona-o como motor de pesquisa nas definições. Atalhos: `!gh docker` pesquisa só no GitHub, `!w` na Wikipedia, `!yt` no YouTube.

**No Open WebUI** (*Admin Panel → Settings → Web Search*): ligado, engine `searxng`, URL `http://10.10.20.120:8888/search?q=<query>&format=json`, 5 resultados. No chat, ativa **Web Search** no **+** por baixo da caixa de mensagem. Bom para notícias, documentação recente e preços; para conhecimento geral é mais rápido sem.

## 11.5 Vane: um "Perplexity" local

O Vane (antes **Perplexica**) faz a pergunta ao SearXNG, lê os resultados e o Qwen4 escreve a resposta com as fontes numeradas. Tem modos *Speed*, *Balanced* e *Quality* (este último faz várias pesquisas seguidas, tipo "Deep Research"), e focos: web, académico, YouTube, Reddit.

Corre no contentor `media` (`/opt/stack/extras`, imagem `slim`, `SEARXNG_API_URL=http://10.10.20.120:8888`). Já configurado em *Settings → Model providers → OpenAI*: Base URL `http://10.10.20.102:8080/v1`, chave qualquer, modelo `qwen4`, embeddings locais (`all-MiniLM-L6-v2`).
