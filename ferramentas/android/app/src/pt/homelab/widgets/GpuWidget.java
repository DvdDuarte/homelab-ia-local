package pt.homelab.widgets;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.content.Intent;

public class GpuWidget extends AppWidgetProvider {
    @Override public void onReceive(Context c, Intent i) {
        String a = i.getAction();
        final Context app = c.getApplicationContext();
        if (Atualizar.ACAO_TROCAR.equals(a)) {
            final String destino = i.getStringExtra("destino");
            final PendingResult p = goAsync();
            new Thread(() -> {
                try {
                    String aviso;
                    try {
                        int r = Api.trocar(app, destino);
                        aviso = r == 202 ? ("off".equals(destino) ? "A desligar as VMs da GPU…" : "A dar a GPU ao " + ("llm".equals(destino) ? "LLM" : "ComfyUI") + "…")
                              : r == 409 ? "Já há uma troca em curso" : r == 401 ? "Chave errada (abre a app Homelab)" : "Erro no painel (" + r + ")";
                    } catch (Exception e) { aviso = "Sem ligação ao servidor"; }
                    Atualizar.tudo(app, aviso);
                    Atualizar.daquiA(app, 60, 20);
                    Atualizar.daquiA(app, 150, 21);
                } finally { p.finish(); }
            }).start();
        } else if (AppWidgetManager.ACTION_APPWIDGET_UPDATE.equals(a)) {
            final PendingResult p = goAsync();
            new Thread(() -> { try { Atualizar.tudo(app, null); } finally { p.finish(); } }).start();
        } else super.onReceive(c, i);
    }
}
