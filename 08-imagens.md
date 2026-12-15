---
title: 8. Imagens (ComfyUI e Fooocus)
nav_order: 9
---

# 8. Gerar imagens: VM 100 com ComfyUI e Fooocus

| | |
|---|---|
| VM | 100 `comfyui`, `10.10.20.101`, 4 cores, 20 GB de RAM, disco de 150 GB |
| Sistema | Ubuntu 26.04, driver NVIDIA 620, PyTorch (CUDA 13) |
| ComfyUI | `http://10.10.20.101:8188`: fluxos de nós, controlo total |
| Fooocus | `http://10.10.20.101:7865`: escreves o prompt e carregas em *Generate* |
| Modelo | **Z-Image Turbo**, normal e versão NSFW |

Antes de usar: `gpu-switch comfyui` ([capítulo 7](07-gpu.html)). Nenhum dos dois tem password: não os exponhas à internet.

## 8.1 Criar a VM (no host)

```bash
IMG=/var/lib/vz/template/cloud/ubuntu-26.04-cloudimg.img
ID=100
qm create $ID --name comfyui --machine q35 --bios ovmf --cpu host --cores 4 \
  --memory 20480 --balloon 0 --scsihw virtio-scsi-single \
  --net0 virtio,bridge=vmbr0 --ostype l26 --agent enabled=1 --serial0 socket --vga std
qm set $ID --efidisk0 local-lvm:1,efitype=4m,pre-enrolled-keys=0
qm importdisk $ID $IMG local-lvm
qm set $ID --scsi0 local-lvm:vm-$ID-disk-1,discard=on,ssd=1,iothread=1 --boot order=scsi0
qm resize $ID scsi0 150G
qm set $ID --ide2 local-lvm:cloudinit --ciuser sleiman --sshkeys /root/minha_chave.pub \
  --ipconfig0 ip=10.10.20.101/24,gw=10.10.20.100 --nameserver "1.1.1.1 9.9.9.9"
qm set $ID --hostpci0 0000:02:00,pcie=1
qm start $ID
```

