---
title: 3. Rede
nav_order: 4
---

# 3. Rede

O servidor ainda não tem cabo para o router. Liga-se à internet por uma **placa Wi-Fi USB** e o host faz de router para as VMs e contentores, numa rede interna própria:

```
Internet ── Router MEO 192.168.1.254 ── Wi-Fi ── host 192.168.1.245
                                                   │ NAT
                                                   └─ vmbr0 10.10.20.100 ── VMs e contentores 10.10.20.x
```

- **Rede de casa** `192.168.1.0/24`: o PC, o telemóvel e o host (no Wi-Fi).
- **Rede interna** `10.10.20.0/24`: as VMs e os contentores. O gateway deles é o host (`10.10.20.100`).

Os aparelhos de casa não chegam sozinhos à rede interna: o [capítulo 4](04-acesso.html) explica as formas de lá chegar.

## 3.1 Wi-Fi USB

A placa (Realtek **RTL8812AU**) funciona com o driver `rtw88_8812au` do kernel, mas **só a 2,4 GHz**: a 5 GHz a autenticação falha.

### Pacotes (se o servidor ainda não tiver internet)

Num PC com internet, descarrega os `.deb` e copia-os para o host:

```bash
apt-get install --print-uris -qq wpasupplicant iw   # no host: mostra o que falta
dpkg -i /root/*.deb                                  # depois de copiar os .deb com scp
```

### Ligar à rede sem a password passar por ninguém

Na consola do host (pede a password e grava só o hash):

```bash
W=wlx0123456789ab   # nome da placa: ip -br link
wpa_passphrase "NOME_DA_REDE" > /etc/wpa_supplicant/wpa_supplicant-$W.conf
chmod 600 /etc/wpa_supplicant/wpa_supplicant-$W.conf
sed -i '/#psk=/d' /etc/wpa_supplicant/wpa_supplicant-$W.conf
# forçar 2,4 GHz
sed -i 's/^}/\tfreq_list=2412 2417 2422 2427 2432 2437 2442 2447 2452 2457 2462 2467 2472\n}/' /etc/wpa_supplicant/wpa_supplicant-$W.conf
systemctl enable --now wpa_supplicant@$W
```

## 3.2 IP fixo, bridge e NAT

`/etc/network/interfaces`:

```
auto lo
iface lo inet loopback

iface enp0s31f6 inet manual

# Wi-Fi USB = ligação à internet, com IP fixo
auto wlx0123456789ab
iface wlx0123456789ab inet static
	address 192.168.1.245/24
	gateway 192.168.1.254
	dns-nameservers 192.168.1.254 1.1.1.1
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

E em `/etc/resolv.conf`: `nameserver 192.168.1.254` e `nameserver 1.1.1.1`.

```bash
ifreload -a
ip route | grep default     # default via 192.168.1.254 dev wlx...
```

Reserva também o `.245` no router (DHCP → reserva por MAC), para não o entregar a outro aparelho.

### Garantir o IP depois de reiniciar

O Wi-Fi às vezes só se associa depois de o `networking` ter configurado a placa. O IP fixo fica por aplicar e o servidor arranca com um IP dado por DHCP (por exemplo `.246`) ou sem nenhum, e "desaparece".

O script [`wifi-dhcp-retry`](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/host/wifi-dhcp-retry) espera até 5 minutos pela associação, aplica o `.245`, remove qualquer outro endereço e repõe a rota por defeito:

```bash
cp ferramentas/host/wifi-dhcp-retry /usr/local/bin/ && chmod +x /usr/local/bin/wifi-dhcp-retry

cat > /etc/systemd/system/wifi-dhcp-retry.service <<'UNIT'
[Unit]
Description=Aplicar o IP fixo do Wi-Fi depois de a associação terminar
After=networking.service wpa_supplicant@wlx0123456789ab.service
Wants=wpa_supplicant@wlx0123456789ab.service

[Service]
Type=oneshot
ExecStart=/usr/local/bin/wifi-dhcp-retry

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload && systemctl enable wifi-dhcp-retry
```

(Muda o nome da placa, o IP e o gateway no topo do script.)

## 3.3 A armadilha do `nic0`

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

## 3.4 VPN WireGuard (fora de casa)

O acesso de fora de casa é feito por **WireGuard**, servido pelo router MikroTik, com a app oficial do WireGuard no PC.

> Enquanto o servidor estiver só no Wi-Fi do router MEO, a VPN do MikroTik **não chega** à rede `10.10.20.x`. Passa a chegar quando o servidor tiver cabo para o MikroTik (3.5).

### "Quando ligo a VPN perco a internet"

Havia duas causas ao mesmo tempo:

1. **Full tunnel:** `AllowedIPs = 0.0.0.0/0, ::/0` mandava *todo* o tráfego do PC (incluindo IPv6) para casa.
2. **O IP público de casa mudou:** o `Endpoint` apontava para um IP antigo, o túnel nunca fazia *handshake* e, como era full tunnel, o PC ficava sem rede.

Correção, só no cliente: na app WireGuard, seleciona o túnel → **Deactivate** → **Edit** e muda o `[Peer]`:

```ini
[Peer]
PublicKey = <chave pública do router>
# Só o tráfego para as redes de casa vai pela VPN (split tunnel)
AllowedIPs = 10.10.0.0/16
# Nome DDNS do MikroTik em vez de um IP fixo
Endpoint = <o-teu-id>.sn.mynetname.net:<porta>
PersistentKeepalive = 25
```

**Save** → **Activate**.

- O nome DDNS vem do MikroTik: `IP → Cloud → DDNS Enabled = yes`, e vê-o com `/ip cloud print`.
- `10.10.0.0/16` cobre todas as VLANs `10.10.x.0/24`.

Verificar:

```powershell
Test-NetConnection 1.1.1.1 -Port 443          # internet normal
Test-Connection 10.10.20.1 -Count 2           # router pela VPN
Get-NetRoute | ? DestinationPrefix -like '10.*'
```

> A app do WireGuard corre como administrador: só tu a consegues editar. Os túneis ficam cifrados em `C:\Program Files\WireGuard\Data\Configurations`.

## 3.5 Quando o servidor tiver cabo para o MikroTik

1. No host: `vmbr0` passa a ter `gateway 10.10.20.1`; remove o bloco Wi-Fi, as regras de NAT e o serviço `wifi-dhcp-retry`.
2. Nas VMs e contentores: gateway `10.10.20.1` (`qm set <id> --ipconfig0 ...,gw=10.10.20.1` e `pct set <id> --net0 ...,gw=10.10.20.1`).
3. No MikroTik: confirma que a pool de DHCP da VLAN 20 não inclui `.100`, `.101`, `.102`, `.110`, `.120` e `.130`.
4. Na app dos widgets do Android, muda o endereço para `http://10.10.20.120:8098` ([capítulo 4](04-acesso.html)).
