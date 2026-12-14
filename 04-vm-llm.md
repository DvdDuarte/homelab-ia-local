---
title: 4. VM LLM de programação
nav_order: 5
---

# 4. VM 101: LLM local (programação e conversa sem censura)

Stack: **llama.cpp** (servidor compatível com a API da OpenAI) + **Qwen4-35B-A3B Heretic** + **Open WebUI** (interface tipo ChatGPT).

## 4.1 Criar a VM (no host)

Igual à VM do ComfyUI ([capítulo 3.1](03-vm-comfyui.md)), com estas diferenças:

```bash
ID=101
# ... qm create com --name llm-coder --memory 24576
qm resize $ID scsi0 120G
qm set $ID --ide2 local-lvm:cloudinit --ciuser sleiman --sshkeys /root/minha_chave.pub \
  --ipconfig0 ip=10.10.20.102/24,gw=10.10.20.100 --nameserver "1.1.1.1 9.9.9.9"
qm set $ID --hostpci0 0000:02:00,pcie=1
```

> **24 GB de RAM** porque os *experts* do MoE que não cabem na GPU ficam na RAM da VM. Com 20 GB, o modelo de 28,8 GB não cabe nos 12 GB de VRAM + RAM.

## 4.2 Driver NVIDIA + CUDA Toolkit

```bash
sudo apt update
sudo apt install -y ubuntu-drivers-common qemu-guest-agent git cmake build-essential ccache aria2 libcurl4-openssl-dev
sudo ubuntu-drivers install --gpgpu nvidia:620-server-open
sudo apt install -y nvidia-utils-620-server cuda-toolkit-13
sudo reboot
nvidia-smi && /usr/local/cuda/bin/nvcc --version
```

## 4.3 Compilar o llama.cpp com CUDA

```bash
git clone --depth 1 https://github.com/ggml-org/llama.cpp ~/llama.cpp
cd ~/llama.cpp
export PATH=/usr/local/cuda/bin:$PATH
# 86 = arquitetura Ampere (RTX 30xx): compila só para esta placa, muito mais rápido
cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=86 -DCMAKE_BUILD_TYPE=Release
cmake --build build -j4 --target llama-server llama-cli llama-bench
```

Num i5 de 4 cores demora ~20–30 min. Para atualizar mais tarde: `git pull` e repetir o `cmake --build`.

## 4.4 Descarregar o modelo

```bash
mkdir -p ~/models && cd ~/models
B=https://huggingface.co/synthetic0x/Qwen4-35B-A3B-Heretic-GGUF/resolve/main
aria2c -x8 -s8 -o Qwen4-35B-A3B-Heretic-SMX3_XL.gguf      $B/Qwen4-35B-A3B-Heretic-SMX3_XL.gguf
aria2c       -o Qwen4-35B-A3B-Heretic-V2-DenseOnly.gguf   $B/Qwen4-35B-A3B-Heretic-V2-DenseOnly.gguf
aria2c       -o mmproj-Qwen4-35B-A3B-Heretic-BF16.gguf    $B/mmproj-Qwen4-35B-A3B-Heretic-BF16.gguf
```

## 4.5 Serviço `llama-server`

`/etc/systemd/system/llama-server.service`:

```ini
[Unit]
Description=llama.cpp server - Qwen4-35B-A3B Heretic
After=network-online.target

[Service]
User=sleiman
WorkingDirectory=/home/sleiman/models
ExecStart=/home/sleiman/llama.cpp/build/bin/llama-server \
  -m /home/sleiman/models/Qwen4-35B-A3B-Heretic-SMX3_XL.gguf \
  --lora-scaled /home/sleiman/models/Qwen4-35B-A3B-Heretic-V2-DenseOnly.gguf:1.5 \
  --mmproj /home/sleiman/models/mmproj-Qwen4-35B-A3B-Heretic-BF16.gguf \
  --alias qwen4 --host 0.0.0.0 --port 8080 \
  --fit on --fit-ctx 32768 -c 32768 -fa on --cache-type-k q8_0 --cache-type-v q8_0 \
  --threads 4 --jinja \
  --temp 0.7 --top-p 0.85 --top-k 20 --min-p 0.05
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now llama-server
journalctl -u llama-server -f          # carregar 29 GB demora 1–3 min
curl -s localhost:8080/health          # {"status":"ok"}
nvidia-smi                             # ~10,9 GB de VRAM em uso
```

