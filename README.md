# homelab-ia-local

Manual (em português) de um servidor caseiro em **Proxmox**: IA 100 % local e sem censura numa **RTX 3060 12 GB** (ComfyUI + Z-Image Turbo, llama.cpp + Qwen4 Heretic) e os serviços da casa em Docker (Jellyfin, Immich, monitorização, inventários), com backups no Proxmox Backup Server.

📖 **Lê o manual em:** https://dvdduarte.github.io/homelab-ia-local/

Um capítulo por tema, em quatro partes: **Base** (Proxmox, rede, acesso, discos, backups), **IA** (GPU, imagens, vídeo e 3D, LoRA, LLM, chat, programação, voz), **Serviços** (filmes, fotos, homepage, monitorização, casa, ferramentas) e **Manutenção** (problemas e próximos passos).

- `ferramentas/`: ficheiros de configuração (docker-compose, scripts do host, painel da GPU, app Android, atalhos do PC). Sem segredos: esses ficam nos `.env` do servidor.
- `workflows/`: workflows do ComfyUI em formato API (arrasta-os para a interface).
