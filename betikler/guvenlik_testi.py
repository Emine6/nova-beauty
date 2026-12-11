"""Güvenlik testi (rapor Bölüm 7): SQL enjeksiyonu, XSS, IDOR, yetkisiz erişim, JWT sahteciliği, oturum iptali,
CSRF başlığı, çerez bayrakları, dahili iş ucu, çifte rezervasyon, hız sınırı / hesap kilidi.

Kullanım (önce sunucuyu başlatın; yerelde HTTP kullanıldığı için NOVA_DEV=1 gerekir):
  A) Ana testler (1-8)  -> hız sınırını KAPALI başlatın, çünkü test onlarca hesap açıp giriş yapar:
        Windows:   set NOVA_DEV=1  &  set NOVA_HIZ_SINIRI=0  &  set INTERNAL_JOB_TOKEN=deneme-anahtari  &  python calistir.py
        Yeni terminalde:   python betikler/guvenlik_testi.py http://127.0.0.1:5000
  B) Hız sınırı / kilit testi (9) -> sunucuyu varsayılan ayarla (hız sınırı AÇIK) yeniden başlatın:
        Windows:   set NOVA_DEV=1  &  python calistir.py
        Yeni terminalde:   python betikler/guvenlik_testi.py http://127.0.0.1:5000 --sadece-hiz
Her satır GEÇTİ / KALDI olarak yazılır; en az bir KALDI varsa çıkış kodu 1 olur.
"""
import base64
import json
import os
import re
import sys
import threading
import time
import urllib.parse
import uuid

sys.path.insert(0, os.path.dirname(__file__))
from _istemci import Istemci, bos_saat_bul  # noqa: E402

ARGLAR = [a for a in sys.argv[1:] if not a.startswith("--")]
SADECE_HIZ = "--sadece-hiz" in sys.argv
TABAN = ARGLAR[0] if ARGLAR else "http://127.0.0.1:5000"
sonuclar = []
KOK = os.path.join(os.path.dirname(__file__), "..")


def kontrol(ad, kosul, detay=""):
    sonuclar.append(bool(kosul))
    print(f"  [{'GEÇTİ' if kosul else 'KALDI'}] {ad}" + (f"  -> {detay}" if detay and not kosul else ""))


def baslik(t):
    print(f"\n== {t}")


def hata_kodu(j):
    return j.get("error", {}).get("code") if isinstance(j, dict) else None


def b64(d):
    return base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()


def uye_ol(ad, e, tel):
    c = Istemci(TABAN)
    kod, j, _ = c.post("/api/auth/register", {"ad_soyad": ad, "eposta": e, "telefon": tel, "parola": "Nova2026!", "kvkk_onay": True})
    return c, kod, j


