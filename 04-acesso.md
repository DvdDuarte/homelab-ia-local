---
title: 4. Acesso (PC e telemóvel)
nav_order: 5
---

# 4. Aceder aos serviços do PC e do telemóvel

Os serviços estão na rede interna `10.10.20.x`, atrás do host. O PC e o telemóvel estão na rede de casa `192.168.1.x` e não sabem lá chegar. Há três formas, da mais simples à mais completa:

| Forma | Serve para | Precisa de |
|-------|------------|------------|
| **Rota estática no router** | Todos os aparelhos da casa, incluindo TVs | Acesso ao router |
| **Rota no PC** | Só o PC | Uma vez, como administrador |
| **Túneis SSH** (atalhos) | PC e telemóvel, sem mexer em nada | A chave SSH do host |

## 4.1 Rota estática no router (recomendado)

No router cria a rota *10.10.20.0/24 via 192.168.1.245*. Nos routers da MEO fica em *Rede local → Encaminhamento / Rotas estáticas*. A partir daí qualquer aparelho de casa abre `http://10.10.20.120:3000` diretamente.

## 4.2 Atalho no PC (Windows)

O atalho **Homelab** no ambiente de trabalho ([`Homelab.cmd`](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/windows/Homelab.cmd), que corre o [`Homelab.ps1`](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/windows/Homelab.ps1)):

1. Se o PC já chega à rede `10.10.20.x`, abre a homepage.
2. Se não, e estás em casa, oferece-se para criar a rota permanente (pede administrador uma vez):
   ```powershell
   route -p add 10.10.20.0 mask 255.255.255.0 192.168.1.245
   ```
3. Se não der, abre **túneis SSH** para os serviços principais (porta local = porta do serviço) e uma página com os links.

O SSH usa o atalho `pvew` do `~/.ssh/config` (host `192.168.1.245`, utilizador `root`, chave `homelab_ed25519`).

Um túnel à mão, para um serviço só:

```powershell
ssh -N -L 8188:10.10.20.101:8188 pvew     # e abre http://localhost:8188
```

## 4.3 Telemóvel Android: app com widgets

Uma app pequena, feita para este servidor, com dois widgets para o ecrã principal. É gratuita, sem anúncios, e o código está em [`ferramentas/android/app`](https://github.com/DvdDuarte/homelab-ia-local/tree/main/ferramentas/android/app):

- **Homelab · estado:** barras de CPU, RAM e disco (amarelas a 75 % e vermelhas a 90 %), temperatura, serviços em baixo e o estado da GPU. Toca para atualizar; atualiza sozinho a cada ~15 min.
- **Homelab · GPU:** botões *LLM*, *ComfyUI* e *Desligar*, com o ativo destacado.

Para pôr no ecrã: mantém o dedo no ecrã principal → *Widgets* → *Homelab*.

### Como chega ao servidor sem túnel

O painel da GPU ([capítulo 7](07-gpu.html)) tem uma segunda porta, **8098**, que exige o cabeçalho `X-Homelab-Token` e só expõe `/api/status`, `/api/resumo` (CPU, RAM, disco e temperatura do Beszel, mais os serviços em baixo do Uptime Kuma) e `/api/switch/...`. O host reencaminha `192.168.1.245:8099` para essa porta com o `systemd-socket-proxyd`, que já vem com o systemd ([unidades](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/android/homelab-widgets.systemd.txt)). A chave está no `.env` da homepage (`PHONE_TOKEN`) e no `credenciais-servicos.txt`.

### Compilar e instalar

Sem Android Studio nem Gradle. Precisa do JDK 17 e do Android SDK com `build-tools;35.0.0` e `platforms;android-35`:

```bash
cd ferramentas/android/app && ./compilar.sh      # gera Homelab-widgets.apk
adb install -r Homelab-widgets.apk
adb shell am start -n pt.homelab.widgets/.Definicoes --es url http://192.168.1.245:8099 --es chave '<chave>'
```

> Ao escrever texto com `adb shell input text`, o teclado SwiftKey duplica letras. Troca temporariamente para o Gboard com `adb shell ime set com.google.android.inputmethod.latin/com.android.inputmethod.latin.LatinIME` e volta ao SwiftKey no fim.

Os widgets só funcionam no Wi-Fi de casa. Fora de casa, precisam do servidor ligado ao MikroTik e da VPN ([capítulo 3.5](03-rede.html#35-quando-o-servidor-tiver-cabo-para-o-mikrotik)).

## 4.4 Telemóvel Android: atalhos com túnel (Termux)

Alternativa para abrir os serviços no browser do telemóvel sem rota no router:

1. Instala o **Termux** e o **Termux:Widget** a partir do **F-Droid** (as versões da Play Store estão desatualizadas). O **Termux:API** é opcional e mostra avisos.
2. No Termux:
   ```bash
   curl -fsSL https://raw.githubusercontent.com/DvdDuarte/homelab-ia-local/main/ferramentas/android/setup.sh | bash
   ```
   Instala o `openssh`, copia os atalhos para `~/.shortcuts`, gera a chave `~/.ssh/homelab_android` e mostra a chave pública.
3. Junta a chave pública ao `/root/.ssh/authorized_keys` do host, **limitada aos túneis**, para que não abra uma shell nem chegue a outros destinos:
   ```
   restrict,port-forwarding,command="/usr/sbin/nologin",permitopen="10.10.20.120:3000",permitopen="10.10.20.120:8099",... ssh-ed25519 AAAA... android
   ```
   Um `permitopen` para cada serviço do atalho.
4. No ecrã principal: toque longo → *Widgets* → **Termux:Widget**.

O atalho **Homelab** abre os túneis e a página `http://localhost:8099/links`; **Homelab-fechar** fecha-os. Em [`ferramentas/android/widgets`](https://github.com/DvdDuarte/homelab-ia-local/tree/main/ferramentas/android/widgets) há também atalhos de texto para o estado e para trocar a GPU.

## 4.5 Endereços de tudo

| Serviço | Endereço | Capítulo |
|---------|----------|----------|
| Proxmox | `https://192.168.1.245:8006` | [2](02-proxmox.html) |
| Proxmox Backup Server | `https://10.10.20.130:8007` | [6](06-backups.html) |
| Homepage | `http://10.10.20.120:3000` | [17](17-homepage.html) |
| Painel da GPU | `http://10.10.20.120:8099` | [7](07-gpu.html) |
| ComfyUI / Fooocus | `http://10.10.20.101:8188` / `:7865` | [8](08-imagens.html) |
| Open WebUI / API do LLM | `http://10.10.20.102:3000` / `:8080/v1` | [10](10-llm.html), [11](11-chat-pesquisa.html) |
| Tabby | `http://10.10.20.102:8070` | [12](12-programacao.html) |
| Restantes serviços | `http://10.10.20.120:<porta>` | tabela do [capítulo 14](14-contentor-servicos.html) |
