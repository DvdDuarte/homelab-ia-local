---
title: 19. Monitorização
nav_order: 20
---

# 19. Monitorização: Beszel, Scrutiny e Uptime Kuma

| Serviço | Porta | Responde a |
|---------|-------|------------|
| **[Beszel](https://beszel.dev)** | 8090 | "Como está o servidor?" CPU, RAM, disco, rede e temperatura, com histórico e alertas |
| **[Scrutiny](https://github.com/AnalogJ/scrutiny)** | 8081 | "Os discos estão a morrer?" Saúde S.M.A.R.T. de cada disco ao longo do tempo |
| **[Uptime Kuma](https://github.com/louislam/uptime-kuma)** | 3002 | "Algum serviço foi abaixo?" Verifica cada serviço a cada 60 s e avisa |

Os três estão no contentor `media`, em [`/opt/stack/monitor`](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/monitor/docker-compose.yml). O Beszel e o Scrutiny precisam também de um pequeno **agente no host**, que é quem vê o hardware real.

```bash
cd /opt/stack/monitor && docker-compose up -d
```

## 19.1 Beszel

1. Abre `http://10.10.20.120:8090` e cria a conta.
2. **Add System**: nome `pve`, host `10.10.20.100`, porta `45876`. Copia a **chave pública**.
3. No host, instala o agente:

```bash
cd /tmp
curl -fsSL -o ba.tgz https://github.com/henrygd/beszel/releases/latest/download/beszel-agent_linux_amd64.tar.gz
tar xzf ba.tgz && install -m 755 beszel-agent /usr/local/bin/
useradd -r -s /usr/sbin/nologin -G disk beszel
mkdir -p /etc/beszel
cat > /etc/beszel/agent.env <<'ENV'
KEY="ssh-ed25519 AAAA...   (a chave do passo 2)"
LISTEN=10.10.20.100:45876
ENV
cat > /etc/systemd/system/beszel-agent.service <<'UNIT'
[Unit]
Description=Beszel agent
After=network-online.target
[Service]
User=beszel
EnvironmentFile=/etc/beszel/agent.env
ExecStart=/usr/local/bin/beszel-agent
Restart=on-failure
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload && systemctl enable --now beszel-agent
```

O agente só escuta na rede interna (`10.10.20.100`), não no Wi-Fi de casa.

**Alertas:** em cada sistema → sino. Por exemplo CPU acima de 90 % durante 10 min, disco acima de 85 %, temperatura acima de 80 °C. Saem por email, ntfy ou Telegram (*Settings → Notifications*).

## 19.2 Scrutiny

No host, o coletor:

```bash
curl -fsSL -o /usr/local/bin/scrutiny-collector-metrics \
  https://github.com/AnalogJ/scrutiny/releases/latest/download/scrutiny-collector-metrics-linux-amd64
chmod +x /usr/local/bin/scrutiny-collector-metrics
mkdir -p /etc/scrutiny
cat > /etc/scrutiny/collector.yaml <<'YAML'
version: 1
host:
  id: pve
api:
  endpoint: http://10.10.20.120:8081
YAML
```

Corre a cada 6 horas:

```ini
# /etc/systemd/system/scrutiny-collector.service
[Service]
Type=oneshot
ExecStart=/usr/local/bin/scrutiny-collector-metrics run --config /etc/scrutiny/collector.yaml

# /etc/systemd/system/scrutiny-collector.timer
[Timer]
OnBootSec=5min
OnUnitActiveSec=6h
[Install]
WantedBy=timers.target
```

```bash
systemctl daemon-reload && systemctl enable --now scrutiny-collector.timer
systemctl start scrutiny-collector     # primeira recolha já
```

**Ler o Scrutiny:** os atributos que mais contam num HDD são **Reallocated Sectors (5)**, **Current Pending Sectors (197)** e **Offline Uncorrectable (198)**. Se algum começar a subir, compra um disco de substituição. Os discos deste servidor têm 20 000 a 68 000 horas: **vê o Scrutiny uma vez por mês**. Em *Settings* podes usar os limites "Scrutiny" (mais sensíveis, baseados nas estatísticas da Backblaze).

## 19.3 Uptime Kuma

Tem monitores HTTP para todos os serviços (homepage, painel da GPU, media, fotos, IA, casa, ferramentas, Proxmox, PBS e Dispatch) e uma página de estado pública, `http://10.10.20.120:3002/status/homelab`, agrupada por Media, Downloads, IA, Sistema e Casa.

- **Open WebUI**, **ComfyUI**, **Fooocus** e **Tabby** aparecem em baixo quando a respetiva VM está desligada. É normal: só corre uma de cada vez. O resumo do painel da GPU e o widget do telemóvel ignoram o Open WebUI, o ComfyUI e o Fooocus quando a VM deles está desligada.
- **Notificações:** *Settings → Notifications → Setup Notification* (por exemplo Telegram: cria um bot com o @BotFather e cola o token e o chat ID). Depois ativa-a em cada monitor, ou marca *Apply on all existing monitors*.
- Endpoints usados: `/health` no Jellyfin, `/api/server/ping` no Immich, `/ping` no Sonarr, Radarr e Prowlarr, `/healthz` no SearXNG. O Tabby aceita 401 (pede login). Os outros usam a página principal.

## 19.4 Onde aparecem

- **Homepage:** o widget do Beszel (CPU, RAM, disco, temperatura) e o do Uptime Kuma (quantos estão em cima e em baixo).
- **Telemóvel:** o widget **Homelab · estado** junta os dois ([capítulo 4](04-acesso.html)).
