#!/data/data/com.termux/files/usr/bin/bash
# Atualiza a notificação fixa "Homelab" com o estado do servidor.
. "$HOME/.homelab/comum.sh"
A=$HOME/.shortcuts
if ! tunel; then
  termux-notification --id homelab --ongoing --priority low --title "Homelab · sem ligação" \
    --content "Não consegui chegar ao servidor (fora de casa sem VPN, ou servidor desligado)." \
    --button1 "Atualizar" --button1-action "bash $HOME/.homelab/estado.sh"
  exit 0
fi
J=$(curl -s -m 15 "$PAINEL/api/resumo")
linha() { printf '%s' "$J" | python -c "$1" 2>/dev/null; }
TITULO=$(linha 'import sys,json
d=json.load(sys.stdin); b=d.get("em_baixo") or []
print(("⚠ %d em baixo" % len(b)) if b else "✓ tudo a funcionar", "· GPU:", {"llm":"LLM","comfyui":"ComfyUI"}.get(d.get("gpu"),"livre"))')
TEXTO=$(linha 'import sys,json
d=json.load(sys.stdin); b=d.get("em_baixo") or []
t="CPU %s%%  ·  RAM %s%%  ·  %s°C  ·  disco %s%%" % (d.get("cpu","?"),d.get("ram","?"),d.get("temp","?"),d.get("disco","?"))
g=d.get("gpu"); p={"llm":d.get("llm_pronto"),"comfyui":d.get("comfyui_pronto")}.get(g)
if d.get("ocupado"): t+="\n"+d["ocupado"]
elif g in ("llm","comfyui") and not p: t+="\nA arrancar a VM da GPU..."
if b: t+="\nEm baixo: "+", ".join(b)
print(t+"\nAtualizado às "+__import__("time").strftime("%H:%M"))')
[ -z "$TITULO" ] && TITULO="Homelab" && TEXTO="Resposta inesperada do painel."
termux-notification --id homelab --ongoing --priority low --alert-once \
  --title "Homelab · $TITULO" --content "$TEXTO" \
  --action "bash $A/Homelab" \
  --button1 "Atualizar" --button1-action "bash $HOME/.homelab/estado.sh" \
  --button2 "GPU: LLM" --button2-action "bash '$A/GPU - LLM'" \
  --button3 "GPU: ComfyUI" --button3-action "bash '$A/GPU - ComfyUI'"
