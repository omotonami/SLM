package vn.slm;
import java.util.*;

/** Chấm điểm đoạn văn từ danh sách nén (giống kb.candidates bên Python). Không phụ thuộc Android để thử được trên máy tính. */
public class Rank {
  final double[] sc; Rank(int n) { sc = new double[n + 1]; }
  void add(byte[] p, double idf) { int i = 0, d = 0; while (i < p.length) { int n = 0, s = 0, c; do { c = p[i++] & 255; n |= (c & 127) << s; s += 7; } while (c > 127); d += n; sc[d] += idf * (p[i++] & 255); } }
  int[] top(int k) {
    PriorityQueue<Integer> q = new PriorityQueue<Integer>(k + 1, new Comparator<Integer>() { public int compare(Integer a, Integer b) { int c = Double.compare(sc[a], sc[b]); return c != 0 ? c : b.compareTo(a); } });
    for (int d = 1; d < sc.length; d++) if (sc[d] > 0) { q.add(d); if (q.size() > k) q.poll(); }
    int[] r = new int[q.size()]; for (int i = r.length - 1; i >= 0; i--) r[i] = q.poll(); return r;
  }
}
