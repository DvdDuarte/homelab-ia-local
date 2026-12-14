---
title: 17. Backups (Proxmox Backup Server)
nav_order: 18
---

# 17. Backups com o Proxmox Backup Server

O [Proxmox Backup Server](https://pbs.proxmox.com) (PBS) faz cópias **incrementais e deduplicadas** das VMs e dos contentores. Depois da primeira cópia, cada backup só envia os blocos que mudaram. Sete dias de backups de uma VM de 150 GB ocupam pouco mais do que um.

| | |
|---|---|
| Onde corre | CT 130 `pbs`, `10.10.20.130`, Debian 13, 1,5 GB RAM |
| Interface | `https://10.10.20.130:8007` (utilizador `admin`, realm *Proxmox Backup authentication server*; criado com `proxmox-backup-manager user create admin@pbs --password ...` e `acl update / Admin --auth-id admin@pbs`) |
| Datastore | `tank` → `/datastore` = `tank/backups/pbs` no pool RAIDZ2 (zstd, recordsize 1M) |
| No Proxmox | armazenamento `pbs` (Datacenter → Storage) |

> O PBS guarda os backups **no mesmo servidor**. Isto protege contra erros (apagaste uma VM, uma atualização estragou um contentor), não contra perder o servidor. Para isso vê 17.5.

## 17.1 Instalar (contentor)

```bash
zfs create -o recordsize=1M -o compression=zstd tank/backups/pbs
chown 100034:100034 /tank/backups/pbs       # utilizador "backup" (34) do contentor não privilegiado

pct create 130 local:vztmpl/debian-13-standard_13.6-1_amd64.tar.zst \
  --hostname pbs --unprivileged 1 --features nesting=1 --cores 2 --memory 1536 --swap 512 \
  --rootfs local-lvm:8 --net0 name=eth0,bridge=vmbr0,ip=10.10.20.130/24,gw=10.10.20.100 \
  --nameserver 1.1.1.1 --mp0 /tank/backups/pbs,mp=/datastore,backup=0 --onboot 1 --start 1

pct push 130 /usr/share/keyrings/proxmox-archive-keyring.gpg /usr/share/keyrings/proxmox-archive-keyring.gpg
pct exec 130 -- bash -c 'cat > /etc/apt/sources.list.d/pbs.sources <<EOT
Types: deb
URIs: http://download.proxmox.com/debian/pbs
Suites: trixie
Components: pbs-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
EOT
apt update && apt install -y proxmox-backup-server'
```

## 17.2 Datastore, retenção e manutenção (dentro do CT 130)

```bash
proxmox-backup-manager datastore create tank /datastore --gc-schedule "sat 03:30"
proxmox-backup-manager prune-job create diario --store tank --schedule "05:00" \
  --keep-daily 7 --keep-weekly 4 --keep-monthly 3
proxmox-backup-manager verify-job create semanal --store tank --schedule "sun 06:00" \
  --ignore-verified true --outdated-after 30
```

- **Prune (05:00):** guarda 7 diários, 4 semanais e 3 mensais. Assim consegues voltar até ~3 meses atrás.
- **Garbage collection (sábado):** liberta o espaço dos blocos que o prune deixou de usar.
- **Verify (domingo):** relê os backups e confirma que não estão corrompidos.

## 17.3 Ligar o Proxmox ao PBS

Um utilizador e um token só com permissão para fazer backups (`DatastoreBackup`): não podem apagar backups antigos, o que ajuda contra ransomware.

```bash
# no CT 130
proxmox-backup-manager user create pve@pbs
proxmox-backup-manager user generate-token pve@pbs backup      # guarda o "value"
proxmox-backup-manager acl update /datastore/tank DatastoreBackup --auth-id 'pve@pbs!backup'
proxmox-backup-manager cert info | grep Fingerprint

# no host
pvesm add pbs pbs --server 10.10.20.130 --datastore tank \
  --username 'pve@pbs!backup' --password '<value do token>' \
  --fingerprint '<fingerprint>' --content backup
```

## 17.4 O que é copiado e quando

Datacenter → **Backup** → tarefa `diario`, todos os dias às **02:30**, modo *snapshot* (as VMs não param):

| | Incluído |
|---|---|
| VM 100 ComfyUI, VM 101 LLM | sim (disco completo, com modelos) |
| CT 120 media | sim: sistema, Docker e **configurações** de todos os serviços (`/opt/stack`) |
| CT 130 pbs | sim (só o sistema; o datastore fica de fora) |
| CT 102 dispatch | não (gerido à parte) |
| `/tank/data` e `/tank/photos` | **não**: os pontos de montagem têm `backup=0`. Filmes e séries voltam a descarregar-se; as fotos precisam de cópia externa (17.5) |

**Restaurar:** na interface do Proxmox → armazenamento `pbs` → escolhe o backup → *Restore*. Também podes restaurar **ficheiros soltos** de um contentor (*File Restore*), por exemplo só o `docker-compose.yml` ou a configuração do Sonarr de ontem.

Backup manual:

```bash
vzdump 120 --storage pbs --mode snapshot
```

## 17.5 E fora de casa?

A regra 3-2-1: **3** cópias, em **2** suportes diferentes, **1** fora de casa. Para as fotos e os backups mais importantes:

- **Outro PBS** (por exemplo em casa de um familiar) com *Sync Job*, que puxa os backups pela VPN.
- **Kopia ou restic** para um serviço de armazenamento (Backblaze B2, Hetzner Storage Box), cifrado no servidor antes de sair.
