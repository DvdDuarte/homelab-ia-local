---
title: 19. Netbox, Tabby e widgets no Android
nav_order: 20
---

# 19. Netbox, Tabby e widgets no Android

## 19.1 Netbox

Documentação da rede: VLANs do MikroTik, endereços IP, equipamentos e cabos. Corre no CT 120, em `http://10.10.20.120:8088` (utilizador `admin`, password no `credenciais-servicos.txt`).

Instalado a partir do repositório oficial `netbox-docker` (ramo `release`) em `/opt/stack/netbox`:

- Passwords da base de dados, do Redis e a `SECRET_KEY` trocadas por valores aleatórios em `env/*.env` (os do repositório são públicos).
- [`docker-compose.override.yml`](ferramentas/netbox-override.yml): porta `8088:8080` (a 8000 é do SillyTavern), `start_period` de 300 s para o primeiro arranque e o administrador criado automaticamente.

Por onde começar: *Organization → Sites* (Casa) → *IPAM → VLANs* (10, 20, 60...) → *IPAM → Prefixes* (`10.10.20.0/24`...) → *IP Addresses* (`.100` Proxmox, `.120` media...).

## 19.2 Tabby

Autocompletar código e chat no VS Code, sem serviços externos. Corre na **VM do LLM** (`10.10.20.102:8070`), porque usa o Qwen4 que já lá está:

```toml
# ~/tabby/config.toml
[model.completion.http]
kind = "llama.cpp/completion"
api_endpoint = "http://10.10.20.102:8080"
prompt_template = "<|fim_prefix|>{prefix}<|fim_suffix|>{suffix}<|fim_middle|>"

[model.chat.http]
kind = "openai/chat"
model_name = "qwen4"
api_endpoint = "http://10.10.20.102:8080/v1"
api_key = "local"
```

O Qwen4 suporta *fill-in-the-middle* (testado com `/infill` no llama-server). O Tabby só corre o modelo de *embeddings* na GPU (~300 MB de VRAM), por isso o Docker da VM precisa do `nvidia-container-toolkit` (`nvidia-ctk runtime configure --runtime=docker`). Arranque: `~/tabby/iniciar.sh` (`docker run --gpus all ... serve --device cuda`).

Primeiro uso: abre `http://10.10.20.102:8070`, cria a conta de administrador, copia o *token* e põe-no na extensão **Tabby** do VS Code (endpoint `http://10.10.20.102:8070`). Só funciona com a VM do LLM ligada.

## 19.3 Limite de RAM

Com os serviços dos capítulos 16 a 19 o servidor ficou no limite: com a VM do LLM a 22 GB, o host ficou sem memória, a carga subiu a 100 e o SSH deixou de responder. Duas mudanças:

- VM 101 passou para **20 GB** (`qm set 101 --memory 20480`). O modelo continua a carregar e a VM fica com ~17 GB disponíveis, porque grande parte do modelo está na VRAM.
- O painel GPU (capítulo 9) agora **recusa ligar uma VM** se o host não tiver a RAM dela + 1,5 GB livres, e mostra o erro em vez de arrancar. Para isso o utilizador `gpuswitch@pve` tem o papel `PVEAuditor` em `/nodes/pve` (só leitura).

Mais RAM (o i5-7500 aceita 64 GB) resolve isto de vez.

## 19.4 Widgets no Android

Uma app pequena, feita para este servidor, com dois widgets para o ecrã principal. É gratuita e o código está em [`ferramentas/android/app`](ferramentas/android/app):

- **Homelab · estado:** barras de CPU, RAM e disco (ficam amarelas a 75% e vermelhas a 90%), temperatura, serviços em baixo e o estado da GPU. Toca para atualizar; atualiza sozinho a cada ~15 min.
- **Homelab · GPU:** botões *LLM*, *ComfyUI* e *Desligar*, com o ativo destacado.

**Como chega ao servidor sem túnel.** O painel GPU tem uma segunda porta, **8098**, com a mesma API mas que exige o cabeçalho `X-Homelab-Token`. A API expõe só `/api/status`, `/api/resumo` (CPU, RAM, disco e temperatura do Beszel, mais os serviços em baixo do Uptime Kuma) e `/api/switch/...`. O host reencaminha `192.168.1.245:8099` para essa porta com o `systemd-socket-proxyd`, que vem com o systemd ([unidades](ferramentas/android/homelab-widgets.systemd.txt)). A chave está no `.env` do Homepage (`PHONE_TOKEN`) e no `credenciais-servicos.txt`.

**Compilar** (sem Android Studio nem Gradle; precisa do JDK 17 e do Android SDK com `build-tools;35.0.0` e `platforms;android-35`):

```bash
cd ferramentas/android/app && ./compilar.sh      # gera Homelab-widgets.apk
adb install -r Homelab-widgets.apk
adb shell am start -n pt.homelab.widgets/.Definicoes --es url http://192.168.1.245:8099 --es chave '<chave>'
```

Depois: mantém o dedo no ecrã principal → *Widgets* → *Homelab*.

Fora de casa, os widgets só funcionam quando o servidor estiver ligado ao MikroTik por cabo e o WireGuard chegar à rede `10.10.20.x`. Nessa altura, muda o endereço na app para `http://10.10.20.120:8098`.

Os atalhos do Termux (`ferramentas/android/widgets`) continuam disponíveis como alternativa em texto, e a notificação fixa é opcional (atalho *Monitor - ligar*).
