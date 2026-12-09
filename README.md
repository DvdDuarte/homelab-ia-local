# homelab-ia-local

Manual passo a passo (em português) para montar **ComfyUI** e um **LLM de programação** 100 % locais e sem censura num servidor **Proxmox** com uma **RTX 3060 12 GB** em GPU passthrough.

📖 **Lê o manual em:** https://dvdduarte.github.io/homelab-ia-local/

Conteúdo: WireGuard (split tunnel), BIOS/IOMMU/vfio, rede do Proxmox (incluindo uplink por Wi-Fi USB com NAT), VMs Ubuntu 26.04 por cloud-init, ComfyUI + Z-Image Turbo, llama.cpp + Qwen4-35B-A3B Heretic + Open WebUI, e um script para alternar a GPU entre VMs.

`workflows/` tem workflows do ComfyUI em formato API (arrasta-os para a interface).
