"""Yük / performans testi (ek paket gerekmez) — rapor NFR-01 hedefleri: müsaitlik API'si ≤ 400 ms, p95 ≤ 2 sn, 50 eşzamanlı kullanıcı.

Gerçek kullanıcı davranışını taklit eder: herkes giriş yapar, müsaitliğe bakar, hizmet listesini açar ve
bir kısmı randevu alır. Ortalama / %95 / en yavaş yanıt süresi, saniyedeki istek sayısı ve hata oranı yazılır.

Kullanım (sunucu hız sınırı KAPALI başlatılmalı):
    Windows:   set NOVA_DEV=1  &  set NOVA_HIZ_SINIRI=0  &  python calistir.py
    Yeni terminalde:   python betikler/yuk_testi.py http://127.0.0.1:5000 --kullanici 50 --tur 5
Hedefler (rapor NFR): sayfa/API yanıtı p95 < 2 sn; hata oranı %1'in altında; 5xx = 0.
"""
import argparse
import statistics
import sys
import threading
import time

sys.path.insert(0, __import__("os").path.dirname(__file__))
from _istemci import Istemci, bos_saat_bul  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("taban", nargs="?", default="http://127.0.0.1:5000")
ap.add_argument("--kullanici", type=int, default=50, help="aynı anda çalışan sanal kullanıcı sayısı")
ap.add_argument("--tur", type=int, default=5, help="her kullanıcının tekrar sayısı")
ap.add_argument("--p95-hedef", type=float, default=2.0, help="kabul edilen en yüksek p95 yanıt süresi (sn)")
a = ap.parse_args()

olcumler, musaitlik_olcum, kodlar, kilit = [], [], [], threading.Lock()


def olc(c, metot, yol, govde=None, musaitlik=False):
    t = time.perf_counter()
    kod, j, _ = c.istek(metot, yol, govde)
    gecen = time.perf_counter() - t
    with kilit:
        olcumler.append(gecen)
        if musaitlik:
            musaitlik_olcum.append(gecen)
        kodlar.append(kod)
    return kod, j


# Hazırlık: sanal kullanıcıları oluştur (hız sınırı kapalı olmalı)
hazir = Istemci(a.taban)
hazir.giris("ayse.yilmaz@ornek.com")
tarih, saat = bos_saat_bul(hazir, baslangic=5)
tag = str(int(time.time()))[-6:]
kullanicilar = []
print(f"{a.kullanici} sanal kullanıcı hazırlanıyor…")
for i in range(a.kullanici):
    c = Istemci(a.taban)
    e = f"yuk{tag}_{i}@t.test"
    kod, j, _ = c.post("/api/auth/register", {"ad_soyad": f"Yük Testi {i}", "eposta": e, "telefon": f"055{tag}{i:02d}"[:11],
                                           "parola": "Nova2026!", "kvkk_onay": True})
    if kod == 429:
        sys.exit("Sunucuda hız sınırı açık. NOVA_HIZ_SINIRI=0 ile başlatın.")
    if kod != 201:
        sys.exit(f"Kullanıcı oluşturulamadı: {kod} {j}")
    c.giris(e)
    kullanicilar.append(c)


def senaryo(c, no):
    for _ in range(a.tur):
        olc(c, "GET", "/api/services?pageSize=50")
        olc(c, "GET", "/api/experts")
        olc(c, "GET", "/api/campaigns")
        olc(c, "GET", f"/api/availability?serviceIds=6&expertId=1&date={tarih}", musaitlik=True)
        olc(c, "GET", "/api/appointments/mine")
    if no % 5 == 0:                      # her 5 kullanıcıdan biri randevu almaya çalışır (aynı saat -> yalnızca biri alır)
        olc(c, "POST", "/api/appointments", {"serviceIds": [6], "expertId": 1, "date": tarih, "time": saat, "kvkk_onay": True})


print("Yük başlıyor…")
bas = time.perf_counter()
is_parcaciklari = [threading.Thread(target=senaryo, args=(c, i)) for i, c in enumerate(kullanicilar)]
[t.start() for t in is_parcaciklari]
[t.join() for t in is_parcaciklari]
sure = time.perf_counter() - bas

olcumler.sort()
p = lambda y: olcumler[min(len(olcumler) - 1, int(len(olcumler) * y))]
sunucu_hata = sum(1 for k in kodlar if k == 0 or k >= 500)
istemci_hata = sum(1 for k in kodlar if 400 <= k < 500 and k != 409)     # 409 = dolu saat: beklenen iş kuralı
print(f"\nToplam istek      : {len(kodlar)}  ({sure:.1f} sn, {len(kodlar) / sure:.0f} istek/sn)")
print(f"Ortalama yanıt    : {statistics.mean(olcumler) * 1000:.0f} ms")
print(f"Medyan (p50)      : {p(0.50) * 1000:.0f} ms")
print(f"p95               : {p(0.95) * 1000:.0f} ms   (hedef < {a.p95_hedef * 1000:.0f} ms)")
print(f"En yavaş          : {olcumler[-1] * 1000:.0f} ms")
musaitlik_olcum.sort()
mp = musaitlik_olcum[min(len(musaitlik_olcum) - 1, int(len(musaitlik_olcum) * 0.95))] if musaitlik_olcum else 0
print(f"Müsaitlik API p95 : {mp * 1000:.0f} ms   (hedef ≤ 400 ms)")
print(f"Sunucu hatası 5xx : {sunucu_hata}")
print(f"Beklenmeyen 4xx   : {istemci_hata}")
print(f"Başarılı randevu  : {kodlar.count(201)} (aynı saat için en fazla 1 olmalı)")
tamam = sunucu_hata == 0 and istemci_hata == 0 and p(0.95) < a.p95_hedef and mp <= 0.4 and kodlar.count(201) <= 1
print("\nSONUÇ:", "✔ GEÇTİ" if tamam else "✘ KALDI")
sys.exit(0 if tamam else 1)
