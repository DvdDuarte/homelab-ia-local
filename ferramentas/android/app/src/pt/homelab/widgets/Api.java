package pt.homelab.widgets;

import android.content.Context;
import android.content.SharedPreferences;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import org.json.JSONObject;

/** Fala com o painel GPU do servidor (porta protegida por chave). */
final class Api {
    static final String URL_OMISSAO = "http://192.168.1.245:8099";

    static SharedPreferences prefs(Context c) { return c.getSharedPreferences("homelab", Context.MODE_PRIVATE); }
    static String url(Context c) { return prefs(c).getString("url", URL_OMISSAO); }
    static String chave(Context c) { return prefs(c).getString("chave", ""); }

    private static HttpURLConnection abrir(Context c, String caminho, String metodo) throws Exception {
        HttpURLConnection h = (HttpURLConnection) new URL(url(c) + caminho).openConnection();
        h.setRequestMethod(metodo);
        h.setConnectTimeout(5000);
        h.setReadTimeout(15000);
        h.setRequestProperty("X-Homelab-Token", chave(c));
        return h;
    }

    static JSONObject resumo(Context c) throws Exception {
        HttpURLConnection h = abrir(c, "/api/resumo", "GET");
        try {
            int codigo = h.getResponseCode();
            if (codigo == 401) throw new Exception("chave errada (abre a app Homelab)");
            if (codigo != 200) throw new Exception("erro " + codigo);
            InputStream in = h.getInputStream();
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] b = new byte[4096];
            for (int n; (n = in.read(b)) > 0; ) out.write(b, 0, n);
            return new JSONObject(out.toString("UTF-8"));
        } finally { h.disconnect(); }
    }

    /** destino: llm, comfyui ou off. Devolve o código HTTP (202 = aceite, 409 = já há uma troca). */
    static int trocar(Context c, String destino) throws Exception {
        HttpURLConnection h = abrir(c, "/api/switch/" + destino, "POST");
        try {
            h.setDoOutput(true);
            h.getOutputStream().close();
            return h.getResponseCode();
        } finally { h.disconnect(); }
    }
}
