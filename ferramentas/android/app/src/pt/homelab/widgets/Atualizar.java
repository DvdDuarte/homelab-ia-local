package pt.homelab.widgets;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.res.ColorStateList;
import android.os.Build;
import android.os.SystemClock;
import android.widget.RemoteViews;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import org.json.JSONArray;
import org.json.JSONObject;

/** Vai buscar o resumo ao servidor e redesenha todos os widgets. */
final class Atualizar {
    static final String ACAO_ATUALIZAR = "pt.homelab.widgets.ATUALIZAR";
    static final String ACAO_TROCAR = "pt.homelab.widgets.TROCAR";

    static final int OK = 0xFF3FB950, AVISO = 0xFFD29922, ERRO = 0xFFF85149, SUAVE = 0xFF8B9096, ACENTO = 0xFF4C8DFF, TEXTO = 0xFFE6E6E6;

    static PendingIntent intencao(Context c, Class<?> alvo, String acao, String extra, int pedido) {
        Intent i = new Intent(c, alvo).setAction(acao);
        if (extra != null) i.putExtra("destino", extra);
        return PendingIntent.getBroadcast(c, pedido, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    /** Atualização periódica a cada ~15 min enquanto houver widgets (o Android só garante 30 min sozinho). */
    static void agendar(Context c) {
        AlarmManager am = c.getSystemService(AlarmManager.class);
        am.setInexactRepeating(AlarmManager.ELAPSED_REALTIME, SystemClock.elapsedRealtime() + AlarmManager.INTERVAL_FIFTEEN_MINUTES,
                AlarmManager.INTERVAL_FIFTEEN_MINUTES, intencao(c, EstadoWidget.class, ACAO_ATUALIZAR, null, 1));
    }

    /** Depois de trocar a GPU, volta a ver o estado quando a VM já deve ter arrancado. */
    static void daquiA(Context c, int segundos, int pedido) {
        AlarmManager am = c.getSystemService(AlarmManager.class);
        am.set(AlarmManager.ELAPSED_REALTIME, SystemClock.elapsedRealtime() + segundos * 1000L,
                intencao(c, EstadoWidget.class, ACAO_ATUALIZAR, null, pedido));
    }

    static void tudo(Context c, String aviso) {
        JSONObject d = null;
        String erro = null;
        try { d = Api.resumo(c); } catch (Exception e) { erro = e.getMessage() == null ? e.toString() : e.getMessage(); }
        AppWidgetManager m = AppWidgetManager.getInstance(c);
        String hora = new SimpleDateFormat("HH:mm", Locale.getDefault()).format(new Date());

        RemoteViews e = new RemoteViews(c.getPackageName(), R.layout.widget_estado);
        e.setOnClickPendingIntent(R.id.raiz, intencao(c, EstadoWidget.class, ACAO_ATUALIZAR, null, 2));
        RemoteViews g = new RemoteViews(c.getPackageName(), R.layout.widget_gpu);
        g.setOnClickPendingIntent(R.id.btn_llm, intencao(c, GpuWidget.class, ACAO_TROCAR, "llm", 10));
        g.setOnClickPendingIntent(R.id.btn_comfyui, intencao(c, GpuWidget.class, ACAO_TROCAR, "comfyui", 11));
        g.setOnClickPendingIntent(R.id.btn_off, intencao(c, GpuWidget.class, ACAO_TROCAR, "off", 12));
        g.setOnClickPendingIntent(R.id.gpu_estado, intencao(c, EstadoWidget.class, ACAO_ATUALIZAR, null, 3));

        if (d == null) {
            e.setTextViewText(R.id.titulo, "Homelab · sem ligação");
            e.setTextColor(R.id.ponto, ERRO);
            e.setTextViewText(R.id.rodape, (erro.contains("chave") ? erro : "Fora de casa ou servidor desligado") + " · " + hora);
            g.setTextViewText(R.id.gpu_estado, "GPU · sem ligação · " + hora);
        } else {
            JSONArray baixo = d.optJSONArray("em_baixo");
            int nBaixo = baixo == null ? 0 : baixo.length();
            e.setTextColor(R.id.ponto, nBaixo == 0 ? OK : AVISO);
            e.setTextViewText(R.id.titulo, nBaixo == 0 ? "Homelab · tudo a funcionar" : "Homelab · " + nBaixo + " em baixo");
            e.setTextViewText(R.id.temp, d.has("temp") && !d.isNull("temp") ? d.optInt("temp") + "°C" : "");
            e.setTextColor(R.id.temp, d.optInt("temp") >= 75 ? ERRO : d.optInt("temp") >= 60 ? AVISO : TEXTO);
            barra(e, R.id.barra_cpu, R.id.valor_cpu, d.optInt("cpu", -1));
            barra(e, R.id.barra_ram, R.id.valor_ram, d.optInt("ram", -1));
            barra(e, R.id.barra_disco, R.id.valor_disco, d.optInt("disco", -1));
            StringBuilder r = new StringBuilder();
            if (nBaixo > 0) {
                r.append("Em baixo: ");
                for (int i = 0; i < nBaixo; i++) r.append(i > 0 ? ", " : "").append(baixo.optString(i));
                r.append("\n");
            }
            r.append(d.optInt("servicos")).append(" serviços · GPU: ").append(nomeGpu(d)).append(" · ").append(hora);
            e.setTextViewText(R.id.rodape, r.toString());

            String gpu = d.optString("gpu");
            String estado = d.optString("ocupado");
            if (estado.isEmpty()) {
                if ("nenhuma".equals(gpu)) estado = "GPU livre (VMs desligadas)";
                else estado = "GPU: " + nomeGpu(d) + (pronto(d) ? " · pronto" : " · a arrancar…");
            }
            g.setTextViewText(R.id.gpu_estado, estado + " · " + hora);
            ativo(g, R.id.btn_llm, "llm".equals(gpu));
            ativo(g, R.id.btn_comfyui, "comfyui".equals(gpu));
            ativo(g, R.id.btn_off, "nenhuma".equals(gpu));
        }
        if (aviso != null) g.setTextViewText(R.id.gpu_estado, aviso);
        m.updateAppWidget(new ComponentName(c, EstadoWidget.class), e);
        m.updateAppWidget(new ComponentName(c, GpuWidget.class), g);
    }

    static String nomeGpu(JSONObject d) {
        String g = d.optString("gpu");
        return "llm".equals(g) ? "LLM" : "comfyui".equals(g) ? "ComfyUI" : "livre";
    }

    static boolean pronto(JSONObject d) {
        String g = d.optString("gpu");
        return d.optBoolean(g + "_pronto");
    }

    static void ativo(RemoteViews v, int id, boolean sim) {
        v.setInt(id, "setBackgroundResource", sim ? R.drawable.botao_ativo : R.drawable.botao);
    }

    static void barra(RemoteViews v, int barra, int valor, int pct) {
        if (pct < 0) { v.setTextViewText(valor, "–"); return; }
        v.setProgressBar(barra, 100, pct, false);
        v.setTextViewText(valor, pct + "%");
        if (Build.VERSION.SDK_INT >= 31)
            v.setColorStateList(barra, "setProgressTintList", ColorStateList.valueOf(pct >= 90 ? ERRO : pct >= 75 ? AVISO : ACENTO));
    }
}
