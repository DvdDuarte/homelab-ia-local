#!/data/data/com.termux/files/usr/bin/bash
pkill -f "homelab_android" && termux-toast "Homelab: túneis fechados" || termux-toast "Homelab: não havia túneis"
