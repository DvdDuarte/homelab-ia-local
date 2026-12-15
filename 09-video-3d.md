---
title: 9. Vídeo e modelos 3D
nav_order: 10
---

# 9. Gerar vídeo e modelos 3D (ainda não instalado)

O mesmo ComfyUI da VM 100 ([capítulo 8](08-imagens.html)) também gera **vídeos curtos** e **modelos 3D com textura** a partir de uma imagem, sem pagar serviços como o Higgsfield ou o Tripo. Este capítulo diz o que escolher para a RTX 3060 de 12 GB e como instalar quando quiseres. **Nada disto está instalado ainda.**

Expectativas realistas: funciona, mas é mais lento e um pouco abaixo dos serviços pagos. Um vídeo de 5 s leva minutos, não segundos.

| Quero… | Modelo | No ComfyUI | Cabe em 12 GB? |
|--------|--------|------------|----------------|
| Modelo 3D com textura a partir de uma foto | **Pixal3D** | Nativo (nós *3D Advanced*) | Sim, com resolução moderada |
| Alternativa 3D | **TRELLIS.2** | Nativo, pesos int8 | Sim, a resolução baixa/média |
| Só a forma 3D (sem textura) | Hunyuan3D 2.x | Nativo (forma) | Sim; a textura do 2.1 pede ~21 GB |
| Vídeo a partir de texto ou imagem, rápido | **LTX-2** (versão *distilled*) | Nativo | Sim, a ~540p, em FP8 ou GGUF |
| Vídeo com mais qualidade | **Wan 2.2** | Nativo | O 5B sim; o 14B só em GGUF Q4 e devagar |

## 9.1 Modelos 3D

### Pixal3D (recomendado) e TRELLIS.2

Os dois correm como **nós nativos** do ComfyUI desde que o projeto os integrou: não precisam das extensões compiladas dos repositórios originais. Segundo a equipa do ComfyUI, o Pixal3D costuma ser melhor porque a malha segue mais fielmente a imagem de entrada.

Como funcionam: dás uma imagem (de preferência o objeto sozinho, com fundo liso), o modelo gera a forma e depois uma textura PBR (cor, metálico, rugosidade). O resultado é um ficheiro **GLB** em `ComfyUI/output/3d/`, que se vê no nó *Preview 3D (Advanced)*.

Instalar (quando quiseres):

1. Atualiza o ComfyUI (`git pull` e `pip install -r requirements.txt` no `~/ComfyUI`).
2. **Workflow → Browse Templates → 3D** e abre o template do Pixal3D ou do TRELLIS.2. O ComfyUI mostra os ficheiros que faltam e onde vão (`diffusion_models`, `vae`, `clip_vision`).
3. Descarrega-os com `aria2c ... -o <nome>` como no [capítulo 8.4](08-imagens.html).

Dicas para 12 GB:

- No TRELLIS.2 usa a versão **int8** (~5 GB) e uma resolução de detalhe baixa ou média. Com resolução alta, o modelo passa para a RAM e fica minutos "parado".
- Para a VM não ficar sem RAM, mantém os 20 GB e não corras outro modelo ao mesmo tempo.

### Imprimir na Bambu P2S

O GLB abre no Blender. Para imprimir: **File → Export → STL** (ou 3MF), e abre no Bambu Studio. Modelos gerados por IA costumam precisar de "reparar" a malha (o Bambu Studio oferece-se para isso) e de uma base plana.

### Hunyuan3D

Bom a gerar a **forma**, que cabe em ~10 GB. A **textura** do Hunyuan3D 2.1 pede ~21 GB segundo a Tencent, por isso numa 3060 usa o Hunyuan3D só para a forma, ou usa o Pixal3D para tudo.

## 9.2 Vídeo

### LTX-2 (o mais rápido)

O LTX-2 (Lightricks) gera vídeo a partir de texto ou de uma imagem, e algumas versões geram também o **som**. A versão *distilled* usa poucos passos e é várias vezes mais rápida.

- Em 12 GB usa os pesos **FP8** ou **GGUF Q4** e baixa a resolução para **~540p** (a NVIDIA recomenda isto para placas de 12 GB).
- O codificador de texto é grande: deixa-o na RAM (*offload*), não na VRAM.
- Template: **Workflow → Browse Templates → Video → LTX-2**.

### Wan 2.2 (mais qualidade)

O Wan 2.2 (Alibaba) dá o melhor movimento e consistência entre os modelos abertos.

| Versão | Numa 3060 |
|--------|-----------|
| **TI2V 5B** | Cabe em 12 GB; texto ou imagem para vídeo a 720p. Começa por esta |
| 14B (T2V / I2V) | Só em **GGUF Q4_K_M** com *offload*, a 480p; relatos de ~20 min por clipe de 5 s |

Template: **Workflow → Browse Templates → Video → Wan 2.2**. Para o 14B em GGUF usa os nós **Unet Loader (GGUF)** que já estão instalados.

### Dicas para vídeo

- Testa primeiro um clipe **curto e pequeno** (480p, 2 a 3 s). Só depois sobe a resolução e a duração.
- Se der *out of memory*: baixa a resolução, usa uma quantização mais pequena ou liga o *offload* do modelo para a RAM.
- O vídeo usa muita RAM da VM. Com os 20 GB atuais, os modelos maiores podem não caber; é mais uma razão para os 64 GB ([capítulo 23](23-proximos-passos.html)).
- Os vídeos ficam em `~/ComfyUI/output/`.

## 9.3 Fontes

Os números de memória e tempo vêm sobretudo de guias da comunidade e variam com a versão. Confirma sempre com um teste pequeno.

- [TRELLIS.2 e Pixal3D nativos no ComfyUI (blog do ComfyUI)](https://blog.comfy.org/p/trellis2-and-pixal3d-are-now-native) e [tutorial do Pixal3D](https://docs.comfy.org/tutorials/3d/pixal3d)
- [Hunyuan3D 2.1: requisitos oficiais](https://raw.githubusercontent.com/Tencent-Hunyuan/Hunyuan3D-2.1/main/README.md)
- [LTX-2 no ComfyUI (guia da NVIDIA)](https://www.nvidia.com/en-gb/geforce/news/rtx-ai-video-generation-guide) e [documentação do ComfyUI](https://docs.comfy.org/tutorials/video/ltx/ltx-2)
- [Wan 2.2: requisitos por versão](https://willitrunai.com/blog/wan-2-2-vram-requirements) e [GGUF numa GPU de 12 GB](https://wan27.org/blog/wan-2-2-gguf-guide)
