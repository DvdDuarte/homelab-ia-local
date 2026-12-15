---
title: 18. InvenTree, finanças, PDF, RAG, Whisper e Fooocus
nav_order: 19
---

# 18. InvenTree, Ghostfolio, Monica, Stirling-PDF, AnythingLLM, Whisper e Fooocus

Todos (exceto o Fooocus) correm no CT 120. As credenciais criadas por mim estão no `credenciais-servicos.txt`.

| Serviço | Endereço | Para quê |
|---|---|---|
| InvenTree | `http://10.10.20.120:8010` | Inventário de peças, parafusos, eletrónica e consumíveis da impressora |
| Ghostfolio | `http://10.10.20.120:3333` | Carteira de investimentos e património |
| Monica | `http://10.10.20.120:8085` | Contactos, aniversários, notas sobre pessoas |
| Stirling-PDF | `http://10.10.20.120:8086` | Juntar, dividir, comprimir, OCR, assinar e converter PDFs |
| AnythingLLM | `http://10.10.20.120:3003` | Perguntas sobre os teus documentos, com o Qwen4 |
| Whisper (speaches) | `http://10.10.20.120:8087` | Transcrição de áudio e vídeo, API compatível com a OpenAI |
| Fooocus | `http://10.10.20.101:7865` | Gerar imagens sem montar fluxos (VM do ComfyUI) |

> O disco do CT 120 passou de 40 para 70 GB (`pct resize 120 rootfs +30G`): as imagens Docker já ocupavam 32 GB.

## 18.1 InvenTree

Instalado a partir dos ficheiros oficiais (`contrib/container` do repositório, ramo `stable`) em `/opt/stack/inventree`. Alterações ao `.env`: `INVENTREE_SITE_URL=http://10.10.20.120:8010`, password da base de dados aleatória e o utilizador `admin` criado no primeiro arranque (`INVENTREE_ADMIN_*`). No `docker-compose.yml` o Caddy expõe só `8010:8010`.

Para um maker: cria **categorias** (Filamento, Parafusos, Eletrónica, Peças impressas), **localizações** (caixas, gavetas) e usa a app Android *InvenTree* para ler os códigos de barras das etiquetas. O filamento em si continua no Spoolman (16.7); o InvenTree serve para o resto.

## 18.2 Ghostfolio, Monica e Stirling-PDF

Em `/opt/stack/apps` ([docker-compose.yml](ferramentas/apps/docker-compose.yml)); os segredos estão no `.env` ao lado (chmod 600).

- **Ghostfolio:** na primeira visita, *Get Started* cria um utilizador e mostra um **token de segurança**. É o teu login: guarda-o no `credenciais-servicos.txt`. O primeiro utilizador fica administrador. A ligação à base de dados usa `sslmode=disable` (o Postgres local não tem TLS).
- **Monica:** na primeira visita, *Register* cria a tua conta (a primeira conta registada; depois desliga os registos em *Settings*).
- **Stirling-PDF:** sem login, interface em português. Tudo é processado no servidor.

## 18.3 AnythingLLM

Já vem configurado por variáveis de ambiente: LLM `generic-openai` → `http://10.10.20.102:8080/v1` (modelo `qwen4`), embeddings nativos, base vetorial LanceDB, voz pelo Kokoro (`pf_dora`) e telemetria desligada. Precisa da **VM do LLM ligada** para responder.

Uso: cria um *Workspace*, arrasta PDFs, Word ou páginas web e faz perguntas. As respostas citam os excertos de onde vieram. Se quiseres palavra-passe, ativa-a em *Settings → Security*.

## 18.4 Whisper (speaches)

Imagem `ghcr.io/speaches-ai/speaches:latest-cpu`, faster-whisper em CPU. O modelo descarrega-se uma vez e sai da RAM 5 minutos depois do último uso (`WHISPER__TTL=300`).

```bash
curl -X POST http://10.10.20.120:8087/v1/models/Systran/faster-whisper-small     # descarregar (uma vez)
curl http://10.10.20.120:8087/v1/audio/transcriptions \
  -F file=@reuniao.mp3 -F model=Systran/faster-whisper-small -F language=pt
```

Para mais qualidade em português, `Systran/faster-whisper-medium` (mais lento em CPU). Como fala a API da OpenAI, o Open WebUI e o AnythingLLM podem usá-lo para ditado.

## 18.5 Fooocus

Instalado na **VM 100** (ComfyUI), porque precisa da GPU: `~/Fooocus`, Python 3.10 com `uv`, PyTorch 2.1 + CUDA 12.1. Serviço `fooocus.service` na porta **7865**. Usa as pastas `checkpoints` e `loras` do ComfyUI (`config.txt`), por isso os modelos não ficam em duplicado. No primeiro arranque descarrega o modelo SDXL por omissão (~7 GB).

Não arranca sozinho com a VM (`systemctl start fooocus`), para não disputar a VRAM com o ComfyUI.

## 18.6 Em espera

- **Netbox** (~1,5 GB RAM) e **Tabby** (precisa da GPU, como o LLM): com a VM do LLM ligada sobram ~3 GB no host. Ficam para quando houver mais RAM.
- **LocalAI** e "Deep Research": já cobertos pelo llama-server + Kokoro + ComfyUI, e pelo modo *Quality* do Vane.