if not SADECE_HIZ:
    uye = Istemci(TABAN)
    uye.giris("ayse.yilmaz@ornek.com")

    baslik("1) Yetkisiz erişim (401) ve rol yetkileri (403) — Bölüm 7.2 RBAC")
    anonim = Istemci(TABAN)
    for yol in ("/api/appointments/mine", "/api/admin/appointments", "/api/admin/analytics/services", "/api/expert/appointments", "/api/users/me"):
        kod, *_ = anonim.get(yol)
        kontrol(f"Giriş yapmadan {yol} -> 401", kod == 401, kod)
    for yol in ("/api/admin/appointments", "/api/admin/members", "/api/expert/appointments"):
        kod, *_ = uye.get(yol)
        kontrol(f"Üye {yol} -> 403", kod == 403, kod)
    ob = Istemci(TABAN)
    ob.giris("onburo@novabeauty.test")
    for yol in ("/api/admin/services", "/api/admin/campaigns", "/api/admin/gallery", "/api/admin/analytics/services", "/api/admin/members", "/api/admin/audit-log"):
        kod, *_ = ob.get(yol)
        kontrol(f"Ön büro {yol} -> 403 (yalnızca yönetici)", kod == 403, kod)
    kod, *_ = ob.get("/api/admin/appointments")
    kontrol("Ön büro /api/admin/appointments -> 200", kod == 200, kod)

    baslik("2) SQL enjeksiyonu (parametreli sorgular)")
    yukler = ["' OR '1'='1", "'; DROP TABLE kullanicilar; --", "\" OR 1=1 --", "1; SELECT pg_sleep(5)", "' UNION SELECT parola_hash FROM kullanicilar --"]
    for y in yukler:
        kod, j, _ = Istemci(TABAN).post("/api/auth/login", {"kimlik": y, "parola": y})
        kontrol(f"Giriş alanında {y[:28]!r} -> 401 (sunucu hatası/giriş yok)", kod in (401, 422, 429), kod)
    for y in yukler[:3]:
        kod, *_ = anonim.get("/api/services?categoryId=" + urllib.parse.quote(y))
        kontrol(f"Filtre parametresinde {y[:20]!r} -> 5xx değil", kod < 500, kod)
        kod, *_ = anonim.get("/api/availability?date=2030-01-01&serviceIds=" + urllib.parse.quote(y))
        kontrol(f"Müsaitlik parametresinde {y[:20]!r} -> 4xx (5xx değil)", 400 <= kod < 500, kod)
    kod, j, _ = Istemci(TABAN).get("/api/services")
    kontrol("Saldırılardan sonra tablolar sağlam (hizmet listesi geliyor)", kod == 200 and j["total"] > 0, kod)

    baslik("3) XSS (zararlı betik saklanır ama HTML olarak çalışmaz)")
    benzersiz = uuid.uuid4().hex[:8]
    xss = f'<img src=x onerror=alert(1)>{benzersiz}'
    tel = "053" + str(int(time.time() * 1000))[-8:]
    kurban, kod, j = uye_ol(xss, f"xss{benzersiz}@t.test", tel)
    kontrol("Kayıt oluşturuldu", kod == 201, f"{kod} {j}")
    kurban.giris(f"xss{benzersiz}@t.test")
    kod, j, b = kurban.get("/api/users/me")
    kontrol("API yanıtı JSON (text/html değil)", "application/json" in (b.get("Content-Type") or ""), b.get("Content-Type"))
    kontrol("X-Content-Type-Options: nosniff var", (b.get("X-Content-Type-Options") or "").lower() == "nosniff")
    kod, _, ana = anonim.get("/")
    csp = ana.get("Content-Security-Policy") or ""
    kontrol("CSP başlığı var ve satır içi betiği engelliyor ('unsafe-inline' script-src'de yok)",
            "script-src" in csp and "'unsafe-inline'" not in csp.split("script-src")[1].split(";")[0], csp[:120])
    kontrol("X-Frame-Options / frame-ancestors ile tıklama hırsızlığı engelli", "frame-ancestors 'none'" in csp)
    riskli = []
    for kok, _, dosyalar in os.walk(os.path.join(KOK, "frontend")):
        if any(x in kok for x in ("node_modules", ".next", os.sep + "out")):
            continue
        for d in dosyalar:
            if d.endswith((".jsx", ".js")):
                ic = open(os.path.join(kok, d), encoding="utf-8").read()
                for m in re.finditer(r"dangerouslySetInnerHTML=\{\{\s*__html:\s*([^}]*)\}\}", ic):
                    if "JSON.stringify" not in m.group(1):          # yalnızca JSON-LD (veri bloğu) için izin var
                        riskli.append(f"{d}: {m.group(1)[:40]}")
    kontrol("Arayüzde kullanıcı verisini HTML olarak basan kod yok (React otomatik kaçış; dangerouslySetInnerHTML yalnız JSON-LD)", not riskli, riskli)

    baslik("4) IDOR (başkasının randevusuna erişim)")
    tarih, saat = bos_saat_bul(uye)
    govde = {"serviceIds": [6], "expertId": 1, "date": tarih, "time": saat, "kvkk_onay": True}
    kod, j, _ = uye.post("/api/appointments", govde)
    kontrol("Üye A randevu oluşturdu", kod == 201, f"{kod} {j}")
    rid = j["randevu"]["randevu_id"] if kod == 201 else 0
    kod, j, _ = kurban.get("/api/appointments/mine")
    kontrol("Üye B, A'nın randevusunu listesinde GÖRMÜYOR", kod == 200 and all(r["randevu_id"] != rid for r in j["items"]))
    kod, *_ = kurban.get(f"/api/appointments/{rid}")
    kontrol("Üye B, A'nın randevusunu GÖRÜNTÜLEYEMİYOR (403)", kod == 403, kod)
    kod, *_ = kurban.post(f"/api/appointments/{rid}/cancel")
    kontrol("Üye B, A'nın randevusunu iptal edemiyor (403/404)", kod in (403, 404), kod)
    kod, *_ = kurban.patch(f"/api/appointments/{rid}/reschedule", {"date": tarih, "time": saat})
    kontrol("Üye B, A'nın randevusunu erteleyemiyor (403/404)", kod in (403, 404), kod)
    kod, j, _ = uye.get("/api/appointments/mine")
    kontrol("A'nın randevusu hâlâ aktif", any(r["randevu_id"] == rid and r["durum"] != "IptalEdildi" for r in j["items"]))
    kod, j, _ = kurban.post("/api/appointments", {**govde, "musteri_id": 1, "uygulanan_fiyat": 1})
    kontrol("Gövdede musteri_id/fiyat göndermek etkisiz (dolu saat 409)", kod == 409 and hata_kodu(j) == "APPOINTMENT_SLOT_UNAVAILABLE", kod)
    uye.post(f"/api/appointments/{rid}/cancel")          # temizlik

    baslik("5) JWT güvenliği ve oturum iptali (ADR-003)")
    jwt = uye.token
    h, p, s = jwt.split(".")
    yuk = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))
    yuk["rol"] = "yonetici"
    sahte = Istemci(TABAN)
    sahte.token = f"{h}.{b64(yuk)}.{s}"
    kod, *_ = sahte.get("/api/admin/summary")
    kontrol("Yükü değiştirilmiş (rol=yonetici) token reddedilir (401)", kod == 401, kod)
    sahte.token = f"{b64({'alg': 'none', 'typ': 'JWT'})}.{b64(yuk)}."
    kod, *_ = sahte.get("/api/admin/summary")
    kontrol("'alg: none' token reddedilir (401)", kod == 401, kod)
    sahte.token = jwt[:-4] + ("AAAA" if not jwt.endswith("AAAA") else "BBBB")
    kod, *_ = sahte.get("/api/appointments/mine")
    kontrol("İmzası bozuk token reddedilir (401)", kod == 401, kod)
    c = Istemci(TABAN)
    kod, j, b = c.post("/api/auth/login", {"kimlik": "ayse.yilmaz@ornek.com", "parola": "Nova2026!"})
    sc = (b.get("Set-Cookie") or "") if b else ""
    kontrol("Yenileme çerezi HttpOnly", "httponly" in sc.lower(), sc[:80])
    kontrol("Yenileme çerezi SameSite=Strict", "samesite=strict" in sc.lower(), sc[:80])
    kontrol("Yenileme token'ı gövdede dönmüyor (yalnızca çerezde)", "refresh" not in json.dumps(j).lower())
    c.token = j["accessToken"]
    kod, j2, _ = c.post("/api/auth/refresh")
    kontrol("Refresh ile yeni erişim token'ı alınıyor (200)", kod == 200 and "accessToken" in j2, kod)
    kod, *_ = c.post("/api/auth/logout")
    kontrol("Çıkış -> 204", kod == 204, kod)
    kod, *_ = c.get("/api/appointments/mine")
    kontrol("Çıkıştan sonra eski token reddedilir (oturum iptal edildi, 401)", kod == 401, kod)
    kod, *_ = c.post("/api/auth/refresh")
    kontrol("Çıkıştan sonra refresh reddedilir (401)", kod == 401, kod)

    baslik("6) CSRF başlığı ve hata biçimi")
    kod, *_ = uye.post("/api/auth/logout", csrf=False)
    kontrol("X-Nova başlığı olmadan POST -> 403", kod == 403, kod)
    kod, j, _ = uye.get("/api/services/999999")
    kontrol("Hata yanıtı rapor biçiminde {error:{code,message,details}}", kod == 404 and set(j.get("error", {})) >= {"code", "message", "details"}, j)
    kod, j, _ = Istemci(TABAN).get("/api/olmayan-uc")
    kontrol("Bilinmeyen uç JSON 404 (HTML/yığın izi sızmıyor)", kod == 404 and isinstance(j, dict) and "Traceback" not in json.dumps(j), kod)

    baslik("7) Dahili iş ucu (Bölüm 3.1: yalnızca iç anahtarla)")
    kod, *_ = anonim.post("/api/internal/jobs/reminders/run")
    kontrol("Anahtarsız çağrı reddedilir (401/403)", kod in (401, 403), kod)
    kod, *_ = uye.post("/api/internal/jobs/reminders/run")
    kontrol("Üye JWT'si ile çağrı reddedilir (401/403)", kod in (401, 403), kod)
    kod, *_ = anonim.istek("POST", "/api/internal/jobs/reminders/run", {}, ek_baslik={"X-Internal-Token": "yanlis"})
    kontrol("Yanlış anahtar reddedilir (403)", kod == 403, kod)
    anahtar = os.environ.get("INTERNAL_JOB_TOKEN")
    if anahtar:
        kod, *_ = anonim.istek("POST", "/api/internal/jobs/reminders/run", {}, ek_baslik={"X-Internal-Token": anahtar})
        kontrol("Doğru anahtarla çağrı kabul edilir (204)", kod == 204, kod)

    baslik("8) Eşzamanlı çifte rezervasyon engeli (30 istek, aynı saat)")
    tarih, saat = bos_saat_bul(uye, baslangic=20)
    uyeler = []
    for i in range(30):
        e = f"yaris{benzersiz}{i}@t.test"
        k, _, _ = uye_ol(f"Yarış Testi {i}", e, "054" + str(int(time.time() * 1000) + i)[-8:])
        uyeler.append((k, e))
    for k, e in uyeler:
        k.giris(e)
    kodlar, kapi = [], threading.Barrier(len(uyeler))

    def dene(k):
        kapi.wait()
        kodlar.append(k.post("/api/appointments", {"serviceIds": [6], "expertId": 1, "date": tarih, "time": saat, "kvkk_onay": True})[0])

    is_parcaciklari = [threading.Thread(target=dene, args=(k,)) for k, _ in uyeler]
    [t.start() for t in is_parcaciklari]
    [t.join() for t in is_parcaciklari]
    kontrol("Tam 1 istek başarılı (201)", kodlar.count(201) == 1, f"201 sayısı={kodlar.count(201)} tüm kodlar={sorted(set(kodlar))}")
    kontrol("Diğerleri 409/429 ile reddedildi (5xx yok)", all(k in (201, 409, 429) for k in kodlar), sorted(set(kodlar)))

