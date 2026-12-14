---
title: 11. Discos e RAID (ZFS)
nav_order: 12
---

# 11. Discos e redundância com ZFS

Os 4 HDDs de 2 TB guardam os dados dos serviços (filmes e séries do Jellyfin, fotos do Immich, *downloads*). Em vez de RAID "de hardware" ou `mdadm`, o Proxmox traz **ZFS**, que junta RAID, sistema de ficheiros e verificação de integridade:

- **Checksums em tudo:** se um disco devolver dados corrompidos, o ZFS deteta-o e corrige a partir da redundância.
- **Snapshots** instantâneos (por exemplo, antes de reorganizar a biblioteca).
- **Compressão** transparente (`lz4`) e *datasets* separados por serviço, com quotas próprias.

## 11.1 Que layout escolher

Com 4 discos de 2 TB:

| Layout | Espaço útil | Discos que podem avariar | Velocidade | Para quem |
|--------|------------|--------------------------|------------|-----------|
| RAIDZ1 (≈ RAID 5) | ~5,4 TB | 1 qualquer | Boa a ler, razoável a escrever | Discos novos: máximo de espaço com proteção |
| **RAIDZ2** (≈ RAID 6) | ~3,4 TB | 2 quaisquer | Igual a RAIDZ1 | **Escolhido aqui:** discos velhos ou de lotes iguais |
| **Mirrors** (≈ RAID 10) | ~3,6 TB | 1 por par | A melhor (bom para VMs) | Se fosse para discos de VMs ou bases de dados |
| Sem redundância (stripe) | ~7,2 TB | Nenhum | Máxima | Nunca para fotos |

**Porquê RAIDZ2 neste servidor:** dois dos discos têm ~68 000 horas ligados (quase 8 anos) e os outros dois ~20 000. Discos velhos tendem a avariar em sequência, e a reconstrução de um disco põe stress nos restantes. Com RAIDZ2 o pool aguenta dois discos mortos ao mesmo tempo. Com discos novos, RAIDZ1 dá mais espaço com risco aceitável.

> **RAID não é backup.** Protege contra um disco avariado, não contra apagares uma pasta, *ransomware* ou um raio. As fotos do Immich precisam de uma cópia fora do servidor (11.6).

## 11.2 Verificar os discos antes

```bash
lsblk -d -o NAME,SIZE,MODEL,SERIAL
for d in /dev/sd?; do echo "== $d"; smartctl -H -A $d | grep -E "result|Power_On_Hours|Reallocated_Sector|Current_Pending|Offline_Uncorrectable"; done
```

- `PASSED` e os três contadores de setores a **0**: disco saudável.
- Setores realocados ou pendentes acima de 0: o disco está a degradar-se. Usa RAIDZ2 ou substitui-o.
- `Power_On_Hours` acima de ~40 000 (4,5 anos ligados): está na reta final da vida.

Identifica os discos pelo **ID** (não por `sdX`, que pode mudar entre arranques):

```bash
ls -l /dev/disk/by-id/ | grep -v part | grep -E "ata-|wwn-"
```

## 11.3 Criar o pool

> **Isto apaga tudo o que está nos 4 discos.** Confirma os IDs. O SSD de sistema e o SSD de 250 GB **não** entram.

```bash
zpool create -o ashift=12 \
  -O compression=lz4 -O atime=off -O xattr=sa -O acltype=posixacl \
  tank raidz2 \
  /dev/disk/by-id/ata-DISCO1 /dev/disk/by-id/ata-DISCO2 \
  /dev/disk/by-id/ata-DISCO3 /dev/disk/by-id/ata-DISCO4
zpool status tank
```

*Datasets* por tipo de dado:

```bash
zfs create -o recordsize=1M tank/data          # media + torrents no MESMO dataset (hardlinks)
mkdir -p /tank/data/media/{movies,tv,music} /tank/data/torrents/{movies,tv,music}
zfs create tank/photos                         # Immich
zfs create tank/backups                        # backups das VMs e configs
chown -R 101000:101000 /tank/data /tank/photos   # uid 1000 dentro de um LXC sem privilégios
```

Junta-o ao Proxmox (para backups e discos de VMs, se precisares):

```bash
pvesm add zfspool tank --pool tank --content images,rootdir
```

> **Porquê `media` e `torrents` no mesmo dataset:** o Sonarr e o Radarr "importam" um episódio acabado de descarregar criando um *hardlink* (o mesmo ficheiro com dois nomes, sem ocupar espaço a dobrar), e assim o torrent continua a partilhar. Os *hardlinks* só funcionam dentro do mesmo sistema de ficheiros, e cada dataset ZFS é um sistema de ficheiros separado.

## 11.4 Limitar a RAM do ZFS

O ZFS usa RAM livre como cache (ARC), até metade da RAM por defeito. Com 32 GB e uma VM de IA de 20 a 24 GB, isso tira memória às VMs. Limita-o a 2 GB:

```bash
echo "options zfs zfs_arc_max=2147483648" > /etc/modprobe.d/zfs.conf
update-initramfs -u -k all
echo 2147483648 > /sys/module/zfs/parameters/zfs_arc_max   # aplica já, sem reiniciar
```

## 11.5 Manutenção automática

O Proxmox já agenda um **scrub** mensal (lê tudo e corrige erros silenciosos). Confirma:

```bash
cat /etc/cron.d/zfsutils-linux
```

Para receberes um email se um disco falhar, configura as notificações em **Datacenter → Notifications** no Proxmox (o `zed` usa-as).

Ver o estado a qualquer momento:

```bash
zpool status -x        # "all pools are healthy"
zfs list -o name,used,avail,compressratio
```

### Trocar um disco avariado

```bash
zpool status tank                       # mostra qual está FAULTED / UNAVAIL
zpool replace tank <id-antigo> /dev/disk/by-id/ata-NOVO
zpool status tank                       # acompanha o resilver
```

## 11.6 Snapshots e backups

> Os backups automáticos das VMs e contentores estão no [capítulo 17](17-backups-pbs.html).

Snapshots automáticos (horários, diários e mensais) com o `zfs-auto-snapshot`:

```bash
apt install zfs-auto-snapshot
```

Uma pasta apagada por engano recupera-se a partir de `/tank/photos/.zfs/snapshot/<data>/`.

Para as **fotos** (insubstituíveis), segue a regra **3-2-1**: 3 cópias, em 2 tipos de suporte, 1 fora de casa. Opções:

- Um disco externo USB ligado uma vez por mês: `zfs send | zfs receive`, ou `rsync`.
- Um serviço na nuvem com cifra do teu lado: **restic** ou **Kopia** para Backblaze B2 ou Hetzner Storage Box (~1 €/mês para algumas centenas de GB).

Filmes e séries podem voltar a ser obtidos, por isso normalmente não precisam de backup externo.
