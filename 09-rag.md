---
title: 9. RAG (conversar com os teus documentos)
nav_order: 10
---

# 9. RAG: conversar com os teus documentos

## O que é

**RAG** (*Retrieval-Augmented Generation*) é a forma de o modelo responder com base nos **teus** ficheiros, sem os teres de colar no chat e sem treinar nada.

O Qwen4 só sabe o que aprendeu no treino e o que está na conversa. O contexto aguenta ~32 mil *tokens* (umas 50 páginas), por isso não cabe lá uma pasta inteira de PDFs. O RAG resolve isso em dois tempos:

1. **Indexar (uma vez):** o Open WebUI parte cada documento em pedaços (*chunks*) de ~1000 caracteres e calcula para cada um um vetor numérico (*embedding*) que representa o significado. Os vetores ficam numa base de dados local.
2. **Perguntar:** quando fazes uma pergunta, o Open WebUI calcula o vetor da pergunta, vai buscar os pedaços mais parecidos e mete-os no prompt antes da tua pergunta. O modelo responde a ler esses excertos e cita a fonte.

```
documentos ──► pedaços ──► embeddings ──► base vetorial
                                              │
pergunta ──► embedding ──► "os 5 pedaços mais parecidos" ──► Qwen4 ──► resposta com citações
```

Tudo corre na VM do LLM: nada sai do servidor.

## Para que serve

| Uso | Exemplo |
|-----|---------|
| Documentação técnica | "Como configuro o VLAN 30 no MikroTik?" com a documentação do teu homelab carregada |
| Código | Perguntar sobre um projeto grande que não cabe no contexto |
| Papelada | Manuais de eletrodomésticos, contratos, faturas ("quando acaba a garantia da máquina?") |
| Estudo | Apontamentos e PDFs de uma cadeira, com respostas que citam a página |
| Este manual | Carregar os ficheiros `.md` deste repositório e perguntar como fazer qualquer coisa no servidor |

**Quando não é a ferramenta certa:** para resumir *um* documento do princípio ao fim, anexa-o diretamente ao chat (o RAG só vê os pedaços mais relevantes, não o documento todo). Para mudar o estilo ou o "conhecimento" do modelo, o RAG não ajuda: isso seria *fine-tuning*.

## Configurar (uma vez)

Em **Admin Panel → Settings → Documents**:

| Opção | Valor recomendado | Porquê |
|-------|-------------------|--------|
| Embedding Model Engine | Default (SentenceTransformers) | Corre dentro do Open WebUI, no CPU |
| Embedding Model | `intfloat/multilingual-e5-small` | O modelo por defeito só entende bem inglês; este entende português e é leve (~470 MB) |
| Chunk Size / Overlap | 1000 / 100 | Bom equilíbrio para texto corrido |
| Top K | 5 | Quantos pedaços entram no prompt |
| Hybrid Search | Ligado | Junta pesquisa por palavras-chave (BM25) à pesquisa por significado: melhor para nomes, comandos e IPs |

Carrega em **Save**. A primeira vez descarrega o modelo de *embeddings*.

> Se mudares o modelo de *embeddings* depois de já teres documentos, tens de os reindexar (botão **Reindex** na mesma página): vetores de modelos diferentes não são comparáveis.

## Usar

### Ficheiro solto no chat

Arrasta um PDF, `.docx`, `.md`, `.txt` ou código para a caixa de mensagem e pergunta. Serve para uma conversa só.

### Coleção permanente (*Knowledge*)

1. **Workspace → Knowledge → +**, dá-lhe um nome (por exemplo `Homelab`).
2. Arrasta os ficheiros ou uma pasta inteira. Espera que todos fiquem indexados.
3. Num chat, escreve `#` e escolhe a coleção. A partir daí as respostas usam esses documentos e mostram as **citações** por baixo (clica para ver o excerto).

### Modelo com conhecimento fixo

Em **Workspace → Models → +** podes criar um "modelo" que é o `qwen4` + um *system prompt* + uma coleção ligada por defeito, por exemplo "Assistente do Homelab". Aparece na lista de modelos como se fosse outro.

### Pesquisa na web

Em **Admin Panel → Settings → Web Search** podes ligar uma pesquisa (SearXNG próprio, DuckDuckGo, etc.). O princípio é o mesmo: o Open WebUI vai buscar páginas e mete os excertos no prompt.

## Dicas

- **Pergunta de forma específica**, com as palavras que estão nos documentos. "Qual é o IP do Proxmox?" funciona melhor do que "fala-me da rede".
- PDFs digitalizados (imagens) precisam de OCR. Liga **Content Extraction Engine → Tika/Docling** em *Documents* se tiveres muitos.
- Coleções pequenas e temáticas funcionam melhor do que uma gigante com tudo.
- Se o modelo disser que não encontra, abre as citações: se os excertos certos não aparecem, o problema está na pesquisa (sobe o Top K, liga Hybrid Search). Se aparecem mas a resposta está errada, o problema é do modelo.
