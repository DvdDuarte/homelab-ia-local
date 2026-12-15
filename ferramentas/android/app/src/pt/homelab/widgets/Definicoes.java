package pt.homelab.widgets;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.text.InputType;
import android.view.Gravity;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import org.json.JSONObject;

/** Ecrã da app: endereço do servidor e chave. Os widgets adicionam-se no ecrã principal. */
public class Definicoes extends Activity {
    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        Intent in = getIntent();
        if (in.hasExtra("chave")) {          // configuração por USB: adb shell am start ... --es url ... --es chave ...
            Api.prefs(this).edit().putString("chave", in.getStringExtra("chave"))
                    .putString("url", in.hasExtra("url") ? in.getStringExtra("url") : Api.URL_OMISSAO).apply();
        }
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        int p = (int) (24 * getResources().getDisplayMetrics().density);
        l.setPadding(p, p * 2, p, p);
        l.setBackgroundColor(0xFF0E0F11);

        TextView t = texto("Homelab", 24, Atualizar.TEXTO);
        TextView a = texto("Para pôr os widgets: mantém o dedo no ecrã principal → Widgets → Homelab.\n\nEndereço do servidor:", 14, Atualizar.SUAVE);
        EditText url = campo(Api.url(this), false);
        TextView k = texto("Chave (está no credenciais-servicos.txt, linha \"Widgets tlm\"):", 14, Atualizar.SUAVE);
        EditText chave = campo(Api.chave(this), true);
        TextView res = texto("", 14, Atualizar.TEXTO);
        Button guardar = new Button(this);
        guardar.setText("Guardar e testar");
        guardar.setOnClickListener(v -> {
            Api.prefs(this).edit().putString("url", url.getText().toString().trim().replaceAll("/+$", ""))
                    .putString("chave", chave.getText().toString().trim()).apply();
            res.setText("A testar…");
            new Thread(() -> {
                String m;
                try {
                    JSONObject d = Api.resumo(this);
                    m = "✓ Ligado. CPU " + d.optInt("cpu") + "%, RAM " + d.optInt("ram") + "%, " + d.optInt("temp") + "°C";
                    Atualizar.tudo(getApplicationContext(), null);
                } catch (Exception e) { m = "✗ " + e.getMessage(); }
                final String fim = m;
                runOnUiThread(() -> res.setText(fim));
            }).start();
        });
        for (android.view.View v : new android.view.View[]{t, a, url, k, chave, guardar, res}) l.addView(v);
        setContentView(l);
    }

    private TextView texto(String s, int sp, int cor) {
        TextView v = new TextView(this);
        v.setText(s); v.setTextSize(sp); v.setTextColor(cor); v.setPadding(0, 16, 0, 8);
        return v;
    }

    private EditText campo(String valor, boolean secreto) {
        EditText e = new EditText(this);
        e.setText(valor); e.setTextColor(Atualizar.TEXTO); e.setSingleLine(true);
        if (secreto) e.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        e.setGravity(Gravity.START);
        return e;
    }
}
