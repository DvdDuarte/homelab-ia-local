---
title: 6. Escolha dos modelos
nav_order: 7
---

# 6. Escolha dos modelos (dezembro de 2026)

O ponto de partida é **12 GB de VRAM e 32 GB de RAM no host**. Em cada VM ficam ~20–24 GB de RAM.

## Imagem: Z-Image Turbo

| Ficheiro | Tamanho | Pasta do ComfyUI | Para quê |
|----------|---------|------------------|----------|
| `z_image_turbo_int8_convrot.safetensors` ([Comfy-Org/Z-Image-Turbo](https://huggingface.co/Comfy-Org/Z-Image-Turbo)) | 5,8 GB | `models/diffusion_models` | Modelo base, fotorrealista, 8 passos |
| `z_image_turbo_nsfw_v2-Q8_0.gguf` ([lesliemore/z-image-turbo-nsfw-v2-GGUF](https://huggingface.co/lesliemore/z-image-turbo-nsfw-v2-GGUF)) | 6,7 GB | `models/diffusion_models` | Finetune **sem censura** (NSFW) |
| `qwen_3_4b_fp8_mixed.safetensors` | 5,2 GB | `models/text_encoders` | Codificador de texto oficial |
| `Qwen3-4b-Uncensored-Z-Image-Engineer-V4-Q8_0.gguf` ([wazimondo/…](https://huggingface.co/wazimondo/Qwen3-Uncensored-TextEncoders-FLUX-Klein-Z-Image-Turbo-GGUF)) | 4,0 GB | `models/text_encoders` | Codificador de texto sem censura (segue melhor prompts explícitos) |
| `ae.safetensors` | 0,3 GB | `models/vae` | VAE |

**Porquê este e não outros:**

- **Z-Image Turbo** (Alibaba Tongyi, Apache 2.0) é o modelo moderno com melhor relação qualidade/velocidade que cabe *inteiro* em 12 GB. Usa 8 passos, tem pele e mãos muito realistas e é o que tem mais LoRAs e finetunes da comunidade.
- A versão **int8** usa os tensor cores INT8 da RTX 3060 (Ampere). As versões **FP8/NVFP4** não têm aceleração nesta geração de placa.
- Ficaram de fora, por não caberem em 12 GB sem offload lento: **Krea-2** (12,6 GB só o modelo), **Qwen-Image 2.1** (13 GB + codificador de 16 GB) e **MiniMax-H3-Image** (≥ 11,7 GB + codificador de ≥ 6,8 GB).

### Imagens tuas (a tua cara)

Para gerar imagens com a tua cara de forma consistente, o caminho certo é treinar uma **LoRA de personagem** do Z-Image Turbo com 20–40 fotos tuas:

- Ferramenta: [ostris/ai-toolkit](https://github.com/ostris/ai-toolkit), que suporta Z-Image Turbo e treina em 12 GB com quantização.
- Fotos variadas (ângulos, luz, roupa), recortadas a 1024 px, com uma palavra-gatilho única (ex.: `sl3iman`).
- A LoRA resultante (~100–300 MB) vai para `ComfyUI/models/loras` e carrega-se com o nó **LoraLoaderModelOnly**.

> Usa só fotos tuas ou de adultos que deram consentimento explícito.

## Programação e conversa: Qwen4-35B-A3B Heretic

| Ficheiro | Tamanho |
|----------|---------|
| `Qwen4-35B-A3B-Heretic-SMX3_XL.gguf` ([synthetic0x/Qwen4-35B-A3B-Heretic-GGUF](https://huggingface.co/synthetic0x/Qwen4-35B-A3B-Heretic-GGUF)) | 28,8 GB |
| `Qwen4-35B-A3B-Heretic-V2-DenseOnly.gguf` (LoRA V2, 1,3 MB) | — |
| `mmproj-Qwen4-35B-A3B-Heretic-BF16.gguf` (visão: ler imagens/screenshots) | 0,8 GB |

**Porquê:**

- O **Qwen4-35B-A3B** saiu a 3 de dezembro de 2026 (Apache 2.0). É um **MoE**: tem 35 B de parâmetros, mas só ~3 B estão ativos por token. Assim, as camadas "densas" ficam na GPU e os *experts* ficam na RAM, e mesmo assim corre a uma velocidade útil num i5 de 4 cores.
- **Heretic** é a técnica de *abliteration* (remover a direção de recusa) que menos estraga o modelo. A **LoRA V2** elimina as recusas que sobravam no modo de raciocínio e noutras línguas (0 % de recusas no teste do autor, com cerca de -4 pp no GPQA).
- **SMX3_XL** é uma quantização mista feita para caber em "pouca VRAM + RAM". O Q4_K_M (33,5 GB) não cabe em 12 GB de VRAM mais ~22 GB de RAM.
- Alternativas, se quiseres trocar: o modelo oficial `unsloth/Qwen4-35B-A3B-GGUF` (com censura) ou `SC117/Qwen4-35B-A3B-abliterated-UD-GGUF`.
