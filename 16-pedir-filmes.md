---
title: Pedir filmes e séries
parent: 16. Filmes e séries
nav_order: 1
---

# Pedir filmes e séries, passo a passo

**Resumo:** pede no **Seerr**, vê no **Jellyfin**. Não precisas de abrir o Sonarr, o Radarr nem o qBittorrent no dia a dia.

| Para… | Abre |
|-------|------|
| Pedir um filme ou uma série | Seerr, `http://10.10.20.120:5055` |
| Ver o que já chegou | Jellyfin, `http://10.10.20.120:8096` (ou a app na TV e no telemóvel) |
| Ver o progresso de um download | Seerr (estado do pedido) ou Radarr/Sonarr → *Activity* |

> **Uso legal:** pede só conteúdo que tens direito a descarregar: domínio público, licenças livres, ou cópias de coisas que compraste, conforme a lei do teu país.

## Antes do primeiro pedido: indexadores (uma vez)

Os **indexadores** são os sítios onde o Prowlarr procura os ficheiros. **Sem pelo menos um, nenhum pedido avança**: fica para sempre em "A processar".

1. Abre o **Prowlarr**, `http://10.10.20.120:9696`.
2. **Indexers → Add Indexer** (ou o **+**).
3. Procura pelo nome. Um exemplo legal é o **Internet Archive**, com filmes, séries antigas e música em domínio público. Também podes juntar *trackers* privados de que sejas membro (pedem o teu utilizador ou uma chave) ou indexadores *Usenet* (pagos).
4. Carrega em **Test** e depois **Save**.
5. Confirma que passou para o Sonarr e o Radarr: em **Settings → Apps** os dois aparecem com o estado verde, e em cada um, *Settings → Indexers* mostra o indexador novo.

Se um indexador estiver atrás de Cloudflare, o Prowlarr usa sozinho o FlareSolverr (já configurado).

## 1. Entrar no Seerr

Abre `http://10.10.20.120:5055` e carrega em **Entrar com o Jellyfin**. Usa o mesmo utilizador e password do Jellyfin.

## 2. Procurar

Escreve o título na barra de pesquisa, no topo. Também podes explorar o separador **Descobrir** (populares, em breve, por género), que está em português e com as datas de Portugal.

Cada cartaz tem uma marca no canto:

| Marca | Quer dizer |
|-------|------------|
| (nenhuma) | Ainda não pediste |
| **Pedido** / **Pendente** | Já está pedido, à espera de aprovação ou do download |
| **Parcialmente disponível** | Série com alguns episódios já na biblioteca |
| **Disponível** | Já está no Jellyfin |

## 3. Pedir

Abre o filme ou a série e carrega em **Pedir**.

- **Filme:** confirma. Vai com a qualidade *HD-1080p* (2 a 10 GB por filme).
- **Série:** escolhe as **temporadas** que queres (ou todas). As temporadas futuras não são pedidas sozinhas: quando sair uma nova, pede-a outra vez.
- Os teus pedidos, como administrador, são **aprovados sozinhos**. Os de outras pessoas ficam em **Pedidos** à espera que os aproves (ver mais abaixo).

## 4. Esperar

Não precisas de fazer mais nada. Por trás, acontece isto:

```
Seerr ──► Radarr (filme) ou Sonarr (série) ──► Prowlarr procura nos indexadores
                                                        │
Jellyfin ◄── a biblioteca é atualizada ◄── ficheiro renomeado ◄── qBittorrent descarrega
   └── Bazarr junta as legendas (PT e EN)
```

1. O Radarr ou o Sonarr escolhe a melhor versão que encontrar dentro do perfil HD-1080p.
2. O qBittorrent descarrega para `/data/torrents`.
3. No fim, o Radarr ou o Sonarr cria um *hardlink* em `/data/media` com o nome certo (`Filme (Ano)/Filme (Ano).mkv`, `Série/Season 01/...`).
4. Avisa o Jellyfin, que atualiza a biblioteca logo a seguir.
5. O Bazarr procura legendas em português e inglês.

Um filme demora o tempo do download: minutos a horas, dependendo do tamanho e de quantas pessoas o partilham.

## 5. Ver no Jellyfin

Quando o pedido aparece como **Disponível** no Seerr, abre o Jellyfin: o filme está em **Filmes**, a série em **Séries**, e as novidades em **Adicionados recentemente**. As legendas escolhem-se no botão **CC** do leitor.

## Acompanhar e resolver

| Onde | O que vês |
|------|-----------|
| Seerr → **Pedidos** | Todos os pedidos e o estado de cada um |
| Radarr / Sonarr → **Activity → Queue** | Downloads a decorrer, com percentagem e tempo restante |
| Radarr / Sonarr → **Wanted → Missing** | Pedidos para os quais ainda não encontraram nada |
| qBittorrent, `http://10.10.20.120:8080` | Velocidade e ligações de cada torrent |

| Problema | Porquê e o que fazer |
|----------|----------------------|
| O pedido fica em "A processar" e nunca começa | Não há indexadores, ou nenhum tem esse título. Vê *Wanted → Missing* e carrega na lupa (**Search**) para procurar à mão; junta mais indexadores |
| O download está parado a 0 % | Ninguém está a partilhar esse ficheiro. No Radarr/Sonarr, em *Activity*, remove-o e marca **Blocklist**: ele procura outra versão |
| Chegou mas não aparece no Jellyfin | No Jellyfin: *Painel → Bibliotecas → Analisar todas as bibliotecas* |
| Sem legendas em português | Abre o Bazarr, `http://10.10.20.120:6767`, procura o título e carrega em **Search** à mão; nem tudo tem legendas PT |
| O disco está a encher | Vê o espaço na homepage. Apaga o que já viste no Jellyfin (*⋮ → Apagar*) ou no Radarr/Sonarr (*Delete* com *Delete files*) |

## Dar acesso a outras pessoas da casa

1. No **Jellyfin**: *Painel → Utilizadores → +*, cria o utilizador.
2. No **Seerr**: *Utilizadores → Importar utilizadores do Jellyfin*, e dá-lhe a permissão **Pedir**. Se quiseres que os pedidos dessa pessoa entrem sem aprovação, liga também **Aprovar automaticamente**.
3. Os pedidos que precisam de aprovação aparecem em **Pedidos → Pendentes**, com os botões **Aprovar** e **Recusar**.

## Sem o Seerr

Também se pode pedir diretamente no **Radarr** ou no **Sonarr**: *Add New*, procura, escolhe a pasta (`/data/media/movies` ou `/data/media/tv`) e o perfil *HD-1080p*, marca **Start search** e carrega em **Add**. O resultado é o mesmo, mas o Seerr é mais simples e mostra tudo num sítio.
