package vn.slm;
import android.app.*; import android.content.*; import android.net.Uri; import android.os.*; import android.provider.*; import android.view.*; import android.webkit.*;
import java.io.*; import java.net.*; import java.nio.charset.StandardCharsets; import java.security.MessageDigest; import java.util.*; import java.util.concurrent.*;
import org.json.*; import android.database.Cursor; import android.database.sqlite.SQLiteDatabase;

/** Vỏ app: tải model, chạy llama-server trên 127.0.0.1, làm cầu nối cho giao diện (assets/index.html). */
public class Main extends Activity {
  static final String URL_ = "https://huggingface.co/unsloth/Qwen3.5-2B-GGUF/resolve/f6d5376be1edb4d416d56da11e5397a961aca8ae/Qwen3.5-2B-Q4_K_M.gguf";
  static final String SHA = "aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223"; static final long SIZE = 1280835840L; static final int PORT = 18090;
  static final String KB_URL = "https://github.com/omotonami/SLM/releases/download/kho-@KBTAG@/kho_kien_thuc.db", KB_SHA = "@KBSHA@"; static final long KB_SIZE = @KBSIZE@L;
  static final Set<String> HOSTS = new HashSet<String>(Arrays.asList("vi.wikipedia.org", "news.google.com", "vnexpress.net", "tuoitre.vn", "api.open-meteo.com", "geocoding-api.open-meteo.com", "overpass-api.de", "overpass.kumi.systems", "overpass.private.coffee", "tiki.vn"));
  SQLiteDatabase kb;
  WebView web; File dir, model; volatile java.lang.Process proc; volatile boolean busy; final ExecutorService io = Executors.newCachedThreadPool(); final Object lock = new Object();

