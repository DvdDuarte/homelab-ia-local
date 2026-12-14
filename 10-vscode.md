---
title: 10. LLM no VS Code
nav_order: 11
---

# 10. Usar o LLM no VS Code

O `llama-server` da VM 101 fala a mesma API que a OpenAI (`/v1/chat/completions`). Qualquer extensão que aceite um "OpenAI compatible endpoint" funciona com ele, sem conta nem internet.

## 10.1 Chegar ao servidor a partir do PC

O VS Code precisa de um URL para a API:

| Onde estás | URL da API |
|------------|-----------|
| Na VPN (WireGuard) ou na rede 10.10.20.x | `http://10.10.20.102:8080/v1` |
| Em casa, sem VPN | Túnel SSH (abaixo) e `http://localhost:8080/v1` |

Túnel (deixa a janela aberta enquanto programas):

```powershell
ssh -N -L 8080:10.10.20.102:8080 root@<IP-do-host>
```

Confirma que responde:

```powershell
curl.exe http://localhost:8080/v1/models
```

Tem de aparecer `qwen4`. Se não aparecer, a GPU deve estar na VM do ComfyUI: corre `gpu-switch llm` no host (ou usa o botão na homepage) e espera 2 a 3 minutos que o modelo carregue.

## 10.2 Continue (chat, editar código, autocompletar)

O [Continue](https://marketplace.visualstudio.com/items?itemName=Continue.continue) é a extensão mais completa para modelos locais.

1. Instala **Continue** no VS Code.
2. Abre o painel do Continue → engrenagem → **Open config** (abre `~/.continue/config.yaml`).
3. Substitui o conteúdo por:

```yaml
name: Homelab
version: 1.0.0
schema: v1
models:
  - name: Qwen4 (homelab)
    provider: openai
    model: qwen4
    apiBase: http://localhost:8080/v1
    apiKey: local
    roles: [chat, edit, apply]
    defaultCompletionOptions:
      contextLength: 32768
      maxTokens: 4096
      temperature: 0.6
  - name: Qwen4 autocomplete
    provider: openai
    model: qwen4
    apiBase: http://localhost:8080/v1
    apiKey: local
    roles: [autocomplete]
    autocompleteOptions:
      debounceDelay: 400
      maxPromptTokens: 2048
```

(Na VPN troca `localhost` por `10.10.20.102`.)

Como usar:

| Atalho | O que faz |
|--------|-----------|
| `Ctrl+L` | Abre o chat com o código selecionado como contexto |
| `Ctrl+I` | Edita o código selecionado a partir de uma instrução ("adiciona tratamento de erros") |
| `@ficheiro`, `@codebase` | Junta ficheiros ou o projeto ao contexto |
| `Tab` | Aceita a sugestão de autocompletar |

> O autocompletar com um modelo de 35B é mais lento (1 a 2 s) do que o do Copilot. Se te incomodar, desliga-o e usa só o chat e o `Ctrl+I`.

## 10.3 Cline ou Roo Code (modo agente)

O [Cline](https://marketplace.visualstudio.com/items?itemName=saoudrizwan.claude-dev) e o Roo Code são "agentes": leem o projeto, criam e alteram ficheiros e correm comandos, pedindo-te autorização a cada passo.

1. Instala **Cline**.
2. Em *API Provider* escolhe **OpenAI Compatible**.
3. Base URL `http://localhost:8080/v1`, API key `local`, Model ID `qwen4`.
4. Em *Model configuration* põe **Context window** `32768`.

Os agentes enviam prompts muito grandes. Com 32 K de contexto funcionam bem em projetos pequenos e médios. Em projetos grandes, aponta-os para uma pasta concreta.

## 10.4 Outras ferramentas

| Ferramenta | Configuração |
|------------|--------------|
| **aider** (terminal) | `aider --openai-api-base http://localhost:8080/v1 --openai-api-key local --model openai/qwen4` |
| **opencode** | provider `openai-compatible`, `baseURL: http://localhost:8080/v1`, modelo `qwen4` |
| **Open WebUI** | Para perguntas soltas ou com documentos (capítulo 9) |

## 10.5 Problemas

| Sintoma | Causa e solução |
|---------|-----------------|
| `ECONNREFUSED` / timeout | O túnel não está aberto, ou a GPU está no ComfyUI (`gpu-switch llm`) |
| Respostas muito lentas a começar | O modelo está a "pensar". Usa prompts curtos ou pede respostas diretas no *system prompt* |
| `context length exceeded` | Junta menos ficheiros ao contexto ou baixa `maxPromptTokens` |
| Respostas cortadas | Sobe `maxTokens` |
