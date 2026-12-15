---
title: 20. Casa, carro e hobbies
nav_order: 21
---

# 20. Casa, carro e hobbies

| Serviço | Endereço | Para quê |
|---------|----------|----------|
| **HomeBox** | `http://10.10.20.120:7745` | Inventário da casa: onde está cada coisa, garantias, faturas |
| **InvenTree** | `http://10.10.20.120:8010` | Inventário de peças para projetos: parafusos, eletrónica, consumíveis |
| **Spoolman** | `http://10.10.20.120:7912` | Bobines de filamento da impressora 3D |
| **LubeLogger** | `http://10.10.20.120:8084` | Manutenção, combustível e despesas do carro |
| **Ghostfolio** | `http://10.10.20.120:3333` | Carteira de investimentos e património |
| **Monica** | `http://10.10.20.120:8085` | Contactos, aniversários e notas sobre pessoas |

As credenciais criadas na instalação estão no `credenciais-servicos.txt`.

**HomeBox ou InvenTree?** O HomeBox é para *objetos* (a TV, a berbequim, a caixa das decorações de Natal). O InvenTree é para *stock de peças* com quantidades (200 parafusos M3, 15 ESP32). O filamento fica no Spoolman.

## 20.1 HomeBox

Localização (sala → estante → caixa 3), quantidade, preço, data de compra, **garantia** (com aviso), n.º de série, fotos e faturas. Cada item ou caixa pode ter uma **etiqueta QR**.

- Primeira visita: **Register**. Para fechar novos registos: `HBOX_OPTIONS_ALLOW_REGISTRATION=false` e `docker-compose up -d homebox`.
- O `.env` tem `HBOX_AUTH_API_KEY_PEPPER` (`openssl rand -base64 48`). **Não o mudes:** invalida as chaves de API.

## 20.2 InvenTree

Instalado a partir dos ficheiros oficiais (`contrib/container` do repositório, ramo `stable`) em `/opt/stack/inventree`. No `.env`: `INVENTREE_SITE_URL=http://10.10.20.120:8010`, password da base de dados aleatória e o utilizador `admin` criado no primeiro arranque (`INVENTREE_ADMIN_*`). O proxy Caddy do compose expõe só a porta `8010`.

Para começar: cria **categorias** (Parafusos, Eletrónica, Peças impressas…) e **localizações** (caixas, gavetas), e usa a app Android **InvenTree** para ler os códigos de barras das etiquetas.

## 20.3 Spoolman

Inventário das bobines: fabricante, material, cor, preço, peso inicial e restante. Calcula o **custo de cada impressão** e avisa quando uma bobine está a acabar.

1. **Filaments:** cria os tipos (por exemplo *Bambu PLA Basic, preto, 1,24 g/cm³, 1 kg, 20 €*), ou importa-os da *SpoolmanDB*.
2. **Spools:** uma entrada por bobine física. Imprime a **etiqueta QR** (*Print labels*) e cola-a.
3. **Gastos:** depois de cada impressão, desconta os gramas que o Bambu Studio ou o OrcaSlicer indicam.
4. **Automático:** a Bambu P2S não fala diretamente com o Spoolman. Com o Home Assistant (integrações *Spoolman* + *Bambu Lab*) o consumo é descontado sozinho.

## 20.4 LubeLogger

Manutenções, abastecimentos e consumo médio, impostos e seguros, e **lembretes** por data ou quilómetros ("mudar óleo aos 150 000 km"). Exporta para CSV.

Primeira visita: entra sem login e cria o veículo. Para pedir password: *Settings → Enable Authentication*.

## 20.5 Ghostfolio

Em [`/opt/stack/apps`](https://github.com/DvdDuarte/homelab-ia-local/blob/main/ferramentas/apps/docker-compose.yml), com Postgres e Redis próprios.

Na primeira visita, *Get Started* cria um utilizador e mostra um **token de segurança**: é o teu login, guarda-o no `credenciais-servicos.txt`. O primeiro utilizador fica administrador.

A ligação à base de dados usa `sslmode=disable` no `DATABASE_URL`: o Postgres local não tem TLS e, sem isso, o Ghostfolio não arranca.

## 20.6 Monica

Também em `/opt/stack/apps`, com MariaDB. Na primeira visita, *Register* cria a tua conta. Depois desliga os registos em *Settings*.

No compose está `APP_ENV=local` (com `APP_DEBUG=false`): em `production` o Monica obriga a usar HTTPS, e como aqui não há HTTPS a página não abre e o Uptime Kuma dá-o em baixo.