O significado de cada opção está no [capítulo 2.4](02-proxmox.html#24-imagem-cloud-do-ubuntu-para-as-vms).

## 8.2 Driver NVIDIA (dentro da VM)

```bash
sudo apt update
sudo apt install -y ubuntu-drivers-common qemu-guest-agent git python3-venv python3-dev build-essential aria2
sudo ubuntu-drivers install --gpgpu nvidia:620-server-open
sudo apt install -y nvidia-utils-620-server
sudo reboot
nvidia-smi                                 # RTX 3060, 12288 MiB
```

## 8.3 ComfyUI

```bash
cd ~ && git clone https://github.com/comfyanonymous/ComfyUI.git && cd ComfyUI
python3 -m venv venv && . venv/bin/activate
pip install --upgrade pip
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu130
pip install -r requirements.txt
pip install -r manager_requirements.txt     # ComfyUI-Manager
python -c "import torch;print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"

# nó para modelos .gguf
cd custom_nodes && git clone https://github.com/city96/ComfyUI-GGUF
../venv/bin/pip install -r ComfyUI-GGUF/requirements.txt
```

`/etc/systemd/system/comfyui.service`:

```ini
[Unit]
Description=ComfyUI
After=network-online.target

[Service]
User=sleiman
WorkingDirectory=/home/sleiman/ComfyUI
ExecStart=/home/sleiman/ComfyUI/venv/bin/python main.py --listen 0.0.0.0 --port 8188 --enable-manager --preview-method auto
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now comfyui
journalctl -u comfyui -f
```

## 8.4 Modelos

| Ficheiro | Tamanho | Pasta (`~/ComfyUI/models/`) | Para quê |
|----------|---------|------------------------------|----------|
| `z_image_turbo_int8_convrot.safetensors` | 5,8 GB | `diffusion_models` | Modelo base, fotorrealista, 8 passos |
| `z_image_nsfw_v2-Q8_0.gguf` | 6,7 GB | `diffusion_models` | Versão **sem censura** (NSFW) |
| `qwen_3_4b_fp8_mixed.safetensors` | 5,2 GB | `text_encoders` | Codificador de texto oficial |
| `Qwen3-4b-Uncensored-Z-Image-Engineer-V4-Q8_0.gguf` | 4,0 GB | `text_encoders` | Codificador sem censura (segue melhor prompts explícitos) |
| `ae.safetensors` | 0,3 GB | `vae` | VAE |

```bash
M=~/ComfyUI/models
dl() { aria2c -x8 -s8 -d "$2" -o "$(basename "$1")" "$1"; }
dl https://huggingface.co/Comfy-Org/Z-Image-Turbo/resolve/main/split_files/diffusion_models/z_image_turbo_int8_convrot.safetensors $M/diffusion_models
dl https://huggingface.co/lesliemore/z-image-turbo-nsfw-v2-GGUF/resolve/main/z_image_nsfw_v2-Q8_0.gguf $M/diffusion_models
dl https://huggingface.co/Comfy-Org/Z-Image-Turbo/resolve/main/split_files/text_encoders/qwen_3_4b_fp8_mixed.safetensors $M/text_encoders
dl https://huggingface.co/wazimondo/Qwen3-Uncensored-TextEncoders-FLUX-Klein-Z-Image-Turbo-GGUF/resolve/main/Qwen3-4b-Uncensored-Z-Image-Engineer-V4-Q8_0.gguf $M/text_encoders
dl https://huggingface.co/Comfy-Org/Z-Image-Turbo/resolve/main/split_files/vae/ae.safetensors $M/vae
```

> Usa sempre `-o <nome>` no `aria2c`. O Hugging Face redireciona para uma CDN e, sem isso, o ficheiro fica com um hash no nome.

**Porquê o Z-Image Turbo:**

- É o modelo moderno com melhor relação qualidade/velocidade que cabe **inteiro** em 12 GB: 8 passos, pele e mãos muito realistas, e o que tem mais LoRAs e versões da comunidade.
- A versão **int8** usa os *tensor cores* INT8 da RTX 3060. As versões FP8/NVFP4 não têm aceleração nesta geração de placa.
- Ficaram de fora, por não caberem em 12 GB sem *offload* lento: Krea-2, Qwen-Image 2.1 e MiniMax-H3-Image.

Os templates oficiais do ComfyUI pedem as versões grandes (`z_image_turbo_bf16`, `qwen_3_4b`). Para usarem as que já tens, cria atalhos:

```bash
cd ~/ComfyUI/models
ln -sf qwen_3_4b_fp8_mixed.safetensors text_encoders/qwen_3_4b.safetensors
ln -sf z_image_turbo_int8_convrot.safetensors diffusion_models/z_image_turbo_bf16.safetensors
```

## 8.5 Usar o ComfyUI

Os workflows prontos estão na pasta [`workflows/`](https://github.com/DvdDuarte/homelab-ia-local/tree/main/workflows) do repositório. Arrasta o `.json` para a janela do ComfyUI:

| Workflow | O quê |
|----------|-------|
| `z-image-turbo.api.json` | Modelo base |
| `z-image-turbo-nsfw.api.json` | Versão NSFW + codificador sem censura (nós GGUF) |
| `z-image-turbo-lora.api.json`, `z-image-turbo-nsfw-lora.api.json` | Os mesmos, com uma LoRA tua ([capítulo 10](10-lora.html)) |

Parâmetros que funcionam bem:

| Parâmetro | Valor |
|-----------|-------|
| Passos | 8 |
| CFG | 1.0 |
| Sampler / scheduler | `res_multistep` / `simple` |
| ModelSamplingAuraFlow shift | 3 |
| Resolução | 1024×1024, 832×1216 ou 1216×832 |

Tempos nesta RTX 3060 (1024×1024): **~10 s** com o modelo base e **~24 s** com o NSFW. A primeira imagem depois de arrancar demora 40 a 70 s (carrega os modelos).

## 8.6 Fooocus

O Fooocus é a forma mais simples de gerar imagens: sem nós, só prompt, estilos e botões. Usa modelos SDXL.

| | |
|---|---|
| Pasta | `~/Fooocus`, Python 3.10 com `uv`, PyTorch 2.1 + CUDA 12.1 |
| Serviço | `fooocus.service`, `--listen 0.0.0.0 --port 7865 --always-low-vram` |
| Modelos | Usa as pastas `checkpoints` e `loras` do ComfyUI (`config.txt`), sem duplicar ficheiros |

**Não arranca sozinho**, para não disputar a VRAM com o ComfyUI:

```bash
sudo systemctl stop comfyui && sudo systemctl start fooocus    # e o contrário para voltar
```

No primeiro arranque descarrega o modelo SDXL por omissão (~7 GB).

Versões fixas para arrancar sem erros: só o `opencv-contrib-python-headless 4.10.0.84` (sem outras versões do OpenCV, que pedem o `libGL`), e `fastapi 0.104.1`, `starlette 0.27.0` e `pydantic 2.8.2` (com versões mais recentes o Gradio diz que o "localhost não está acessível").
