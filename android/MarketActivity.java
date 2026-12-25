package ph.etabo.market;

import android.app.*;
import android.content.*;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.webkit.*;
import android.widget.*;
import java.net.URL;
import java.net.HttpURLConnection;
import java.util.Locale;
import java.io.*;

public class MarketActivity extends Activity {
    private static final int GREEN=0xff0b392b, GOLD=0xffffcc50, CREAM=0xfffff9e9;
    private WebView web;
    private LinearLayout root;
    private String origin;
    private ValueCallback<Uri[]> pending;
    private int generation=0;
    private int dp(int v){return Math.round(getResources().getDisplayMetrics().density*v);}
    private TextView label(LinearLayout parent,String text,int size,int color,boolean bold){
        TextView t=new TextView(this);
        t.setText(text);t.setTextSize(size);t.setTextColor(color);
        if(bold)t.setTypeface(Typeface.DEFAULT_BOLD);
        t.setPadding(0,dp(8),0,dp(8));parent.addView(t);return t;
    }
    private void round(View v,int color){
        GradientDrawable g=new GradientDrawable();g.setColor(color);g.setCornerRadius(dp(16));v.setBackground(g);
    }
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        getWindow().setStatusBarColor(GREEN);
        getWindow().setNavigationBarColor(GREEN);
        root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);root.setBackgroundColor(GREEN);
        if(Build.VERSION.SDK_INT>=35)root.setOnApplyWindowInsetsListener((v,i)->{
            android.graphics.Insets s=i.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());
            v.setPadding(s.left,s.top,s.right,s.bottom);return WindowInsets.CONSUMED;
        });
        setContentView(root);
        origin=getPreferences(0).getString("origin","");
        if(origin.isEmpty())setup("");else open();
    }
    private void setup(String problem){
        generation++;
        root.removeAllViews();
        if(web!=null){web.stopLoading();web.destroy();web=null;}
        ScrollView scroll=new ScrollView(this);root.addView(scroll,-1,-1);
        LinearLayout box=new LinearLayout(this);box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(26),dp(36),dp(26),dp(30));scroll.addView(box);
        ImageView icon=new ImageView(this);icon.setImageResource(getApplicationInfo().icon);box.addView(icon,dp(86),dp(86));
        label(box,"E-TABO",20,GOLD,true);
        TextView title=label(box,"From local farms\nto your table.",39,CREAM,true);
        title.setTypeface(Typeface.SERIF,Typeface.BOLD);
        label(box,"Buy fresh produce, manage a harvest or track an order with your local market.",17,0xffc4ddc7,false);
        label(box,"\nYour E-TABO address",16,CREAM,true);
        EditText input=new EditText(this);input.setSingleLine(true);input.setInputType(17);input.setTextColor(GREEN);
        input.setText(origin);input.setHintTextColor(0xff52665f);input.setHint("https://your-project.vercel.app");
        round(input,CREAM);input.setPadding(dp(14),dp(16),dp(14),dp(16));box.addView(input,-1,-2);
        TextView note=label(box,problem.isEmpty()?"Use the HTTPS address provided by your market administrator.":problem,14,CREAM,false);
        Button go=new Button(this);go.setAllCaps(false);go.setText("Connect to E-TABO  →");go.setTextColor(GREEN);go.setTextSize(17);
        round(go,GOLD);box.addView(go,-1,dp(56));
        go.setOnClickListener(v->{
            String s=input.getText().toString().trim().toLowerCase(Locale.ROOT);
            if(!s.contains("://"))s="https://"+s;
            if(!s.matches("https://[a-z0-9][a-z0-9.-]*\\.[a-z]{2,63}/?")){
                note.setText("Enter just the HTTPS website address without a page or query.");return;
            }
            final String site=s.replaceFirst("/$","");
            final int request=++generation;
            go.setEnabled(false);note.setText("Checking your market…");
            new Thread(()->{
                boolean ok=false;
                try {
                    HttpURLConnection c=(HttpURLConnection)new URL(site+"/etabo-health").openConnection();
                    c.setInstanceFollowRedirects(false);c.setConnectTimeout(9000);c.setReadTimeout(9000);
                    if(c.getResponseCode()==200){
                        try(BufferedReader in=new BufferedReader(new InputStreamReader(c.getInputStream(),"UTF-8"))){
                            ok="E-TABO/1".equals(in.readLine());
                        }
                    }
                    c.disconnect();
                }catch(IOException ignored){}
                final boolean verified=ok;
                runOnUiThread(()->{
                    if(isFinishing()||request!=generation)return;
                    go.setEnabled(true);
                    if(!verified){note.setText("Could not find E-TABO. Check the deployment, address and connection.");return;}
                    if(site.equals(origin)){open();return;}
                    note.setText("Check the address before signing in.");
                    new AlertDialog.Builder(this).setTitle("Use this market?").setMessage(site+"\n\nContinue only if you trust this address. Changing markets clears the previous sign-in.")
                        .setNegativeButton("Cancel",null).setPositiveButton("Connect",(d,i)->{
                            go.setEnabled(false);
                            WebStorage.getInstance().deleteAllData();
                            CookieManager.getInstance().removeAllCookies(done->{
                                if(isFinishing()||request!=generation)return;
                                origin=site;getPreferences(0).edit().putString("origin",site).apply();open();
                            });
                        }).show();
                });
            }).start();
        });
        if(!origin.isEmpty())label(box,"Open saved market",16,GOLD,true).setOnClickListener(v->open());
    }
    private boolean local(Uri uri){return "https".equals(uri.getScheme())&&origin.equals("https://"+uri.getEncodedAuthority());}
    private void open(){
        generation++;root.removeAllViews();
        TextView bar=label(root,"   E-TABO     •     "+Uri.parse(origin).getHost()+"   ▾",14,CREAM,true);
        bar.setMinHeight(dp(44));bar.setGravity(Gravity.CENTER_VERTICAL);bar.setOnClickListener(v->setup(""));
        ProgressBar loading=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);
        root.addView(loading,-1,dp(3));
        web=new WebView(this);root.addView(web,new LinearLayout.LayoutParams(-1,0,1));
        WebSettings s=web.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setUserAgentString(s.getUserAgentString()+" ETaboAndroid/1");
        CookieManager.getInstance().setAcceptThirdPartyCookies(web,false);
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){
                Uri u=r.getUrl();if(local(u))return false;
                if(r.isForMainFrame() && r.hasGesture() && "https".equals(u.getScheme())){
                    try{startActivity(new Intent(Intent.ACTION_VIEW,u));}catch(ActivityNotFoundException ignored){}
                }return true;
            }
            @Override public void onReceivedError(WebView v,WebResourceRequest r,WebResourceError e){
                if(r.isForMainFrame())root.post(()->{if(v==web)setup("Market unavailable. Check your connection and reconnect.");});
            }
        });
        web.setWebChromeClient(new WebChromeClient(){
            @Override public void onProgressChanged(WebView v,int p){loading.setProgress(p);loading.setVisibility(p==100?View.INVISIBLE:View.VISIBLE);}
            @Override public boolean onShowFileChooser(WebView v,ValueCallback<Uri[]> cb,FileChooserParams params){
                if(pending!=null)pending.onReceiveValue(null);pending=cb;
                try{startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("image/*"),7);}
                catch(ActivityNotFoundException e){pending=null;cb.onReceiveValue(null);}return true;
            }
        });
        web.loadUrl(origin+"/");
    }
    @Override protected void onActivityResult(int req,int result,Intent data){
        super.onActivityResult(req,result,data);
        if(req==7&&pending!=null){
            Uri u=result==RESULT_OK&&data!=null?data.getData():null;
            pending.onReceiveValue(u!=null&&"content".equals(u.getScheme())?new Uri[]{u}:null);pending=null;
        }
    }
    @Override public void onBackPressed(){if(web!=null&&web.canGoBack()) web.goBack();else super.onBackPressed();}
    @Override public void onDestroy(){generation++;if(web!=null)web.destroy();super.onDestroy();}
}