| Opção | Porquê |
|-------|--------|
| `--fit on` | O llama.cpp calcula sozinho quantas camadas e *experts* cabem nos 12 GB e manda o resto para a RAM |
| `-c 32768` + KV cache `q8_0` | 32 K tokens de contexto (ficheiros grandes de código) gastando metade da VRAM |
| `--lora-scaled …:1.5` | A LoRA V2 do Heretic, que remove as recusas que sobravam |
| `--mmproj` | Visão: podes colar screenshots e imagens no chat |
| `--alias qwen4` | Nome curto do modelo nos clientes |

Teste rápido:

```bash
curl -s localhost:8080/v1/chat/completions -H "Content-Type: application/json" \
  -d '{"model":"qwen4","messages":[{"role":"user","content":"Escreve uma função Python que inverte uma string."}],"reasoning_effort":"low"}'
```

> **Armadilha:** se instalares o driver NVIDIA com a VM *sem* GPU, o `ubuntu-drivers install` não instala nada. Instala explicitamente `linux-modules-nvidia-620-server-open-generic nvidia-headless-no-dkms-620-server-open nvidia-utils-620-server` e reinicia (os módulos vêm para o kernel mais recente).

## 4.6 Open WebUI (interface web)

O Open WebUI corre em Docker na mesma VM e fala com o `llama-server` por `127.0.0.1:8080`:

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

Abre `http://10.10.20.102:3000` (ou `http://localhost:3000` com o túnel). **A primeira conta que criares fica como administrador.** O modelo aparece como `qwen4`.

Dicas:
- Em **Settings → General → System Prompt** podes definir a personalidade/regras do assistente.
- Para conversas longas de código, deixa o *reasoning effort* em `low` ou `medium`: em `high` ele pensa muito antes de responder.
- Backup das conversas: `sudo docker run --rm -v open-webui:/d -v $PWD:/b alpine tar czf /b/openwebui.tgz -C /d .`
- Atualizar: `sudo docker pull ghcr.io/open-webui/open-webui:main && sudo docker rm -f open-webui` e voltar a correr o `docker run`.

## 4.7 Usar como assistente de programação

Guia completo com o Continue e o Cline no [capítulo 10](10-vscode.html); conversar com os teus documentos (RAG) no [capítulo 9](09-rag.html).

O `llama-server` fala a API da OpenAI em `http://10.10.20.102:8080/v1`, por isso funciona com qualquer cliente:

| Ferramenta | Configuração |
|------------|--------------|
| **VS Code + Continue** | Provider `openai`, `apiBase: http://10.10.20.102:8080/v1`, model `qwen4`, apiKey qualquer |
| **VS Code + Cline / Roo Code** | "OpenAI Compatible", Base URL `http://10.10.20.102:8080/v1` |
| **aider** | `aider --openai-api-base http://10.10.20.102:8080/v1 --model openai/qwen4` |
| **opencode** | provider `openai-compatible` com o mesmo URL |

Sem acesso direto à rede 10.10.20.x, abre um túnel e usa `http://localhost:8080/v1`:

```powershell
ssh -N -L 8080:10.10.20.102:8080 -L 3000:10.10.20.102:3000 root@<IP-do-host>
```

## 4.8 Acesso às VMs

As VMs são criadas pelo cloud-init **sem password**: só entram com a chave SSH indicada em `--sshkeys`. Para teres também login na consola do Proxmox, define tu a password:

```powershell
ssh -t <utilizador>@<ip-da-vm> sudo passwd <utilizador>
```
