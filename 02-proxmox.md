---
title: 2. Proxmox
nav_order: 3
---

# 2. Preparar o host Proxmox

Tudo neste capítulo corre no **host** (Shell do nó na interface web, ou SSH como `root`). O objetivo é deixar a RTX 3060 pronta para ser entregue às VMs.

## 2.1 BIOS (ASUS PRIME Z270-A)

Sem isto não há VMs nem passthrough. Uma BIOS reposta ou uma motherboard nova vêm com tudo desligado.

`Del` no arranque → `F7` (Advanced Mode):

| Menu | Opção | Valor |
|------|-------|-------|
| Advanced → CPU Configuration | Intel Virtualization Technology | **Enabled** (VT-x) |
| Advanced → System Agent (SA) Configuration | VT-d | **Enabled** |
| Advanced → System Agent → Graphics Configuration | Primary Display | **IGFX** |

`F10` para gravar. Liga o monitor à saída de vídeo **da motherboard**: a RTX 3060 fica para as VMs.

Confirmar no Linux:

```bash
grep -c vmx /proc/cpuinfo           # > 0 → VT-x ativo
ls /sys/kernel/iommu_groups | wc -l  # > 0 → VT-d/IOMMU ativo
```

> O `dmesg` pode dizer "DMAR: IOMMU enabled" só por causa do parâmetro do kernel. A prova real é existirem grupos em `/sys/kernel/iommu_groups`.

## 2.2 IOMMU no kernel

Em `/etc/default/grub`:

```bash
GRUB_CMDLINE_LINUX_DEFAULT="quiet intel_iommu=on iommu=pt"
```

```bash
update-grub
```

## 2.3 Reservar a GPU para as VMs (vfio-pci)

Descobre o endereço e os IDs da placa:

```bash
lspci -nn | grep -i nvidia
# 02:00.0 VGA ... [10de:2504]
# 02:00.1 Audio ... [10de:228e]
```

> O endereço (`02:00` ou `03:00`) muda se mudares de motherboard ou de slot. As VMs têm de apontar para o endereço atual.

```bash
cat > /etc/modprobe.d/vfio.conf <<'EOF'
options vfio-pci ids=10de:2504,10de:228e disable_vga=1
softdep nouveau pre: vfio-pci
softdep nvidiafb pre: vfio-pci
softdep snd_hda_intel pre: vfio-pci
EOF

cat > /etc/modprobe.d/blacklist-nvidia-host.conf <<'EOF'
blacklist nouveau
blacklist nvidiafb
blacklist nvidia
blacklist nvidia_drm
blacklist nvidia_modeset
EOF

printf "vfio\nvfio_iommu_type1\nvfio_pci\n" >> /etc/initramfs-tools/modules
update-initramfs -u -k all
reboot
```

Depois do reboot:

```bash
lspci -nnk -s 02:00 | grep "in use"   # as duas linhas: vfio-pci
for g in /sys/kernel/iommu_groups/*; do ls $g/devices | grep -q 02:00 && echo "$g: $(ls $g/devices)"; done
```

No grupo IOMMU da GPU só podem estar a GPU, o áudio da GPU e as pontes PCIe (`00:01.x`). Se aparecer outro dispositivo (USB, SATA…), muda a placa de slot.

## 2.4 Imagem cloud do Ubuntu para as VMs

Em vez de instalar o Ubuntu à mão pela ISO, as VMs são criadas a partir da **imagem cloud**, com o cloud-init a definir utilizador, chave SSH e IP:

```bash
mkdir -p /var/lib/vz/template/cloud
curl -Lo /var/lib/vz/template/cloud/ubuntu-26.04-cloudimg.img \
  https://cloud-images.ubuntu.com/releases/resolute/release/ubuntu-26.04-server-cloudimg-amd64.img
```

Opções comuns às duas VMs de IA (detalhe nos capítulos [8](08-imagens.html) e [10](10-llm.html)):

| Opção | Porquê |
|-------|--------|
| `machine q35` + `bios ovmf` | PCIe nativo e UEFI, que as GPUs NVIDIA modernas precisam para passthrough |
| `efidisk0 ... pre-enrolled-keys=0` | Secure Boot desligado, para o driver NVIDIA carregar sem assinar módulos |
| `cpu host` | A VM usa as instruções reais do i5 (AVX2) |
| `balloon 0` | Com passthrough, a RAM da VM tem de estar toda reservada |
| `hostpci0 0000:02:00,pcie=1` | Passa as duas funções da placa (`.0` vídeo e `.1` áudio) de uma vez |

As VMs ficam **sem password**: só entram com a chave SSH de `--sshkeys`. Para teres também login na consola do Proxmox:

```powershell
ssh -t <utilizador>@<ip-da-vm> sudo passwd <utilizador>
```

> As VMs geram uma chave de anfitrião nova quando arrancam com cloud-init. Se o SSH disser "REMOTE HOST IDENTIFICATION HAS CHANGED", confirma a chave a partir do host (`ssh-keyscan <ip>`) antes de a aceitar, e depois `ssh-keygen -R <ip>` no PC.

## 2.5 Contentores LXC

Os serviços correm em contentores LXC (Debian 13), que partilham o kernel do host e gastam muito menos RAM do que uma VM:

```bash
pveam update && pveam download local debian-13-standard_13.6-1_amd64.tar.zst
```

Os contentores são **sem privilégios** (`--unprivileged 1`): o utilizador `1000` dentro do contentor é o `101000` no host. Por isso as pastas do pool partilhadas com eles pertencem a `101000`. Os detalhes do contentor de serviços estão no [capítulo 14](14-contentor-servicos.html), e os do PBS no [capítulo 6](06-backups.html).
