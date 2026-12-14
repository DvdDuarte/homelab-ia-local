---
title: 15. Monitorização (Beszel e Scrutiny)
nav_order: 16
---

# 15. Monitorização: Beszel e Scrutiny

| Serviço | Porta | O que mostra |
|---------|-------|--------------|
| **[Beszel](https://beszel.dev)** | 8090 | CPU, RAM, disco, rede e temperatura do host, com histórico e alertas |
| **[Scrutiny](https://github.com/AnalogJ/scrutiny)** | 8081 | Saúde S.M.A.R.T. de cada disco ao longo do tempo, com os limites de avaria reais (dados da Backblaze) |

Os dois seguem o mesmo modelo: o **painel** corre em Docker no contentor `media`, e um pequeno **agente** corre no host Proxmox, que é quem vê o hardware (CPU real, sensores e discos físicos).

## 15.1 Painéis (contentor `media`)

`/opt/stack/monitor/docker-compose.yml`:

```yaml
services:
  beszel:
    image: henrygd/beszel:0.21.2
    container_name: beszel
    restart: unless-stopped
    ports: ["8090:8090"]
    volumes:
      - ./beszel_data:/beszel_data
  scrutiny:
    image: ghcr.io/analogj/scrutiny:v0.10.0-web
    container_name: scrutiny
    restart: unless-stopped
    ports: ["8081:8080"]
    environment:
      - SCRUTINY_WEB_INFLUXDB_HOST=scrutiny-influx
    volumes:
      - ./scrutiny/config:/opt/scrutiny/config
    depends_on: [scrutiny-influx]
  scrutiny-influx:
    image: influxdb:2.7
    container_name: scrutiny-influx
    restart: unless-stopped
    volumes:
      - ./scrutiny/influxdb:/var/lib/influxdb2
```

```bash
cd /opt/stack/monitor && docker-compose up -d
```

## 15.2 Agente do Beszel (host)

1. Abre `http://10.10.20.120:8090` e cria a conta.
2. **Add System**: nome `pve`, host `10.10.20.100`, porta `45876`. Copia a **chave pública** que aparece.
3. No host:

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

O agente só escuta na rede interna (`10.10.20.100`), por isso não fica exposto ao Wi-Fi de casa.

**Alertas:** em cada sistema → sino → por exemplo CPU acima de 90 % durante 10 min, disco acima de 85 %, temperatura acima de 80 °C. As notificações saem por email ou por ntfy/Telegram (Settings → Notifications).

## 15.3 Coletor do Scrutiny (host)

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

Corre a cada 6 horas com um *timer* do systemd:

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

## 15.4 Ler o Scrutiny

- **Passed / Failed** por disco, e o histórico de cada atributo.
- Os atributos que mais contam num HDD: **Reallocated Sectors (5)**, **Current Pending Sectors (197)** e **Offline Uncorrectable (198)**. Se algum começar a subir, compra um disco de substituição: com RAIDZ2 tens margem, mas não é infinita.
- Em **Settings** podes mudar a origem dos limites para "Scrutiny" (mais sensível, baseada nas estatísticas da Backblaze) e ligar notificações.
- Os discos deste servidor têm 20 000 a 68 000 horas: **vê o Scrutiny uma vez por mês**.

## 15.5 Uptime Kuma: avisos quando algo vai abaixo

O [Uptime Kuma](https://github.com/louislam/uptime-kuma) verifica cada serviço a cada 60 segundos e avisa (Telegram, Discord, email, ntfy...) quando um deixa de responder. Tem também páginas de estado públicas.

Está no mesmo compose (`/opt/stack/monitor`), na porta **3002**:

```yaml
  uptime-kuma:
    image: louislam/uptime-kuma:2
    container_name: uptime-kuma
    restart: unless-stopped
    ports: ["3002:3001"]
    volumes:
      - ./uptime-kuma:/app/data
```

Já tem monitores HTTP para todos os serviços: homepage, painel da GPU, Jellyfin, Immich, a suite arr, SearXNG, Beszel, Scrutiny, os extras, O Dispatch, Proxmox, Open WebUI e ComfyUI.

- O **Open WebUI** e o **ComfyUI** aparecem em baixo quando a respetiva VM está desligada. É normal, porque só corre uma de cada vez. Se os avisos incomodarem, pausa esses dois monitores ou tira-lhes a notificação.
- **Ligar notificações:** *Settings → Notifications → Setup Notification* (por exemplo Telegram: crias um bot com o @BotFather e colas o token e o chat ID). Depois ativa-a em cada monitor, ou marca *Apply on all existing monitors*.
- Endpoints usados: `/health` no Jellyfin, `/api/server/ping` no Immich, `/ping` no Sonarr, Radarr e Prowlarr, `/healthz` no SearXNG. Os outros usam a página principal.

## 15.6 Na homepage

- **Beszel:** o widget mostra CPU, RAM, disco e **temperatura** do host (`fields: ["cpu", "memory", "disk", "temp"]`).
- **Uptime Kuma:** o widget lê a página de estado `homelab` (`http://10.10.20.120:3002/status/homelab`), que agrupa os monitores por Media, Downloads, IA, Sistema e Casa. Mostra quantos estão em cima e em baixo, e o uptime.
