---
title: 7. Partilhar a GPU
nav_order: 8
---

# 7. Partilhar a RTX 3060 entre as duas VMs

As VMs do ComfyUI (100) e do LLM (101) têm a mesma RTX 3060. O Proxmox **não deixa arrancar** uma VM se a GPU já estiver na outra, e as duas juntas também não cabem na RAM. Por isso corre **uma de cada vez**, e troca-se de três formas:

| Onde | Como |
|------|------|
| Browser | Painel da GPU, `http://10.10.20.120:8099` (também na homepage) |
| Telemóvel | Widget **Homelab · GPU** ([capítulo 4](04-acesso.html)) |
| Terminal | `ssh pvew gpu-switch llm` |

Trocar demora 1 a 3 minutos: a VM ligada desliga, a outra arranca, e o serviço carrega o modelo.

## 7.1 Script `gpu-switch` (no host)

[`/usr/local/bin/gpu-switch`](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/host/gpu-switch) desliga uma VM (até 120 s, depois força) e arranca a outra:

```bash
cp ferramentas/host/gpu-switch /usr/local/bin/ && chmod +x /usr/local/bin/gpu-switch
gpu-switch comfyui   # imagens
gpu-switch llm       # chat e programação
gpu-switch off       # desliga as duas (poupa RAM e energia)
gpu-switch status    # o que está ligado, e os links
```

Nenhuma das duas arranca sozinha com o servidor (`onboot 0`). Para mudar isso: `qm set 101 --onboot 1`.

## 7.2 Painel da GPU (`gpu-control`)

Uma pequena app Python ([`ferramentas/gpu-control/app.py`](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/gpu-control/app.py)) no contentor `media`, no mesmo compose da homepage. Faz o mesmo que o `gpu-switch`, mas pela API do Proxmox, e mostra o estado de cada VM.

| Porta | Para quê |
|-------|----------|
| `8099` | Página com botões, `/api/status`, `/api/switch/{llm,comfyui,off}`, `/api/resumo`, `/links` (página de links para quem entra por túnel) e `/servicos` (ligar e desligar serviços, [capítulo 18.5](18-homepage.html)) |
| `8098` | A mesma API, mas só com o cabeçalho `X-Homelab-Token`: usada pelos widgets do telemóvel |

Usa um token do Proxmox que **só pode ligar e desligar as VMs 100 e 101** e ler o estado do host:

```bash
pveum role add GPUSwitch -privs "VM.PowerMgmt VM.Audit"
pveum user add gpuswitch@pve --comment "Painel da GPU"
pveum acl modify /vms/100 -user gpuswitch@pve -role GPUSwitch
pveum acl modify /vms/101 -user gpuswitch@pve -role GPUSwitch
pveum acl modify /nodes/pve -user gpuswitch@pve -role PVEAuditor   # ler a RAM livre
pveum user token add gpuswitch@pve panel --privsep 0
```

No `.env` da homepage: `PVE_TOKEN_ID=gpuswitch@pve!panel`, `PVE_TOKEN_SECRET`, `PHONE_TOKEN` (chave dos widgets) e a password do Beszel (`HOMEPAGE_VAR_BESZEL_PW`), que o `/api/resumo` usa. Os serviços em baixo vêm da página de estado pública do Uptime Kuma, sem login.

```bash
cd /opt/stack/homepage && docker-compose up -d --build
```

## 7.3 Proteção contra falta de memória

Uma vez, ligar a VM do LLM (então com 22 GB) com todos os serviços a correr esgotou a RAM do host: a carga subiu a 100 e o SSH deixou de responder. Desde então:

- As duas VMs têm **20 GB** (`qm set 101 --memory 20480`). O LLM continua a carregar, porque grande parte do modelo fica na VRAM.
- O painel **recusa ligar uma VM** se o host não tiver a RAM dela mais 1,5 GB livres, e mostra o erro em vez de arrancar.

Se o servidor deixar de responder depois de ligar uma VM, espera um pouco e desliga-a pela consola (`qm shutdown 101`). Mais RAM resolve isto de vez ([capítulo 23](23-proximos-passos.html)).
