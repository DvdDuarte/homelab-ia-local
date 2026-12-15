---
title: 11. LLM (Qwen4)
nav_order: 12
---

# 11. LLM local: VM 101 com o Qwen4

| | |
|---|---|
| VM | 101 `llm-coder`, `10.10.20.102`, 4 cores, 20 GB de RAM, disco de 120 GB |
| Motor | **llama.cpp** (`llama-server`), API compatível com a OpenAI em `:8080/v1` |
| Modelo | **Qwen4-35B-A3B Heretic** (sem censura), nome curto `qwen4` |
| Interface | **Open WebUI** em `:3000` ([capítulo 12](12-chat-pesquisa.html)) |
| Velocidade | ~10 *tokens*/s, contexto de 32 mil *tokens* |

Antes de usar: `gpu-switch llm` ([capítulo 7](07-gpu.html)) e espera 2 a 3 minutos pelo modelo.

## 11.1 Porquê este modelo

| Ficheiro ([synthetic0x/Qwen4-35B-A3B-Heretic-GGUF](https://huggingface.co/synthetic0x/Qwen4-35B-A3B-Heretic-GGUF)) | Tamanho |
|----------|---------|
| `Qwen4-35B-A3B-Heretic-SMX3_XL.gguf` | 28,8 GB |
| `Qwen4-35B-A3B-Heretic-V2-DenseOnly.gguf` (LoRA V2) | 1,3 MB |
| `mmproj-Qwen4-35B-A3B-Heretic-BF16.gguf` (visão: ler imagens) | 0,8 GB |

- O **Qwen4-35B-A3B** (dezembro de 2026, Apache 2.0) é um **MoE**: tem 35 B de parâmetros, mas só ~3 B trabalham em cada *token*. As camadas comuns ficam na GPU e os *experts* na RAM, e mesmo assim corre a uma velocidade útil num i5 de 4 cores.
- **Heretic** remove a "direção de recusa" do modelo estragando-o o mínimo possível. A **LoRA V2** elimina as recusas que sobravam no modo de raciocínio e noutras línguas.
- **SMX3_XL** é uma quantização mista feita para "pouca VRAM + RAM". O Q4_K_M (33,5 GB) não cabe.
- Alternativas: o oficial `unsloth/Qwen4-35B-A3B-GGUF` (com censura) ou `SC117/Qwen4-35B-A3B-abliterated-UD-GGUF`.

## 11.2 Criar a VM (no host)

Igual à do ComfyUI ([capítulo 8.1](08-imagens.html#81-criar-a-vm-no-host)), com estas diferenças:

```bash
ID=101
# qm create ... --name llm-coder --memory 20480 ...
qm resize $ID scsi0 120G
qm set $ID --ide2 local-lvm:cloudinit --ciuser sleiman --sshkeys /root/minha_chave.pub \
  --ipconfig0 ip=10.10.20.102/24,gw=10.10.20.100 --nameserver "1.1.1.1 9.9.9.9"
qm set $ID --hostpci0 0000:02:00,pcie=1
```

## 11.3 Driver NVIDIA e CUDA

```bash
sudo apt update
sudo apt install -y ubuntu-drivers-common qemu-guest-agent git cmake build-essential ccache aria2 libcurl4-openssl-dev
sudo ubuntu-drivers install --gpgpu nvidia:620-server-open
sudo apt install -y nvidia-utils-620-server cuda-toolkit-13
sudo reboot
nvidia-smi && /usr/local/cuda/bin/nvcc --version
```

> Se instalares o driver com a VM **sem** GPU, o `ubuntu-drivers install` não instala nada. Instala explicitamente `linux-modules-nvidia-620-server-open-generic nvidia-headless-no-dkms-620-server-open nvidia-utils-620-server` e reinicia.

## 11.4 Compilar o llama.cpp

```bash
git clone --depth 1 https://github.com/ggml-org/llama.cpp ~/llama.cpp
cd ~/llama.cpp
export PATH=/usr/local/cuda/bin:$PATH
# 86 = arquitetura Ampere (RTX 30xx): compila só para esta placa
cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=86 -DCMAKE_BUILD_TYPE=Release
cmake --build build -j4 --target llama-server llama-cli llama-bench
```

Demora 20 a 30 min. Para atualizar: `git pull` e repetir o `cmake --build`.

## 11.5 Descarregar o modelo

```bash
mkdir -p ~/models && cd ~/models
B=https://huggingface.co/synthetic0x/Qwen4-35B-A3B-Heretic-GGUF/resolve/main
aria2c -x8 -s8 -o Qwen4-35B-A3B-Heretic-SMX3_XL.gguf      $B/Qwen4-35B-A3B-Heretic-SMX3_XL.gguf
aria2c       -o Qwen4-35B-A3B-Heretic-V2-DenseOnly.gguf   $B/Qwen4-35B-A3B-Heretic-V2-DenseOnly.gguf
aria2c       -o mmproj-Qwen4-35B-A3B-Heretic-BF16.gguf    $B/mmproj-Qwen4-35B-A3B-Heretic-BF16.gguf
```

## 11.6 Serviço `llama-server`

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
journalctl -u llama-server -f          # carregar 29 GB demora 1 a 3 min
curl -s localhost:8080/health          # {"status":"ok"}
nvidia-smi                             # ~11 GB de VRAM em uso
```

| Opção | Porquê |
|-------|--------|
| `--fit on` | O llama.cpp calcula quantas camadas e *experts* cabem nos 12 GB e manda o resto para a RAM |
| `-c 32768` + cache `q8_0` | 32 mil *tokens* de contexto gastando metade da VRAM |
| `--lora-scaled …:1.5` | A LoRA V2 do Heretic |
| `--mmproj` | Visão: podes colar imagens e screenshots no chat |
| `--alias qwen4` | Nome curto do modelo nos clientes |

Teste:

```bash
curl -s localhost:8080/v1/chat/completions -H "Content-Type: application/json" \
  -d '{"model":"qwen4","messages":[{"role":"user","content":"Escreve uma função Python que inverte uma string."}],"reasoning_effort":"low"}'
```

## 11.7 Quem usa este modelo

Qualquer programa que fale a API da OpenAI pode usar `http://10.10.20.102:8080/v1` com o modelo `qwen4` e uma chave qualquer:

| Programa | Capítulo |
|----------|----------|
| Open WebUI, Vane, AnythingLLM | [12](12-chat-pesquisa.html) |
| VS Code (Continue, Cline), Tabby, aider | [13](13-programacao.html) |

Todos precisam da VM ligada: com a GPU no ComfyUI, dão erro de ligação.
