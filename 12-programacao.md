---
title: 12. Programar com o LLM
nav_order: 13
---

# 12. Programar com o LLM local

O `llama-server` fala a mesma API que a OpenAI, por isso qualquer extensão que aceite um "OpenAI compatible endpoint" funciona com ele, sem conta nem internet.

| Ferramenta | Faz | Onde |
|------------|-----|------|
| **Continue** | Chat, editar código selecionado, autocompletar | Extensão do VS Code |
| **Cline** / Roo Code | Agente: lê o projeto, cria e altera ficheiros, corre comandos | Extensão do VS Code |
| **Tabby** | Autocompletar e chat, com servidor próprio | VM 101, `:8070` + extensão |
| aider, opencode | Agentes no terminal | PC |

Todas precisam da VM do LLM ligada (`gpu-switch llm`).

## 12.1 Chegar ao servidor

| Onde estás | URL da API |
|------------|-----------|
| Com rota para `10.10.20.x` ([capítulo 4](04-acesso.html)) | `http://10.10.20.102:8080/v1` |
| Sem rota | Túnel `ssh -N -L 8080:10.10.20.102:8080 pvew` e `http://localhost:8080/v1` |

Confirma que responde (tem de aparecer `qwen4`):

```powershell
curl.exe http://10.10.20.102:8080/v1/models
```

## 12.2 Continue

1. Instala **Continue** no VS Code.
2. Painel do Continue → engrenagem → **Open config** (`~/.continue/config.yaml`):

```yaml
name: Homelab
version: 1.0.0
schema: v1
models:
  - name: Qwen4 (homelab)
    provider: openai
    model: qwen4
    apiBase: http://10.10.20.102:8080/v1
    apiKey: local
    roles: [chat, edit, apply]
    defaultCompletionOptions:
      contextLength: 32768
      maxTokens: 4096
      temperature: 0.6
  - name: Qwen4 autocomplete
    provider: openai
    model: qwen4
    apiBase: http://10.10.20.102:8080/v1
    apiKey: local
    roles: [autocomplete]
    autocompleteOptions:
      debounceDelay: 400
      maxPromptTokens: 2048
```

| Atalho | O que faz |
|--------|-----------|
| `Ctrl+L` | Chat com o código selecionado como contexto |
| `Ctrl+I` | Edita o código selecionado a partir de uma instrução |
| `@ficheiro`, `@codebase` | Junta ficheiros ou o projeto ao contexto |
| `Tab` | Aceita a sugestão de autocompletar |

> O autocompletar com um modelo de 35B demora 1 a 2 s. Se incomodar, usa o do Tabby (12.4) ou só o chat e o `Ctrl+I`.

## 12.3 Cline (modo agente)

1. Instala **Cline**.
2. *API Provider*: **OpenAI Compatible**; Base URL `http://10.10.20.102:8080/v1`, API key `local`, Model ID `qwen4`.
3. *Model configuration* → **Context window** `32768`.

Os agentes enviam prompts muito grandes. Com 32 mil *tokens* de contexto funcionam bem em projetos pequenos e médios; nos grandes, aponta-os para uma pasta concreta.

No terminal: `aider --openai-api-base http://10.10.20.102:8080/v1 --openai-api-key local --model openai/qwen4`.

## 12.4 Tabby

Servidor de autocompletar e chat, que corre na VM do LLM (`http://10.10.20.102:8070`) e usa o Qwen4 que já lá está. O Qwen4 suporta *fill-in-the-middle* (completar código a meio de um ficheiro).

`~/tabby/config.toml`:

```toml
[model.completion.http]
kind = "llama.cpp/completion"
api_endpoint = "http://10.10.20.102:8080"
prompt_template = "<|fim_prefix|>{prefix}<|fim_suffix|>{suffix}<|fim_middle|>"

[model.chat.http]
kind = "openai/chat"
model_name = "qwen4"
api_endpoint = "http://10.10.20.102:8080/v1"
api_key = "local"
```

O Tabby corre na GPU um modelo de *embeddings* pequeno (~300 MB de VRAM), por isso o Docker da VM precisa do `nvidia-container-toolkit` (`sudo nvidia-ctk runtime configure --runtime=docker && sudo systemctl restart docker`). Arranque com `~/tabby/iniciar.sh`:

```bash
docker run -d --name tabby --gpus all --restart unless-stopped -p 8070:8080 \
  -v ~/tabby/data:/data -v ~/tabby/config.toml:/data/config.toml:ro \
  tabbyml/tabby:latest serve --device cuda --parallelism 1
```

Primeiro uso: abre `http://10.10.20.102:8070`, cria a conta de administrador, copia o *token* e põe-no na extensão **Tabby** do VS Code (endpoint `http://10.10.20.102:8070`).

## 12.5 Problemas

| Sintoma | Causa e solução |
|---------|-----------------|
| `ECONNREFUSED` / timeout | Sem rota ou túnel, ou a GPU está no ComfyUI (`gpu-switch llm`) |
| Demora muito a começar a responder | O modelo está a "pensar": pede respostas diretas no *system prompt* |
| `context length exceeded` | Junta menos ficheiros ou baixa `maxPromptTokens` |
| Respostas cortadas | Sobe `maxTokens` |
| Tabby reinicia sem parar (`libcuda.so.1`) | Falta o `nvidia-container-toolkit` ou o `--gpus all` |
