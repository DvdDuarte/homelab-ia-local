package pt.homelab.widgets;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.content.Intent;

public class EstadoWidget extends AppWidgetProvider {
    @Override public void onReceive(Context c, Intent i) {
        String a = i.getAction();
        if (AppWidgetManager.ACTION_APPWIDGET_UPDATE.equals(a) || Atualizar.ACAO_ATUALIZAR.equals(a)) {
            final PendingResult p = goAsync();
            final Context app = c.getApplicationContext();
            new Thread(() -> { try { Atualizar.agendar(app); Atualizar.tudo(app, null); } finally { p.finish(); } }).start();
        } else super.onReceive(c, i);
    }
}
