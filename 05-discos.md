---
title: 5. Discos (ZFS)
nav_order: 6
---

# 5. Discos e redundância com ZFS

Os 4 HDDs de 2 TB guardam os dados dos serviços: filmes e séries, fotos, *downloads* e backups. Em vez de RAID "de hardware" ou `mdadm`, o Proxmox traz **ZFS**, que junta RAID, sistema de ficheiros e verificação de integridade:

- **Checksums em tudo:** se um disco devolver dados corrompidos, o ZFS deteta-o e corrige a partir da redundância.
- **Snapshots** instantâneos.
- **Compressão** transparente e *datasets* separados por tipo de dado.

## 5.1 Que layout escolher

Com 4 discos de 2 TB:

| Layout | Espaço útil | Discos que podem avariar | Para quem |
|--------|------------|--------------------------|-----------|
| RAIDZ1 (≈ RAID 5) | ~5,4 TB | 1 qualquer | Discos novos: máximo de espaço com proteção |
| **RAIDZ2** (≈ RAID 6) | ~3,4 TB | 2 quaisquer | **Escolhido aqui:** discos velhos |
| Mirrors (≈ RAID 10) | ~3,6 TB | 1 por par | Discos de VMs ou bases de dados (mais rápido) |
| Stripe | ~7,2 TB | Nenhum | Nunca para fotos |

**Porquê RAIDZ2:** dois dos discos têm ~68 000 horas ligados (quase 8 anos) e os outros dois ~20 000. Discos velhos tendem a avariar em sequência, e reconstruir um disco põe stress nos outros. Com RAIDZ2 o pool aguenta dois discos mortos ao mesmo tempo.

> **RAID não é backup.** Protege contra um disco avariado, não contra apagares uma pasta, *ransomware* ou um raio. Ver o [capítulo 6](06-backups.html).

## 5.2 Verificar os discos antes

```bash
lsblk -d -o NAME,SIZE,MODEL,SERIAL
for d in /dev/sd?; do echo "== $d"; smartctl -H -A $d | grep -E "result|Power_On_Hours|Reallocated_Sector|Current_Pending|Offline_Uncorrectable"; done
```

- `PASSED` e os três contadores de setores a **0**: disco saudável.
- Setores realocados ou pendentes acima de 0: o disco está a degradar-se.
- `Power_On_Hours` acima de ~40 000: está na reta final da vida.

Identifica os discos pelo **ID**, não por `sdX` (que pode mudar entre arranques):

```bash
ls -l /dev/disk/by-id/ | grep -v part | grep -E "ata-|wwn-"
```

## 5.3 Criar o pool

> **Isto apaga tudo o que está nos 4 discos.** Confirma os IDs. Os SSDs não entram.

```bash
zpool create -o ashift=12 \
  -O compression=lz4 -O atime=off -O xattr=sa -O acltype=posixacl \
  tank raidz2 \
  /dev/disk/by-id/ata-DISCO1 /dev/disk/by-id/ata-DISCO2 \
  /dev/disk/by-id/ata-DISCO3 /dev/disk/by-id/ata-DISCO4
zpool status tank
```

Um *dataset* por tipo de dado:

```bash
zfs create -o recordsize=1M tank/data          # media + torrents no MESMO dataset (hardlinks)
mkdir -p /tank/data/media/{movies,tv,music} /tank/data/torrents/{movies,tv,music}
zfs create tank/photos                         # Immich
zfs create tank/backups                        # backups (o PBS usa tank/backups/pbs)
chown -R 101000:101000 /tank/data /tank/photos # uid 1000 dentro de um contentor sem privilégios
pvesm add zfspool tank --pool tank --content images,rootdir
```

> **Porquê `media` e `torrents` no mesmo dataset:** o Sonarr e o Radarr "importam" um episódio criando um *hardlink* (o mesmo ficheiro com dois nomes, sem ocupar espaço a dobrar), e assim o torrent continua a partilhar. Os *hardlinks* só funcionam dentro do mesmo sistema de ficheiros, e cada dataset é um sistema de ficheiros separado.

## 5.4 Limitar a RAM do ZFS

O ZFS usa RAM livre como cache (ARC), até metade da RAM por defeito. Com 32 GB isso tira memória às VMs. Limita-o a 2 GB:

```bash
echo "options zfs zfs_arc_max=2147483648" > /etc/modprobe.d/zfs.conf
update-initramfs -u -k all
echo 2147483648 > /sys/module/zfs/parameters/zfs_arc_max   # aplica já
```

## 5.5 Manutenção

O Proxmox já agenda um **scrub** mensal, que lê tudo e corrige erros silenciosos (`cat /etc/cron.d/zfsutils-linux`). Para receberes um email se um disco falhar, configura **Datacenter → Notifications** no Proxmox. A saúde de cada disco ao longo do tempo está no Scrutiny ([capítulo 19](19-monitorizacao.html)).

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

### Snapshots automáticos

```bash
apt install zfs-auto-snapshot
```

Uma pasta apagada por engano recupera-se a partir de `/tank/photos/.zfs/snapshot/<data>/`.

## 5.6 Desligar o servidor em segurança

Na consola do host (ou por SSH), usa sempre o script [`desligar-seguro`](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/host/desligar-seguro) em vez de carregar no botão ou tirar a ficha:

```bash
desligar-seguro        # desliga (pede confirmação)
desligar-seguro -r     # reinicia
desligar-seguro -t     # teste: mostra o que faria, sem parar nada
```

O que faz, por ordem:

1. **Verifica o pool:** se houver um *scrub* ou *resilver* a decorrer, não desliga (usa `-f` para forçar).
2. **Espera** que termine um backup em curso.
3. **Desliga as VMs e os contentores** um a um, com até 3 minutos cada antes de forçar: primeiro as VMs da GPU, depois o contentor `media` (o que mais escreve no pool), o `dispatch` e, no fim, o PBS.
4. **Grava** tudo o que está em memória (`sync` e `zpool sync`).
5. **Estaciona os HDDs** (`hdparm -y`): as cabeças recolhem e os motores param antes de faltar a corrente.
6. Desliga ou reinicia (`systemctl poweroff` / `reboot`).

Instalar:

```bash
cp ferramentas/host/desligar-seguro /usr/local/bin/ && chmod 755 /usr/local/bin/desligar-seguro
ln -sf /usr/local/bin/desligar-seguro /root/desligar-seguro.sh
```

Fica registado no *journal* (`journalctl -t desligar-seguro`). Para voltar a ligar, carrega no botão do PC: as VMs e contentores com `onboot 1` arrancam sozinhos.
