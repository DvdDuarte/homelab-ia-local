---
title: 16. Fotos (Immich)
nav_order: 17
---

# 16. Fotos: Immich

O [Immich](https://immich.app) é um "Google Fotos" próprio: faz backup automático das fotos e vídeos do telemóvel, organiza-os por data e local, reconhece caras e pesquisa por descrição ("praia ao pôr do sol").

| | |
|---|---|
| Endereço | `http://10.10.20.120:2283` |
| Pasta | `/opt/stack/immich` ([docker-compose.yml](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/immich/docker-compose.yml)) |
| Fotos | `/data/photos/immich` = dataset `tank/photos` no pool RAIDZ2 |
| Base de dados | `/opt/stack/immich/postgres`, no SSD |

## 16.1 Instalar

Usa o `docker-compose.yml` oficial da [última versão](https://github.com/immich-app/immich/releases/latest), com estas mudanças no `.env`:

```bash
UPLOAD_LOCATION=/data/photos/immich
DB_DATA_LOCATION=/opt/stack/immich/postgres
DB_PASSWORD=<aleatória>
```

E ativa a aceleração da GPU Intel (descomenta os blocos `extends` no compose):

- `immich-server` → `hwaccel.transcoding.yml`, serviço `quicksync`
- `immich-machine-learning` → `hwaccel.ml.yml`, serviço `openvino`, e a imagem com o sufixo `-openvino`

```bash
cd /opt/stack/immich && docker-compose up -d
```

## 16.2 Usar

1. Abre `http://10.10.20.120:2283` e cria a conta de administrador.
2. No telemóvel instala a app **Immich**, servidor `http://10.10.20.120:2283`, e ativa o **backup automático**.
3. **Administração → Trabalhos:** o reconhecimento facial e a pesquisa inteligente correm na GPU Intel.

## 16.3 Proteger as fotos

As fotos são o único dado **insubstituível** do servidor. O RAIDZ2 protege contra discos avariados e os snapshots ZFS contra apagar por engano ([capítulo 5](05-discos.html)), mas o backup diário do PBS **não** inclui as fotos. Faz uma cópia fora de casa ([capítulo 6.5](06-backups.html)).

Antes de atualizar o Immich, lê as notas da versão: às vezes pedem mudanças no compose.
