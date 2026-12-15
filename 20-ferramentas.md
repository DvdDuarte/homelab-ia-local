---
title: 20. Ferramentas
nav_order: 21
---

# 20. Ferramentas: utilitários, PDFs e documentação da rede

| Serviço | Endereço | Para quê |
|---------|----------|----------|
| **IT-Tools** | `http://10.10.20.120:8082` | ~80 utilitários: passwords, UUIDs, subredes, JSON↔YAML, JWT, hashes, cron, QR codes |
| **CyberChef** | `http://10.10.20.120:8083` | "Receitas" que encadeiam operações: Base64, compressão, cifras, extrair IPs… |
| **Stirling-PDF** | `http://10.10.20.120:8086` | Juntar, dividir, comprimir, OCR, assinar e converter PDFs |
| **NetBox** | `http://10.10.20.120:8088` | Documentar a rede: VLANs, IPs, equipamentos e cabos |

O que colas nestas ferramentas não sai da tua rede.

## 20.1 IT-Tools e CyberChef

[`/opt/stack/tools/docker-compose.yml`](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/tools/docker-compose.yml):

```yaml
services:
  it-tools:
    image: ghcr.io/corentinth/it-tools:latest
    container_name: it-tools
    restart: unless-stopped
    ports: ["8082:80"]
  cyberchef:
    image: ghcr.io/gchq/cyberchef:latest
    container_name: cyberchef
    restart: unless-stopped
    ports: ["8083:8080"]   # a imagem do CyberChef escuta na 8080, não na 80
```

## 20.2 Stirling-PDF

Em `/opt/stack/apps`. Sem login, interface em português, tudo processado no servidor. Útil também para fazer OCR a PDFs digitalizados antes de os dar ao RAG ([capítulo 11](11-chat-pesquisa.html)).

## 20.3 NetBox

Instalado a partir do repositório oficial `netbox-docker` (ramo `release`) em `/opt/stack/netbox`. Utilizador `admin`, password no `credenciais-servicos.txt`.

- As passwords da base de dados, do Redis e a `SECRET_KEY` em `env/*.env` foram trocadas por valores aleatórios (as do repositório são públicas).
- [`docker-compose.override.yml`](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/netbox-override.yml): porta `8088:8080`, `start_period` de 300 s (o primeiro arranque demora) e o administrador criado automaticamente.

Por onde começar: *Organization → Sites* (Casa) → *IPAM → VLANs* (10, 20, 60…) → *IPAM → Prefixes* (`10.10.20.0/24`…) → *IP Addresses* (`.100` Proxmox, `.120` media…). A tabela de máquinas do [capítulo 1](01-visao-geral.html) é um bom ponto de partida.