else:
    baslik("9) Giriş denemelerinde hız sınırı ve hesap kilidi (kaba kuvvet koruması)")
    c = Istemci(TABAN)
    kodlar = [c.post("/api/auth/login", {"kimlik": "ayse.yilmaz@ornek.com", "parola": "yanlis-parola"})[0] for _ in range(8)]
    kontrol("İlk yanlış denemeler 401 dönüyor", kodlar[0] == 401, kodlar)
    kontrol("Çok sayıda yanlış denemeden sonra 429 dönüyor", 429 in kodlar, sorted(set(kodlar)))
    kod, j, _ = c.post("/api/auth/login", {"kimlik": "ayse.yilmaz@ornek.com", "parola": "Nova2026!"})
    kontrol("Kilitliyken doğru parola bile 429 (RATE_LIMITED)", kod == 429 and hata_kodu(j) == "RATE_LIMITED", f"{kod} {j}")

print("\n" + "=" * 60)
gecen, toplam = sum(sonuclar), len(sonuclar)
print(f"SONUÇ: {gecen}/{toplam} kontrol geçti" + ("  ✔ HEPSİ GEÇTİ" if gecen == toplam else "  ✘ BAŞARISIZ KONTROL VAR"))
sys.exit(0 if gecen == toplam else 1)
