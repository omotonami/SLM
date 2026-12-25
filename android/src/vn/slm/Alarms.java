package vn.slm;
import android.app.*; import android.content.*; import android.os.Build;
import java.io.*; import java.nio.charset.StandardCharsets; import java.util.*;
import org.json.*;

/** Hẹn giờ thông báo cho ghi chú có ngày + giờ. Việc cần nhắc: báo đúng giờ. Lịch hẹn: báo trước 15 phút. */
public class Alarms extends BroadcastReceiver {
  static final String CH = "nhac";
  static JSONArray notes(Context c) { try { InputStream in = new FileInputStream(new File(c.getFilesDir(), "notes.json")); return new JSONArray(Main.read(in)); } catch (Exception e) { return new JSONArray(); } }
  static PendingIntent pi(Context c, int id, String title, String text) { return PendingIntent.getBroadcast(c, id, new Intent(c, Alarms.class).setAction("nhac." + id).addFlags(Intent.FLAG_RECEIVER_FOREGROUND).putExtra("id", id).putExtra("t", title).putExtra("x", text), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE); }

  static synchronized void sync(Context c) {
    AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE); SharedPreferences sp = c.getSharedPreferences("hen", 0);
    Set<String> ids = new HashSet<String>(); JSONArray a = notes(c); long now = System.currentTimeMillis();
    for (int i = 0; i < a.length(); i++) try {
      JSONObject n = a.getJSONObject(i); if (n.optBoolean("done") || n.isNull("date") || n.isNull("time")) continue;
      String[] d = n.getString("date").split("-"), h = n.getString("time").split(":"); Calendar k = Calendar.getInstance();
      k.set(Integer.parseInt(d[0]), Integer.parseInt(d[1]) - 1, Integer.parseInt(d[2]), Integer.parseInt(h[0]), Integer.parseInt(h[1]), 0); k.set(Calendar.MILLISECOND, 0);
      long at = k.getTimeInMillis(); if (at <= now) continue; boolean early = !"reminder".equals(n.optString("type")) && at - 900000L > now; if (early) at -= 900000L;
      int id = n.getInt("id"); PendingIntent p = pi(c, id, n.getString("title"), early ? "Lúc " + n.getString("time") + ", còn 15 phút" : "Đến giờ rồi (" + n.getString("time") + ")");
      try { am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, p); } catch (SecurityException e) { am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, p); }
      ids.add("" + id);
    } catch (Exception e) { /* bỏ qua ghi chú lỗi, vẫn hẹn các ghi chú khác */ }
    // Đặt lời nhắc mới trước (tự ghi đè cái cũ cùng số), rồi mới hủy cái không còn dùng: app bị tắt giữa chừng cũng không mất lời nhắc
    for (String s : sp.getStringSet("ids", new HashSet<String>())) if (!ids.contains(s)) am.cancel(pi(c, Integer.parseInt(s), "", ""));
    sp.edit().putStringSet("ids", ids).commit(); android.util.Log.i("slm", "da hen " + ids);
  }
  /** Kênh thông báo (API 26) gọi qua reflection vì SDK dựng app là API 23. */
  static void channel(Context c) { try { Class<?> k = Class.forName("android.app.NotificationChannel"); Object o = k.getConstructor(String.class, CharSequence.class, int.class).newInstance(CH, "Nhắc việc", 4); k.getMethod("enableVibration", boolean.class).invoke(o, true); NotificationManager.class.getMethod("createNotificationChannel", k).invoke(c.getSystemService(Context.NOTIFICATION_SERVICE), o); } catch (Exception e) { android.util.Log.e("slm", "channel", e); } }

  @Override public void onReceive(Context c, Intent i) {
    if (!i.hasExtra("id")) { sync(c); return; }            // khởi động lại máy, đổi giờ, cập nhật app
    channel(c); Notification.Builder b = new Notification.Builder(c); try { Notification.Builder.class.getMethod("setChannelId", String.class).invoke(b, CH); } catch (Exception e) { android.util.Log.e("slm", "setChannelId", e); }
    b.setSmallIcon(R.drawable.nhac).setContentTitle(i.getStringExtra("t")).setContentText(i.getStringExtra("x")).setAutoCancel(true).setShowWhen(true).setCategory("reminder")
      .setContentIntent(PendingIntent.getActivity(c, 0, new Intent(c, Main.class), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
    ((NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE)).notify(i.getIntExtra("id", 0), b.build());
  }
}
