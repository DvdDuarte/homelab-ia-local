---
title: 10. LoRA com a tua cara
nav_order: 11
---

# 10. Criar uma LoRA com a tua cara

Uma **LoRA** é um pequeno ficheiro (~80 MB) que ensina ao Z-Image Turbo como é uma pessoa. Depois de treinada, escreves a **palavra-gatilho** no prompt e o modelo gera essa pessoa em qualquer cena. A mesma LoRA funciona no workflow normal e no NSFW.

> Usa isto só com fotos **tuas** (ou de adultos que te deram autorização explícita). Treinar e gerar imagens íntimas de outra pessoa sem consentimento é ilegal em Portugal e na maioria dos países.

| | |
|---|---|
| Ferramenta | [ai-toolkit](https://github.com/ostris/ai-toolkit) (Ostris), com o *training adapter* para o Z-Image Turbo |
| Onde corre | VM 100 (comfyui), com a GPU (`gpu-switch comfyui`) |
| Tempo | ~3 h 15 min para 2500 passos na RTX 3060 (4,6 s por passo, medido) |
| Memória | ~8 GB de VRAM a 512/768 px (o codificador de texto fica na RAM) |
| Resultado | `~/ComfyUI/models/loras/<nome>.safetensors` |

## 10.1 Preparar as fotos (a parte mais importante)

A qualidade da LoRA depende quase só das fotos. Junta **25 a 40 fotos** tuas:

- **Variedade:** grandes planos da cara (metade), meio corpo e corpo inteiro; ângulos de frente, perfil e 3/4; luz de dia, interior e noite; expressões e roupas diferentes; fundos diferentes.
- **Qualidade:** nítidas, bem iluminadas, pelo menos 1024 px no lado menor. Nada de filtros, óculos de sol ou cara tapada.
- **Só tu** na foto (corta as outras pessoas).
- Para resultados NSFW mais fiéis ao teu corpo, podes incluir algumas fotos tuas em tronco nu ou de roupa interior. Não é obrigatório: o modelo NSFW já sabe desenhar corpos, e a LoRA ensina sobretudo a cara.

### Legendas

Cada foto pode ter um ficheiro `.txt` com o mesmo nome (`foto01.jpg` → `foto01.txt`). A legenda deve começar pela palavra-gatilho e descrever **o que muda** de foto para foto (roupa, sítio, pose), e não a tua cara:

```text
photo of sl3iman, wearing a black hoodie, sitting in a car, looking at the camera
```

Se não escreveres legendas, o script cria `photo of <gatilho>` em cada uma. Funciona, mas as legendas descritivas dão uma LoRA mais flexível.

**Palavra-gatilho:** uma palavra inventada que não exista, por exemplo `sl3iman`. Não uses o teu nome real nem palavras comuns como `man`.

## 10.2 Instalar o ai-toolkit (uma vez)

Na VM do ComfyUI:

```bash
cd ~
git clone https://github.com/ostris/ai-toolkit.git
# o ai-toolkit quer Python 3.12; o uv descarrega-o sem mexer no Python do sistema
python3 -m venv ~/.uv-venv && ~/.uv-venv/bin/pip install uv
cd ~/ai-toolkit
PATH=$HOME/.uv-venv/bin:$PATH python3 -m manager install
```

O `manager install` deteta a GPU, cria o ambiente Python com o PyTorch certo e instala tudo dentro de `~/ai-toolkit` (demora 10 a 15 min).

A VM tem 20 GB de RAM e o ai-toolkit precisa de mais enquanto carrega e quantiza o modelo. Sem swap o processo é morto pelo kernel (`Killed`, código 137). Cria 16 GB de swap:

```bash
sudo fallocate -l 16G /swapfile && sudo chmod 600 /swapfile
sudo mkswap /swapfile && sudo swapon /swapfile
echo "/swapfile none swap sw 0 0" | sudo tee -a /etc/fstab
```

Descarrega o modelo base antes do primeiro treino (~33 GB). O downloader por defeito (Xet) é muito lento e gasta muita RAM nesta ligação, por isso desliga-o:

```bash
HF_HUB_DISABLE_XET=1 ~/ai-toolkit/.venv/bin/hf download Tongyi-MAI/Z-Image-Turbo --max-workers 4
```

Copia a ferramenta deste repositório para a VM:

```bash
mkdir -p ~/bin ~/lora
cp ferramentas/lora/treinar-lora ferramentas/lora/zimage-lora.template.yaml ~/bin/
chmod +x ~/bin/treinar-lora
```

### Ajuste obrigatório para GPUs de 12 GB

Ao preparar as legendas, o ai-toolkit codifica 16 de uma vez, e isso esgota os 12 GB da 3060. Muda para uma de cada vez:

```bash
sed -i "s/^TEXT_EMBED_CACHE_BATCH = 16 /TEXT_EMBED_CACHE_BATCH = 1 /" ~/ai-toolkit/toolkit/dataloader_mixins.py
```

Como alteraste um ficheiro do ai-toolkit, o `manager update` deixa de o atualizar sozinho. Para atualizar, desfaz esta alteração com `git -C ~/ai-toolkit checkout toolkit/dataloader_mixins.py`, corre o update e volta a aplicá-la.

O modelo de configuração (`zimage-lora.template.yaml`) já traz o resto do que é preciso para caber em 12 GB:

| Opção | Valor | Porquê |
|-------|-------|--------|
| `quantize` / `quantize_te` | `qfloat8` | Modelo e codificador de texto em 8 bits |
| `layer_offloading_text_encoder_percent` | `1.0` | O codificador de texto (4B) fica todo na RAM |
| `layer_offloading_transformer_percent` | `0.0` | O modelo de imagem fica todo na GPU (mais rápido) |
| `resolution` | `[512, 768]` | A 1024 px não cabe em 12 GB |
| `cache_text_embeddings` | `true` | As legendas são codificadas uma vez e guardadas em disco |
| `skip_first_sample` | `true` | Não gera amostras antes de começar |

## 10.3 Enviar as fotos para a VM

Do PC (PowerShell), com as fotos numa pasta `fotos`:

```powershell
ssh comfyui mkdir -p lora/eu/fotos
scp .\fotos\* comfyui:lora/eu/fotos/
```

## 10.4 Treinar

```bash
gpu-switch comfyui          # no host, se a GPU estiver no LLM
ssh comfyui
treinar-lora eu sl3iman     # nome da LoRA, palavra-gatilho, [passos=2500]
```

O script:
1. confirma que há fotos suficientes e cria as legendas que faltam;
2. **pára o ComfyUI** para a GPU ficar livre;
3. treina (cerca de 5 min a carregar e quantizar o modelo, depois ~4,6 s por passo);
4. copia a LoRA final para `~/ComfyUI/models/loras/eu.safetensors` e volta a ligar o ComfyUI.

Se a ligação SSH cair o treino pára, por isso corre-o dentro de `tmux` (`tmux new -s lora`, e mais tarde `tmux attach -t lora`).

A cada 500 passos o ai-toolkit grava um *checkpoint* e gera 3 imagens de teste em `~/lora/output/eu/samples`. Compara-as: se aos 2000 passos já estás parecido e aos 2500 as imagens ficam "plastificadas" ou sempre com a mesma pose, usa o *checkpoint* anterior (copia-o para `models/loras`).

## 10.5 Usar no ComfyUI

### Com os workflows prontos

Na pasta `workflows/` deste repositório há dois workflows com a LoRA já ligada:

- `z-image-turbo-lora.api.json`: modelo normal
- `z-image-turbo-nsfw-lora.api.json`: modelo NSFW

Arrasta o ficheiro para a janela do ComfyUI. Depois, no nó **LoraLoaderModelOnly**, escolhe a tua LoRA e, no prompt, troca `sl3iman` pela tua palavra-gatilho. Testados com uma LoRA de teste: ~60 s no normal e ~80 s no NSFW na primeira imagem (inclui carregar os modelos).

### À mão, nos teus workflows

1. Abre o workflow **Z-Image Turbo** ou **Z-Image Turbo NSFW**.
2. Clica duas vezes no fundo, procura **LoraLoaderModelOnly** e liga-o entre o carregador do modelo e o **ModelSamplingAuraFlow** (ou o KSampler).
3. Escolhe `eu.safetensors` com força **0,8 a 1,0**.
4. Usa a palavra-gatilho no prompt: `photo of sl3iman, ...`.

Com o modelo NSFW, se a cara ficar menos parecida, sobe a força da LoRA para 1,1 ou 1,2.

## 10.6 Problemas comuns

| Sintoma | Solução |
|---------|---------|
| `CUDA out of memory` | Confirma que o ComfyUI parou (`systemctl status comfyui`), que aplicaste o ajuste de 10.2 e que usas o modelo de configuração deste repositório. |
| `Killed` (código 137) | Falta swap na VM (ver 10.2). |
| `Couldn't swap QLinear.weight` | Não uses `unload_text_encoder: true` com o modelo quantizado: usa `layer_offloading` como no modelo de configuração. |
| Não se parece contigo | Mais fotos de cara, legendas melhores, ou mais passos (3000). |
| Fica sempre com a mesma roupa ou fundo | As fotos são muito parecidas entre si. Varia mais e descreve a roupa nas legendas. |
| Imagens "queimadas" ou com artefactos | Treino a mais: usa um *checkpoint* anterior ou baixa a força da LoRA. |