  @Override public void onCreate(Bundle b) {
    super.onCreate(b); dir = getExternalFilesDir(null) != null ? getExternalFilesDir(null) : getFilesDir(); model = new File(dir, "model.gguf");
    web = new WebView(this); web.getSettings().setJavaScriptEnabled(true); web.addJavascriptInterface(new Api(), "A");
    web.setWebViewClient(new WebViewClient() { @Override public boolean shouldOverrideUrlLoading(WebView v, String u) { return true; } });
    Alarms.channel(this); getWindow().setStatusBarColor(0xFFFFFFFF); web.setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
    setContentView(web); final String thu = getIntent().getStringExtra("thu_kho");   // chỉ để máy ảo tự kiểm tra: ghi kết quả tìm kho ra log
    if (thu != null) io.execute(new Runnable() { public void run() { try { long t = System.currentTimeMillis(); JSONArray d = new JSONObject(find(kb(), thu, 120)).getJSONArray("docs"); android.util.Log.i("slm", "KHO " + d.length() + " doan, " + (System.currentTimeMillis() - t) + "ms, dau: " + d.getJSONObject(0).getString("title")); } catch (Exception e) { android.util.Log.e("slm", "KHO LOI", e); } } });
    web.loadUrl("file:///android_asset/index.html");
  }
  @Override public void onResume() { super.onResume(); Alarms.sync(this); }   // bù lại nếu lời nhắc từng bị xóa do Buộc dừng
  @Override public void onDestroy() { if (proc != null) proc.destroy(); io.shutdownNow(); web.destroy(); super.onDestroy(); }
  void js(final String fn, final Object... a) {
    StringBuilder s = new StringBuilder(fn + "("); for (int i = 0; i < a.length; i++) s.append(i > 0 ? "," : "").append(a[i] instanceof String ? JSONObject.quote((String) a[i]) : String.valueOf(a[i]));
    final String c = s.append(")").toString().replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"); runOnUiThread(new Runnable() { public void run() { web.evaluateJavascript(c, null); } });
  }
  static String read(InputStream in) throws IOException { ByteArrayOutputStream o = new ByteArrayOutputStream(); byte[] b = new byte[65536]; int n; while ((n = in.read(b)) > 0) o.write(b, 0, n); in.close(); return new String(o.toByteArray(), StandardCharsets.UTF_8); }
  void screenOn(final boolean on) { runOnUiThread(new Runnable() { public void run() { if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); } }); }

  /** Kiểm tra mã SHA-256 rồi mới đổi tên, tránh dùng file hỏng. */
  void finish(File p, File to, long size, String sha, String bad) throws Exception {
    MessageDigest d = MessageDigest.getInstance("SHA-256"); InputStream in = new FileInputStream(p); byte[] b = new byte[1 << 20]; int n; long done = 0; int last = -1;
    while ((n = in.read(b)) > 0) { d.update(b, 0, n); done += n; int pc = (int) (done * 100 / size); if (pc != last) { last = pc; js("onProgress", "Đang kiểm tra file", pc); } }
    in.close(); StringBuilder h = new StringBuilder(); for (byte x : d.digest()) h.append(String.format("%02x", x));
    if (!h.toString().equals(sha)) { p.delete(); throw new IOException(bad); }
    if (!p.renameTo(to)) throw new IOException("Không lưu được file");
  }
  /** Tải có nối tiếp: mất mạng thì tự thử lại, tắt app mở lại vẫn tải tiếp từ chỗ dở. */
  void download(String url, File p, long size, String name) throws Exception {
    int fails = 0;
    if (dir.getUsableSpace() + p.length() < size + 300000000L) throw new IOException("Máy cần trống ít nhất " + String.format(Locale.US, "%.1f", (size + 3e8) / 1e9) + " GB");
    if (p.length() > size) p.delete();
    while (p.length() < size) {
      HttpURLConnection c = null; long before = p.length();
      try {
        c = (HttpURLConnection) new URL(url).openConnection(); c.setConnectTimeout(20000); c.setReadTimeout(30000); c.setRequestProperty("Range", "bytes=" + before + "-");
        int code = c.getResponseCode(); if (code != 206 && !(code == 200 && before == 0)) throw new IOException("Máy chủ trả mã " + code);
        InputStream in = c.getInputStream(); FileOutputStream o = new FileOutputStream(p, true); byte[] b = new byte[1 << 17]; int n; long got = before, t = 0;
        try { while ((n = in.read(b)) > 0) { o.write(b, 0, n); got += n; if (System.currentTimeMillis() - t > 400) { t = System.currentTimeMillis(); js("onProgress", "Đang tải " + name, (int) (got * 100 / size)); } } } finally { o.close(); in.close(); }
      } catch (IOException e) { if (p.length() > before) fails = 0; if (++fails > 6) throw new IOException("Mất mạng khi tải (" + e.getMessage() + "). Bấm lại để tải tiếp."); Thread.sleep(3000); }
      finally { if (c != null) c.disconnect(); }
    }
  }
  static final String BAD = "File model không đúng hoặc bị hỏng. Cần đúng file Qwen3.5-2B-Q4_K_M.gguf của unsloth.";
  File kbFile() { return new File(dir, "kho-" + KB_SHA.substring(0, 12) + ".db"); }
  boolean kbReady() { return kbFile().exists() && kbFile().length() == KB_SIZE; }
  synchronized SQLiteDatabase kb() { if (kb == null && kbReady()) kb = SQLiteDatabase.openDatabase(kbFile().getPath(), null, SQLiteDatabase.OPEN_READONLY | SQLiteDatabase.NO_LOCALIZED_COLLATORS); return kb; }
  /** terms: mảng JSON từ khóa -> {idf:{từ:trọng số}, docs:[{id,title,part,links,body}]} */
  static String find(SQLiteDatabase db, String terms, int k) throws Exception {
    JSONArray t = new JSONArray(terms), out = new JSONArray(); JSONObject idf = new JSONObject(); Cursor c = db.rawQuery("SELECT v FROM meta WHERE k='n'", null); c.moveToFirst(); int n = c.getInt(0); c.close(); Rank r = new Rank(n);
    for (int i = 0; i < t.length(); i++) { c = db.rawQuery("SELECT df, p FROM term WHERE t=?", new String[]{t.getString(i)}); if (c.moveToFirst()) { double w = Math.log(1 + (double) n / c.getInt(0)); idf.put(t.getString(i), w); r.add(c.getBlob(1), w); } c.close(); }
    for (int id : r.top(k)) { c = db.rawQuery("SELECT title, part, links, body FROM doc WHERE id=" + id, null); if (c.moveToFirst()) {
      java.util.zip.InflaterInputStream z = new java.util.zip.InflaterInputStream(new ByteArrayInputStream(c.getBlob(3))); out.put(new JSONObject().put("id", id).put("title", c.getString(0)).put("part", c.getInt(1)).put("links", c.getInt(2)).put("body", read(z))); } c.close(); }
    return new JSONObject().put("idf", idf).put("docs", out).toString();
  }
  void job(final Callable<Void> c) { if (busy) return; busy = true; screenOn(true); io.execute(new Runnable() { public void run() { try { c.call(); } catch (Exception e) { js("onFile", String.valueOf(e.getMessage())); } finally { busy = false; screenOn(false); } } }); }
  final Map<Integer, Callable<Void>> asks = new ConcurrentHashMap<Integer, Callable<Void>>(); int askSeq = 100;
  /** Xin quyền đúng lúc cần, rồi chạy tiếp ở luồng nền; bị từ chối thì báo lỗi cho giao diện. */
  void with(final String perm, final int id, final Callable<Void> job) { if (checkSelfPermission(perm) == 0) { bg(id, job); return; }
    runOnUiThread(new Runnable() { public void run() { final int c = askSeq++; asks.put(c, new Callable<Void>() { public Void call() { if (checkSelfPermission(perm) == 0) bg(id, job); else js("onLlm", id, false, "chưa được cấp quyền"); return null; } }); requestPermissions(perm.endsWith("COARSE_LOCATION") ? new String[]{perm, "android.permission.ACCESS_FINE_LOCATION"} : new String[]{perm}, c); } }); }
  void bg(final int id, final Callable<Void> job) { io.execute(new Runnable() { public void run() { try { job.call(); } catch (Exception e) { js("onLlm", id, false, String.valueOf(e.getMessage())); } } }); }
  @Override public void onRequestPermissionsResult(int c, String[] p, int[] g) { Callable<Void> j = asks.remove(c); if (j != null) try { j.call(); } catch (Exception e) { /* đã báo */ } }
  void place(int id) throws Exception {
    final android.location.LocationManager lm = (android.location.LocationManager) getSystemService(LOCATION_SERVICE); android.location.Location best = null;
    for (String pr : lm.getProviders(true)) try { android.location.Location l = lm.getLastKnownLocation(pr); if (l != null && (best == null || l.getTime() > best.getTime())) best = l; } catch (SecurityException e) { /* nguồn này cần vị trí chính xác */ }
    if (best == null || System.currentTimeMillis() - best.getTime() > 1800000L) { final BlockingQueue<android.location.Location> q = new LinkedBlockingQueue<android.location.Location>();
      final android.location.LocationListener li = new android.location.LocationListener() { public void onLocationChanged(android.location.Location l) { q.offer(l); } public void onStatusChanged(String a, int b, Bundle c) { } public void onProviderEnabled(String a) { } public void onProviderDisabled(String a) { } };
      try { for (String pr : lm.getProviders(true)) if (!"passive".equals(pr)) try { lm.requestLocationUpdates(pr, 0, 0, li, Looper.getMainLooper()); } catch (SecurityException e) { /* bỏ qua */ }
        android.location.Location l = q.poll(10, TimeUnit.SECONDS); if (l != null) best = l; } finally { lm.removeUpdates(li); } }
    if (best == null) throw new IOException("chưa lấy được vị trí"); String n = "";
    try { List<android.location.Address> L = new android.location.Geocoder(this, new Locale("vi", "VN")).getFromLocation(best.getLatitude(), best.getLongitude(), 1); if (L != null && !L.isEmpty()) { android.location.Address d = L.get(0); n = d.getAdminArea() != null ? d.getAdminArea() : d.getLocality() != null ? d.getLocality() : ""; } } catch (Exception e) { /* không có tên thì vẫn có tọa độ */ }
    js("onLlm", id, true, new JSONObject().put("lat", Math.round(best.getLatitude() * 1000) / 1000.0).put("lon", Math.round(best.getLongitude() * 1000) / 1000.0).put("name", n).toString()); }
  void go(final Intent i) { runOnUiThread(new Runnable() { public void run() { try { startActivity(i); } catch (Exception e) { js("onToast", "Máy không có app phù hợp."); } } }); }
  @Override protected void onActivityResult(int q, int r, final Intent d) {
    if (q != 7 || r != RESULT_OK || d == null || d.getData() == null) return; final Uri u = d.getData();
    job(new Callable<Void>() { public Void call() throws Exception {
      File p = new File(dir, "model.part"); InputStream in = getContentResolver().openInputStream(u); FileOutputStream o = new FileOutputStream(p); byte[] b = new byte[1 << 20]; int n, last = -1; long got = 0;
      while ((n = in.read(b)) > 0) { o.write(b, 0, n); got += n; int pc = (int) Math.min(100, got * 100 / SIZE); if (pc != last) { last = pc; js("onProgress", "Đang chép file", pc); } }
      o.close(); in.close(); finish(p, model, SIZE, SHA, BAD); js("onFile", ""); return null; } });
  }
  boolean healthy() { try { HttpURLConnection c = (HttpURLConnection) new URL("http://127.0.0.1:" + PORT + "/health").openConnection(Proxy.NO_PROXY); c.setConnectTimeout(800); c.setReadTimeout(1500); return c.getResponseCode() == 200; } catch (IOException e) { return false; } }
  boolean alive() { try { proc.exitValue(); return false; } catch (IllegalThreadStateException e) { return true; } }
  /** Đọc log của server liên tục (không đọc thì tiến trình con bị nghẽn), chỉ giữ phần đầu 200 KB. */
  void pump(final java.lang.Process q) { io.execute(new Runnable() { public void run() { try { InputStream in = q.getInputStream(); FileOutputStream o = new FileOutputStream(log()); byte[] b = new byte[4096]; int n, t = 0; try { while ((n = in.read(b)) > 0) if (t < 200000) { o.write(b, 0, n); t += n; } } finally { o.close(); } } catch (IOException e) { /* tiến trình đã tắt */ } } }); }
  File log() { return new File(getFilesDir(), "server.log"); }
  /** Android có thể tắt tiến trình con khi app chạy nền, nên mỗi lần hỏi đều kiểm tra và bật lại nếu cần. */
  void ensure() throws Exception { synchronized (lock) {
    if (proc != null && alive() && healthy()) return; if (proc != null) { proc.destroy(); proc.waitFor(); }
    String lib = getApplicationInfo().nativeLibraryDir; int cores = Runtime.getRuntime().availableProcessors();
    ProcessBuilder p = new ProcessBuilder(lib + "/libslmserver.so", "-m", model.getPath(), "-c", "8192", "-np", "2", "-t", String.valueOf(Math.max(2, Math.min(4, cores / 2))), "--host", "127.0.0.1", "--port", "" + PORT, "--cache-ram", "0", "--ctx-checkpoints", "4", "--no-webui");
    p.environment().put("LD_LIBRARY_PATH", lib); p.environment().put("HOME", getFilesDir().getPath()); p.environment().put("TMPDIR", getCacheDir().getPath());
    p.directory(new File(lib)); p.redirectErrorStream(true); proc = p.start(); pump(proc);
    for (int i = 0; i < 360; i++) { if (!alive()) throw new IOException("Model không khởi động được (mã " + proc.exitValue() + ").\n" + tail()); if (healthy()) return; Thread.sleep(500); }
    throw new IOException("Nạp model quá lâu, máy có thể thiếu RAM.\n" + tail()); } }
  String tail() { try { String s = read(new FileInputStream(log())); return s.substring(Math.max(0, s.length() - 700)); } catch (IOException e) { return ""; } }

  class Api {
    @JavascriptInterface public boolean hasModel() { return model.exists() && model.length() == SIZE; }
    @JavascriptInterface public String device() { return Build.MANUFACTURER + " " + Build.MODEL + ", Android " + Build.VERSION.RELEASE + ", " + (Build.SUPPORTED_64_BIT_ABIS.length > 0 ? "64-bit" : "32-bit") + ", app 0.13"; }
    @JavascriptInterface public boolean ok64() { return Build.SUPPORTED_64_BIT_ABIS.length > 0; }
    @JavascriptInterface public boolean hasKb() { return kbReady(); }
    @JavascriptInterface public void find(final int id, final String terms) { io.execute(new Runnable() { public void run() { try { js("onLlm", id, true, Main.find(kb(), terms, 120)); } catch (Exception e) { js("onLlm", id, false, String.valueOf(e.getMessage())); } } }); }
    @JavascriptInterface public String ram() { ActivityManager.MemoryInfo m = new ActivityManager.MemoryInfo(); ((ActivityManager) getSystemService(ACTIVITY_SERVICE)).getMemoryInfo(m); return String.format(Locale.US, "%.1f", m.totalMem / 1e9); }
    @JavascriptInterface public void getModel() { job(new Callable<Void>() { public Void call() throws Exception { File p = new File(dir, "model.part"); download(URL_, p, SIZE, "model"); finish(p, model, SIZE, SHA, BAD); js("onFile", ""); return null; } }); }
    @JavascriptInterface public void getKb() { job(new Callable<Void>() { public Void call() throws Exception { File p = new File(dir, "kho-" + KB_SHA.substring(0, 12) + ".part"); download(KB_URL, p, KB_SIZE, "kho kiến thức"); finish(p, kbFile(), KB_SIZE, KB_SHA, "File kho kiến thức bị hỏng, bấm lại để tải lại."); js("onFile", ""); return null; } }); }
    @JavascriptInterface public void dropKb() { synchronized (Main.this) { if (kb != null) { kb.close(); kb = null; } File[] f = dir.listFiles(); if (f != null) for (File x : f) if (x.getName().startsWith("kho-")) x.delete(); } }
    @JavascriptInterface public String pref(String k) { return getSharedPreferences("cd", 0).getString(k, ""); }
    @JavascriptInterface public void setPref(String k, String v) { getSharedPreferences("cd", 0).edit().putString(k, v).apply(); }
    @JavascriptInterface public boolean online() { android.net.NetworkInfo n = ((android.net.ConnectivityManager) getSystemService(CONNECTIVITY_SERVICE)).getActiveNetworkInfo(); return n != null && n.isConnected(); }
    /** Chỉ gọi được các nguồn mở đã liệt kê; chỉ chạy khi người dùng bật "Tìm trên mạng". */
    @JavascriptInterface public void get(final int id, final String url) { io.execute(new Runnable() { public void run() { HttpURLConnection c = null; try {
      URL u = new URL(url); if (!"https".equals(u.getProtocol()) || !HOSTS.contains(u.getHost()) || "off".equals(pref("net"))) throw new IOException("Không được phép");
      c = (HttpURLConnection) u.openConnection(); c.setConnectTimeout(6000); c.setReadTimeout(16000); c.setRequestProperty("User-Agent", "SLM-Viet/0.13 (https://github.com/omotonami/SLM)");
      int code = c.getResponseCode(); if (code != 200) throw new IOException("Mã " + code); js("onLlm", id, true, read(c.getInputStream())); } catch (Exception e) { js("onLlm", id, false, String.valueOf(e.getMessage())); } finally { if (c != null) c.disconnect(); } } }); }
    /** Tìm web qua Tavily bằng khóa người dùng tự nhập trong Cài đặt. Chỉ gửi câu tìm kiếm. */
    @JavascriptInterface public void search(final int id, final String q) { io.execute(new Runnable() { public void run() { HttpURLConnection c = null; try {
      String key = pref("tavily"); if (key.isEmpty() || "off".equals(pref("net"))) throw new IOException("Không được phép");
      c = (HttpURLConnection) new URL("https://api.tavily.com/search").openConnection(); c.setConnectTimeout(6000); c.setReadTimeout(15000); c.setRequestMethod("POST"); c.setDoOutput(true);
      c.setRequestProperty("Content-Type", "application/json"); c.setRequestProperty("Authorization", "Bearer " + key);
      c.getOutputStream().write(new org.json.JSONObject().put("query", q).put("max_results", 5).put("search_depth", "basic").toString().getBytes(StandardCharsets.UTF_8));
      int code = c.getResponseCode(); if (code != 200) throw new IOException(code == 401 ? "khóa không đúng" : code == 429 || code == 432 ? "hết lượt" : "mã " + code);
      js("onLlm", id, true, read(c.getInputStream())); } catch (Exception e) { js("onLlm", id, false, String.valueOf(e.getMessage())); } finally { if (c != null) c.disconnect(); } } }); }
    @JavascriptInterface public void locate(final int id) { with("android.permission.ACCESS_COARSE_LOCATION", id, new Callable<Void>() { public Void call() throws Exception { place(id); return null; } }); }
    @JavascriptInterface public void contacts(final int id, final String name) { with("android.permission.READ_CONTACTS", id, new Callable<Void>() { public Void call() throws Exception { JSONArray o = new JSONArray(); Set<String> seen = new HashSet<String>();
      Cursor c = getContentResolver().query(ContactsContract.CommonDataKinds.Phone.CONTENT_URI, new String[]{ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME, ContactsContract.CommonDataKinds.Phone.NUMBER}, null, null, null);
      if (c != null) try { while (c.moveToNext()) if (c.getString(0) != null && c.getString(1) != null && seen.add(c.getString(0) + c.getString(1).replaceAll("[^0-9+]", ""))) o.put(new JSONArray().put(c.getString(0)).put(c.getString(1))); } finally { c.close(); }
      js("onLlm", id, true, o.toString()); return null; } }); }
    @JavascriptInterface public void events(final int id, final double from, final double to) { with("android.permission.READ_CALENDAR", id, new Callable<Void>() { public Void call() throws Exception { JSONArray o = new JSONArray();
      Cursor c = CalendarContract.Instances.query(getContentResolver(), new String[]{"title", "begin", "allDay"}, (long) from, (long) to);
      if (c != null) try { while (c.moveToNext() && o.length() < 30) o.put(new JSONArray().put(c.getString(0)).put(c.getLong(1)).put(c.getInt(2))); } finally { c.close(); }
      js("onLlm", id, true, o.toString()); return null; } }); }
    /** Chỉ mở app với nội dung điền sẵn. Không bao giờ tự gọi, tự gửi: nút cuối luôn do người dùng bấm. */
    @JavascriptInterface public String act(String k, String a, String b, String c) { try {
      if (k.equals("call")) go(new Intent(Intent.ACTION_DIAL, Uri.fromParts("tel", a, null)));
      else if (k.equals("sms")) go(new Intent(Intent.ACTION_SENDTO, Uri.fromParts("smsto", a, null)).putExtra("sms_body", b));
      else if (k.equals("mail")) go(new Intent(Intent.ACTION_SENDTO, Uri.parse("mailto:" + Uri.encode(a, "@") + "?subject=" + Uri.encode(b) + "&body=" + Uri.encode(c))));
      else if (k.equals("timer")) go(new Intent(AlarmClock.ACTION_SET_TIMER).putExtra(AlarmClock.EXTRA_LENGTH, Integer.parseInt(a)).putExtra(AlarmClock.EXTRA_MESSAGE, b).putExtra(AlarmClock.EXTRA_SKIP_UI, true));
      else if (k.equals("torch")) { android.hardware.camera2.CameraManager m = (android.hardware.camera2.CameraManager) getSystemService(CAMERA_SERVICE); for (String x : m.getCameraIdList()) if (Boolean.TRUE.equals(m.getCameraCharacteristics(x).get(android.hardware.camera2.CameraCharacteristics.FLASH_INFO_AVAILABLE))) { m.setTorchMode(x, a.equals("1")); return ""; } return "Máy không có đèn pin."; }
      else if (k.equals("open")) { Intent i = getPackageManager().getLaunchIntentForPackage(a); if (i == null) return "Máy chưa cài app này."; go(i); }
      else return "Việc này chưa làm được."; return ""; } catch (Exception e) { return "Không làm được: " + e.getMessage(); } }
    @JavascriptInterface public String apps() { JSONArray o = new JSONArray(); android.content.pm.PackageManager pm = getPackageManager(); for (android.content.pm.ResolveInfo r : pm.queryIntentActivities(new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER), 0)) o.put(new JSONArray().put(String.valueOf(r.loadLabel(pm))).put(r.activityInfo.packageName)); return o.toString(); }
    @JavascriptInterface public void open(String url) { if (url.startsWith("https://")) try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url))); } catch (Exception e) { js("onToast", "Máy không có trình duyệt."); } }
    @JavascriptInterface public void share(String text) { startActivity(Intent.createChooser(new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text), "Chuyển câu hỏi sang app")); }
    @JavascriptInterface public void pick() { runOnUiThread(new Runnable() { public void run() { startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), 7); } }); }
    @JavascriptInterface public void llm(final int id, final String body) { io.execute(new Runnable() { public void run() {
      try { ensure(); HttpURLConnection c = (HttpURLConnection) new URL("http://127.0.0.1:" + PORT + "/v1/chat/completions").openConnection(Proxy.NO_PROXY); c.setRequestMethod("POST"); c.setDoOutput(true); c.setReadTimeout(600000); c.setRequestProperty("Content-Type", "application/json");
        c.getOutputStream().write(body.getBytes(StandardCharsets.UTF_8)); boolean ok = c.getResponseCode() == 200; js("onLlm", id, ok, read(ok ? c.getInputStream() : c.getErrorStream()));
      } catch (Exception e) { js("onLlm", id, false, String.valueOf(e.getMessage())); } } }); }
    /** Xin quyền thông báo đúng lúc cần (Android 13 trở lên). Trả về false nếu đang bị tắt. */
    @JavascriptInterface public boolean askNotify() { if (Build.VERSION.SDK_INT < 33 || checkSelfPermission("android.permission.POST_NOTIFICATIONS") == 0) return true; runOnUiThread(new Runnable() { public void run() { requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 8); } }); return false; }
    @JavascriptInterface public String load() { try { return read(new FileInputStream(new File(getFilesDir(), "notes.json"))); } catch (IOException e) { return "[]"; } }
    @JavascriptInterface public boolean save(String s) { try { File t = new File(getFilesDir(), "notes.tmp"); FileOutputStream o = new FileOutputStream(t); o.write(s.getBytes(StandardCharsets.UTF_8)); o.getFD().sync(); o.close(); boolean ok = t.renameTo(new File(getFilesDir(), "notes.json")); Alarms.sync(Main.this); return ok; } catch (IOException e) { return false; } }
    @JavascriptInterface public boolean calendar(String title, double ms, boolean allDay) { try { startActivity(new Intent(Intent.ACTION_INSERT).setData(CalendarContract.Events.CONTENT_URI).putExtra("title", title).putExtra("beginTime", (long) ms).putExtra("endTime", (long) ms + 3600000L).putExtra("allDay", allDay)); return true; } catch (Exception e) { return false; } }
  }
}
