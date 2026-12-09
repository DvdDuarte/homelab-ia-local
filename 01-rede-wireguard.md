---
title: 1. Rede e WireGuard
nav_order: 2
---

# 1. Rede e WireGuard

O acesso remoto ao homelab é feito por **WireGuard**, servido pelo router MikroTik. O cliente é a app oficial do WireGuard para Windows.

## Sintoma: "quando ligo a VPN perco a internet"

Havia duas causas ao mesmo tempo:

1. **Full tunnel**: o túnel tinha `AllowedIPs = 0.0.0.0/0, ::/0`, ou seja, *todo* o tráfego do PC (incluindo IPv6) ia para casa pela VPN.
2. **IP público de casa mudou**: o `Endpoint` apontava para um IP fixo antigo. O túnel nunca chegava a fazer handshake e, como era full tunnel, o PC ficava sem rede nenhuma.

## Correção (no cliente, sem mexer no router)

Na app WireGuard: seleciona o túnel → **Deactivate** → **Edit** e altera a secção `[Peer]`:

```ini
[Peer]
PublicKey = <chave pública do router>
# Só o tráfego para as redes de casa vai pela VPN (split tunnel)
AllowedIPs = 10.10.0.0/16
# Usar o nome DDNS do MikroTik em vez de um IP fixo
Endpoint = <o-teu-id>.sn.mynetname.net:<porta>
PersistentKeepalive = 25
```

**Save** → **Activate**.

- O nome DDNS vem do MikroTik: `IP → Cloud → DDNS Enabled = yes`. Vê o nome em `/ip cloud print`.
- `10.10.0.0/16` cobre todas as VLANs 10.10.x.0/24. Se as tuas redes forem outras, põe-nas separadas por vírgulas.

## Verificar

```powershell
# Internet normal
Test-NetConnection 1.1.1.1 -Port 443
# Router pela VPN
Test-Connection 10.10.20.1 -Count 2
# Rotas criadas pelo túnel
Get-NetRoute | ? DestinationPrefix -like '10.*'
```

> A app do WireGuard corre como administrador, por isso só tu (não um script normal) a consegues editar. Os ficheiros dos túneis ficam cifrados em `C:\Program Files\WireGuard\Data\Configurations`.
