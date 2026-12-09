---
title: 3. VM ComfyUI
nav_order: 4
---

# 3. VM 100: ComfyUI (geração de imagens)

## 3.1 Criar a VM (no host)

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
# cloud-init: utilizador, chave SSH pública e IP fixo
qm set $ID --ide2 local-lvm:cloudinit --ciuser sleiman --sshkeys /root/minha_chave.pub \
  --ipconfig0 ip=10.10.20.101/24,gw=10.10.20.100 --nameserver "1.1.1.1 9.9.9.9"
# GPU inteira (vídeo + áudio) em PCIe
qm set $ID --hostpci0 0000:02:00,pcie=1
qm start $ID
```

Decisões:

| Opção | Porquê |
|-------|--------|
| `machine q35` + `bios ovmf` | PCIe nativo e UEFI, o que as GPUs NVIDIA modernas precisam para passthrough |
| `pre-enrolled-keys=0` | Secure Boot desligado, para o driver NVIDIA carregar sem assinar módulos |
| `cpu host` | A VM usa as instruções reais do i5 (AVX2) |
| `balloon 0` | Com passthrough, a RAM da VM tem de estar toda fixa |
| `hostpci0 0000:02:00,pcie=1` | Passa as duas funções (`.0` GPU e `.1` áudio) de uma vez |
| `gw=10.10.20.100` | O host é o gateway (NAT para o Wi-Fi). Com cabo para o router, usa `10.10.20.1` |

## 3.2 Driver NVIDIA (dentro da VM)

```bash
sudo apt update
sudo apt install -y ubuntu-drivers-common qemu-guest-agent git python3-venv python3-dev build-essential aria2
sudo ubuntu-drivers list --gpgpu          # ver versões disponíveis
sudo ubuntu-drivers install --gpgpu nvidia:620-server-open
sudo apt install -y nvidia-utils-620-server
sudo reboot
nvidia-smi                                 # RTX 3060, 12288 MiB
```

## 3.3 ComfyUI

```bash
cd ~
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI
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

### Serviço systemd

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

## 3.4 Descarregar os modelos

> Usa sempre `-o <nome>` no `aria2c`. O Hugging Face redireciona para uma CDN e, sem isso, o ficheiro fica gravado com um hash no nome.

```bash
M=~/ComfyUI/models
dl() { aria2c -x8 -s8 -d "$2" -o "$(basename "$1")" "$1"; }
dl https://huggingface.co/Comfy-Org/Z-Image-Turbo/resolve/main/split_files/diffusion_models/z_image_turbo_int8_convrot.safetensors $M/diffusion_models
dl https://huggingface.co/lesliemore/z-image-turbo-nsfw-v2-GGUF/resolve/main/z_image_nsfw_v2-Q8_0.gguf $M/diffusion_models
dl https://huggingface.co/Comfy-Org/Z-Image-Turbo/resolve/main/split_files/text_encoders/qwen_3_4b_fp8_mixed.safetensors $M/text_encoders
dl https://huggingface.co/wazimondo/Qwen3-Uncensored-TextEncoders-FLUX-Klein-Z-Image-Turbo-GGUF/resolve/main/Qwen3-4b-Uncensored-Z-Image-Engineer-V4-Q8_0.gguf $M/text_encoders
dl https://huggingface.co/Comfy-Org/Z-Image-Turbo/resolve/main/split_files/vae/ae.safetensors $M/vae
```

## 3.5 Abrir o ComfyUI no browser

- **Com acesso direto à rede 10.10.20.x** (VPN ou cabo): `http://10.10.20.101:8188`
- **Com o servidor só no Wi-Fi (atrás de NAT)**: túnel SSH pelo host:

```powershell
ssh -N -L 8188:10.10.20.101:8188 root@<IP-do-host-no-Wi-Fi>
```

  e abre `http://localhost:8188`.

O ComfyUI não tem password: não o exponhas à internet.

## 3.6 Workflow Z-Image Turbo

Os workflows prontos estão na pasta [`workflows/`](https://github.com/DvdDuarte/homelab-ia-local/tree/main/workflows) do repositório (arrasta o `.json` para o ComfyUI):

- `z-image-turbo.api.json`: modelo base
- `z-image-turbo-nsfw.api.json`: finetune NSFW + codificador sem censura (nós GGUF)

Também tens o template oficial em **Workflow → Browse Templates → Z-Image Turbo (int8)**. Para a versão NSFW, troca o `Load Diffusion Model` por `Unet Loader (GGUF)` e o `Load CLIP` por `CLIPLoader (GGUF)` (tipo `lumina2`).

Parâmetros que funcionam bem:

| Parâmetro | Valor |
|-----------|-------|
| Passos | 8 |
| CFG | 1.0 |
| Sampler / scheduler | `res_multistep` / `simple` |
| ModelSamplingAuraFlow shift | 3 |
| Resolução | 1024×1024, 832×1216 ou 1216×832 |

Tempos medidos nesta RTX 3060 (1024×1024, 8 passos): **~10 s** com o modelo base int8 e **~24 s** com o NSFW Q8 GGUF. A primeira imagem depois de arrancar demora 40–70 s (carrega os modelos e compila kernels).

> Se a primeira geração falhar com um erro do `triton` (`Python.h` em falta), instala o `python3-dev`.

### Templates oficiais sem downloads extra

Os templates oficiais "Z-Image Turbo" pedem `z_image_turbo_bf16.safetensors` (11,5 GB) e `qwen_3_4b.safetensors` (7,5 GB). Para usarem as versões int8/fp8 que já tens, cria atalhos com esses nomes:

```bash
cd ~/ComfyUI/models
ln -sf qwen_3_4b_fp8_mixed.safetensors text_encoders/qwen_3_4b.safetensors
ln -sf z_image_turbo_int8_convrot.safetensors diffusion_models/z_image_turbo_bf16.safetensors
```
