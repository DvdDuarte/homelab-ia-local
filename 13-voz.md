---
title: 13. Voz
nav_order: 14
---

# 13. Voz: ler em voz alta e transcrever

Os dois correm no **CPU** do contentor `media`, por isso funcionam com qualquer VM ligada (ou nenhuma) e não gastam VRAM.

| Serviço | Endereço | Faz |
|---------|----------|-----|
| **Kokoro** | `http://10.10.20.120:8880` | Texto → voz |
| **Whisper** (speaches) | `http://10.10.20.120:8087` | Voz → texto |

Ambos falam a API da OpenAI (`/v1/audio/speech` e `/v1/audio/transcriptions`), por isso o Open WebUI e o AnythingLLM usam-nos diretamente.

## 13.1 Kokoro (texto para voz)

O [Kokoro-FastAPI](https://github.com/remsky/Kokoro-FastAPI) é um modelo de voz pequeno (82M) com 72 vozes. Em português: `pf_dora` (feminina), `pm_alex` e `pm_santa` (masculinas), todas com sotaque brasileiro. Está em `/opt/stack/extras`.

**No Open WebUI** (já configurado em *Admin Panel → Settings → Audio*):

| Opção | Valor |
|-------|-------|
| Text-to-Speech Engine | OpenAI |
| API Base URL | `http://10.10.20.120:8880/v1` |
| API Key | qualquer texto |
| Model / Voice | `kokoro` / `pf_dora` |

Testar à mão:

```bash
curl -X POST http://10.10.20.120:8880/v1/audio/speech -H "Content-Type: application/json" \
  -d '{"model":"kokoro","voice":"pf_dora","input":"Olá, eu sou o teu servidor."}' -o ola.mp3
```

## 13.2 Whisper (voz para texto)

Imagem `ghcr.io/speaches-ai/speaches:latest-cpu` (faster-whisper), em `/opt/stack/apps`. O modelo descarrega-se uma vez e sai da RAM 5 minutos depois do último uso (`WHISPER__TTL=300`).

```bash
curl -X POST http://10.10.20.120:8087/v1/models/Systran/faster-whisper-small     # descarregar (uma vez)
curl http://10.10.20.120:8087/v1/audio/transcriptions \
  -F file=@reuniao.mp3 -F model=Systran/faster-whisper-small -F language=pt
```

Testado com um áudio do Kokoro: transcreveu a frase sem erros. Para mais qualidade em português usa `Systran/faster-whisper-medium` (mais lento em CPU).

Para ditar no Open WebUI: *Admin Panel → Settings → Audio → Speech-to-Text*, engine OpenAI, URL `http://10.10.20.120:8087/v1`, modelo `Systran/faster-whisper-small`.
