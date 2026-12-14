---
title: 2. Preparar o host Proxmox
nav_order: 3
---

# 2. Preparar o host Proxmox

Tudo o que está aqui corre no **host** (Shell do nó na interface web, ou SSH como `root`).

## 2.1 BIOS (ASUS PRIME Z270-A)

Sem isto não há VMs nem passthrough. Uma BIOS reposta ou uma motherboard nova vêm com tudo desligado.

`Del` no arranque → `F7` (Advanced Mode):

| Menu | Opção | Valor |
|------|-------|-------|
| Advanced → CPU Configuration | Intel Virtualization Technology | **Enabled** (VT-x) |
| Advanced → System Agent (SA) Configuration | VT-d | **Enabled** |
| Advanced → System Agent → Graphics Configuration | Primary Display | **IGFX** |

`F10` para gravar. Liga o monitor à saída de vídeo **da motherboard**: a RTX 3060 fica reservada para as VMs.

Confirmar no Linux:

```bash
grep -c vmx /proc/cpuinfo          # > 0  → VT-x ativo
ls /sys/kernel/iommu_groups | wc -l # > 0  → VT-d/IOMMU ativo
```

> `dmesg` pode dizer "DMAR: IOMMU enabled" só por causa do parâmetro do kernel. A prova real é existirem grupos em `/sys/kernel/iommu_groups`.

## 2.2 Kernel: IOMMU

Em `/etc/default/grub`:

```bash
GRUB_CMDLINE_LINUX_DEFAULT="quiet intel_iommu=on iommu=pt"
```

```bash
update-grub
```

## 2.3 Reservar a GPU para o vfio-pci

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

## 2.4 Rede do host: a armadilha do `nic0`

O Proxmox 9 "fixa" o nome da placa de rede (`nic0`) pelo endereço MAC, num ficheiro `.link`:

```bash
cat /usr/local/lib/systemd/network/50-pmx-nic0.link
```

Se mudares de motherboard, a MAC muda, a placa volta a chamar-se `enp0s31f6` e a bridge `vmbr0` fica **sem uplink**: o servidor desaparece da rede. Correção:

```bash
cp /etc/network/interfaces /etc/network/interfaces.bak
sed -i 's/\bnic0\b/enp0s31f6/g' /etc/network/interfaces
ifreload -a
```

(Alternativa: atualizar a `MACAddress=` no ficheiro `.link` e reiniciar.)

## 2.5 Internet por Wi-Fi USB (servidor sem cabo para o router)

Quando o servidor não tem cabo para o router, uma placa Wi-Fi USB faz de uplink e o host faz **NAT** para as VMs. A placa usada (Realtek **RTL8812AU**) funciona com o driver `rtw88_8812au` do kernel, mas **só a 2,4 GHz**: a 5 GHz a autenticação falha.

### Pacotes (se o servidor ainda não tiver internet)

Num PC com internet, descarrega os `.deb` e copia-os para o host:

```bash
# no host, para ver o que falta:
apt-get install --print-uris -qq wpasupplicant iw
# copia os .deb com scp e depois:
dpkg -i /root/*.deb
```

### Ligar ao Wi-Fi sem a password passar por ninguém

Na consola do host (pede a password e grava só o hash):

```bash
W=wlx0123456789ab   # nome da tua placa: ip -br link
wpa_passphrase "NOME_DA_REDE" > /etc/wpa_supplicant/wpa_supplicant-$W.conf
chmod 600 /etc/wpa_supplicant/wpa_supplicant-$W.conf
sed -i '/#psk=/d' /etc/wpa_supplicant/wpa_supplicant-$W.conf
# forçar 2,4 GHz
sed -i 's/^}/\tfreq_list=2412 2417 2422 2427 2432 2437 2442 2447 2452 2457 2462 2467 2472\n}/' /etc/wpa_supplicant/wpa_supplicant-$W.conf
systemctl enable --now wpa_supplicant@$W
```

### `/etc/network/interfaces`

```
auto lo
iface lo inet loopback

iface enp0s31f6 inet manual

# Wi-Fi USB = uplink para a internet
auto wlx0123456789ab
iface wlx0123456789ab inet dhcp
	post-up iw dev wlx0123456789ab set power_save off || true

# Bridge das VMs. O host é o gateway delas e faz NAT para o Wi-Fi.
auto vmbr0
iface vmbr0 inet static
	address 10.10.20.100/24
	bridge-ports enp0s31f6
	bridge-stp off
	bridge-fd 0
	post-up   echo 1 > /proc/sys/net/ipv4/ip_forward
	post-up   iptables -t nat -A POSTROUTING -s 10.10.20.0/24 -o wlx0123456789ab -j MASQUERADE
	post-down iptables -t nat -D POSTROUTING -s 10.10.20.0/24 -o wlx0123456789ab -j MASQUERADE

source /etc/network/interfaces.d/*
```

```bash
ifreload -a
ifdown wlx0123456789ab; ifup wlx0123456789ab   # garante a rota por defeito
ip route | grep default
```

> Quando o servidor voltar a ter cabo para o router, repõe `gateway 10.10.20.1` no `vmbr0`, remove o bloco Wi-Fi e as regras de NAT, e nas VMs volta a pôr o gateway `10.10.20.1`.

## 2.6 Imagem cloud do Ubuntu (instalação sem instalador)

Em vez de instalar o Ubuntu à mão pela ISO, as VMs são criadas a partir da **imagem cloud** com cloud-init (utilizador, chave SSH e IP já configurados):

```bash
mkdir -p /var/lib/vz/template/cloud
curl -Lo /var/lib/vz/template/cloud/ubuntu-26.04-cloudimg.img \
  https://cloud-images.ubuntu.com/releases/resolute/release/ubuntu-26.04-server-cloudimg-amd64.img
```

### Voltar a pedir IP se o Wi-Fi arrancar sem ele

Às vezes o pedido de DHCP sai antes de o `wpa_supplicant` acabar de se ligar à rede, e o host arranca sem IPv4 (fica inacessível). Este serviço verifica durante 2,5 min e, se faltar o IP, volta a pedi-lo:

```bash
cat > /usr/local/bin/wifi-dhcp-retry <<'SCRIPT'
#!/bin/bash
IF=<wlan>
for i in $(seq 1 30); do
  ip -4 addr show dev $IF | grep -q "inet " && exit 0
  iw dev $IF link | grep -q Connected && dhclient -1 $IF && exit 0
  sleep 5
done
exit 1
SCRIPT
chmod +x /usr/local/bin/wifi-dhcp-retry

cat > /etc/systemd/system/wifi-dhcp-retry.service <<'UNIT'
[Unit]
Description=Voltar a pedir IP por DHCP no Wi-Fi se o arranque falhar
After=networking.service wpa_supplicant@<wlan>.service
Wants=wpa_supplicant@<wlan>.service

[Service]
Type=oneshot
ExecStart=/usr/local/bin/wifi-dhcp-retry

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload && systemctl enable --now wifi-dhcp-retry
```

### IP fixo no Wi-Fi

Com DHCP o router pode dar outro IP ao host depois de um reinício, e o servidor "desaparece". Fixa-o em `/etc/network/interfaces`:

```
iface <wlan> inet static
	address 192.168.1.245/24
	gateway 192.168.1.254
	dns-nameservers 192.168.1.254 1.1.1.1
	post-up iw dev <wlan> set power_save off || true
```

E em `/etc/resolv.conf`, `nameserver 192.168.1.254` e `nameserver 1.1.1.1`. Reserva também esse IP no router (DHCP → reserva por MAC), para que não o entregue a outro aparelho.
