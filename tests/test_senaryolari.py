"""Rapordaki doğrulama senaryolarını otomatik sınar (Ödev 3 Bölüm 8.3 TC-01 … TC-08 dahil).

Çalıştırma:   python -m unittest tests.test_senaryolari -v

Her test, rapordaki bir gereksinime (FR/NFR/US/TC) karşılık gelir; docstring'inde belirtilmiştir.
Test, gerçek veritabanına DOKUNMAZ: geçici bir klasörde kendi veritabanını kurar.

PostgreSQL ile çalıştırmak için (ayrı, boş bir TEST veritabanı gerekir; içindeki her şey SİLİNİR):
    set NOVA_TEST_PG=nova_test_db        (Windows)      /      export NOVA_TEST_PG=nova_test_db   (Mac/Linux)
    python -m unittest tests.test_senaryolari -v
Bağlantı bilgileri DB_HOST / DB_PORT / DB_USERNAME / DB_PASSWORD ortam değişkenlerinden (veya .env'den) okunur.
"""
import os
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta

_GECICI = tempfile.mkdtemp(prefix="nova_test_")
os.environ.update(NOVA_VERI_DIR=_GECICI, NOVA_DB=os.path.join(_GECICI, "test.db"), NOVA_HIZ_SINIRI="0",
                  NOVA_ISLER="0", NOVA_SENKRON="1", NOVA_DEV="1", INTERNAL_JOB_TOKEN="test-ic-anahtar",
                  NOVA_ON_YUZ=os.path.join(_GECICI, "yok"))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_PG_TEST = os.environ.get("NOVA_TEST_PG")
if _PG_TEST:
    if _PG_TEST in ("nova_beauty_db", "postgres"):
        raise SystemExit("NOVA_TEST_PG gerçek veritabanı olamaz: testler içindeki tabloları siler. Ayrı bir test veritabanı kullanın.")
    os.environ.update(DB_CONNECTION="pgsql", DB_DATABASE=_PG_TEST)
else:
    os.environ["DB_CONNECTION"] = "sqlite"

from nova import ayarlar, bildirim, create_app, isler, randevu_motoru as rm, zaman          # noqa: E402
from nova.db import baglan                                                                  # noqa: E402
from nova.guvenlik import jwt_uret, oturum_olustur, parola_hashle                           # noqa: E402
from nova.hatalar import Cakisma, IsKurali, Yasak                                           # noqa: E402

H = {"X-Nova": "1"}
PAROLA = "Nova2026!"
if _PG_TEST:                                        # test veritabanını sıfırla
    _c = baglan()
    _c.execute("DROP SCHEMA public CASCADE")
    _c.execute("CREATE SCHEMA public")
    _c.close()
APP = create_app()


class Istemci:
    """Flask test istemcisi + Bearer token. Her isteğe CSRF başlığını ve Authorization'ı kendisi ekler."""

    def __init__(self, token=None):
        self.c, self.token = APP.test_client(), token

    def _kw(self, kw):
        basliklar = {} if kw.pop("csrf", True) is False else dict(H)
        bearer = kw.pop("bearer", True)
        if self.token and bearer:
            basliklar["Authorization"] = "Bearer " + self.token
        basliklar.update(kw.pop("headers", {}))
        return dict(kw, headers=basliklar)

    def get(self, *a, **k):
        return self.c.get(*a, **self._kw(k))

    def post(self, *a, **k):
        return self.c.post(*a, **self._kw(k))

    def put(self, *a, **k):
        return self.c.put(*a, **self._kw(k))

    def patch(self, *a, **k):
        return self.c.patch(*a, **self._kw(k))

    def delete(self, *a, **k):
        return self.c.delete(*a, **self._kw(k))


def sorgu(sql, *par):
    con = baglan()
    try:
        return con.execute(sql, par).fetchall()
    finally:
        con.close()


def sonraki_gun(n=1, gun_no=None):
    """Testlerin birbirine karışmaması için her `n` için FARKLI bir gün döner.

    gun_no verilirse: bugünden en az n hafta sonraki o haftanın günü (1=Pzt ... 7=Paz).
    verilmezse: yarından sonraki n. "Çarşamba-Pazar" günü (üç uzman da çalışır, 90 günlük ufkun içinde kalır).
    """
    if gun_no:
        d = zaman.bugun() + timedelta(days=7 * n)
        while d.isoweekday() != gun_no:
            d += timedelta(days=1)
        return d
    d, sayac = zaman.bugun() + timedelta(days=2), 0
    while True:
        if d.isoweekday() >= 3:
            sayac += 1
            if sayac == n:
                return d
        d += timedelta(days=1)


def istemci(kimlik=None):
    """Gerçek giriş yapar (parola doğrulama + JWT + oturum kaydı)."""
    c = Istemci()
    if kimlik:
        r = c.post("/api/auth/login", json={"kimlik": kimlik, "parola": PAROLA}, bearer=False)
        assert r.status_code == 200, r.json
        c.token = r.json["accessToken"]
    return c


def uye_olustur(ad, tel, eposta=None):
    con = baglan()
    kid = con.execute("INSERT INTO kullanicilar (rol_id, ad_soyad, eposta, telefon, parola_hash, kvkk_onay_tarihi) "
                      "VALUES (1,?,?,?,?,?)", (ad, eposta or f"{tel}@t.test", tel, _HASH, zaman.iso(zaman.simdi()))).lastrowid
    con.close()
    return kid


def oturum(kid):
    """Hızlı test için oturumu doğrudan kurar (giriş ekranının bcrypt/scrypt maliyetini 100 kez ödememek için)."""
    con = baglan()
    rol = con.execute("SELECT r.rol_adi FROM kullanicilar k JOIN roller r ON r.rol_id=k.rol_id WHERE k.kullanici_id=?", (kid,)).fetchone()[0]
    oid, _ = oturum_olustur(con, kid)
    con.close()
    return Istemci(jwt_uret(kid, rol, oid))


_HASH = parola_hashle(PAROLA)
HYDRA = 6          # HydraFacial MD Cilt Yenileme (60 dk, yalnızca Selin)
LAZER = 1          # Buz Başlıklı Tüm Vücut Lazer (45 dk, yalnızca Selin)


def rez(c, tarih, saat, hizmet=(HYDRA,), uzman=1, **ek):
    return c.post("/api/appointments", json={"serviceIds": list(hizmet), "expertId": uzman, "date": str(tarih),
                                             "time": saat, "kvkk_onay": True, **ek})


def musait(c, gun, hizmet=HYDRA, uzman=1):
    return [x["saat"] for x in c.get(f"/api/availability?serviceIds={hizmet}&expertId={uzman}&date={gun}").json["slotlar"]]


def hata_kodu(r):
    return r.json["error"]["code"]


class Senaryolar(unittest.TestCase):

    # ------------------------------------------------------------ üyelik ve oturum (ADR-003)
    def test_01_kayit_kvkk_zorunlu_ve_tekrar_engeli(self):
        """FR-13/15, NFR-09, TC-08: KVKK onayı olmadan sunucu kaydı reddeder, kullanıcı oluşmaz; aynı e-posta/telefon 409."""
        c = Istemci()
        govde = {"ad_soyad": "Yeni Üye", "telefon": "0533 111 22 33", "eposta": "yeni@ornek.com", "parola": "uzunparola1"}
        r = c.post("/api/auth/register", json=govde)
        self.assertEqual((r.status_code, hata_kodu(r)), (422, "VALIDATION_ERROR"))
        self.assertEqual(sorgu("SELECT COUNT(*) n FROM kullanicilar WHERE eposta='yeni@ornek.com'")[0]["n"], 0)
        r = c.post("/api/auth/register", json={**govde, "kvkk_onay": True})
        self.assertEqual(r.status_code, 201, r.json)
        k = sorgu("SELECT * FROM kullanicilar WHERE eposta='yeni@ornek.com'")[0]
        self.assertTrue(k["kvkk_onay_tarihi"])                      # zaman damgası saklandı
        self.assertNotIn("uzunparola1", k["parola_hash"])           # parola açık metin değil
        self.assertEqual(k["telefon"], "05331112233")               # normalleştirildi
        self.assertEqual(c.post("/api/auth/register", json={**govde, "kvkk_onay": True}).status_code, 409)
        self.assertEqual(c.post("/api/auth/register", json={**govde, "kvkk_onay": True, "parola": "kisa"}).status_code, 422)

    def test_02_giris_jwt_hatali_parola_ve_csrf_basligi(self):
        """US-02, ADR-003: giriş JWT + HttpOnly refresh çerezi döner; yanlış parola 401; CSRF başlığı yoksa 403."""
        c = Istemci()
        r = c.post("/api/auth/login", json={"kimlik": "ayse.yilmaz@ornek.com", "parola": "yanlis"})
        self.assertEqual((r.status_code, hata_kodu(r)), (401, "UNAUTHORIZED"))
        self.assertIn("hatalı", r.json["error"]["message"])
        self.assertEqual(c.post("/api/auth/login", json={"kimlik": "a", "parola": "b"}, csrf=False).status_code, 403)
        r = c.post("/api/auth/login", json={"kimlik": "0532 410 22 11", "parola": PAROLA})          # telefonla giriş
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json["accessToken"].count("."), 2)                                       # header.payload.imza
        sc = r.headers.get("Set-Cookie", "").lower()
        self.assertIn("httponly", sc)
        self.assertIn("samesite=strict", sc)
        self.assertNotIn("passw", str(r.json).lower())

    def test_03_oturum_30_dakika_hareketsizlikte_biter(self):
        """NFR-02, ADR-003: 30 dk hareketsizlikte JWT süresi dolmasa bile oturum kaydı nedeniyle 401; refresh de reddedilir."""
        c = istemci("ayse.yilmaz@ornek.com")
        self.assertEqual(c.get("/api/appointments/mine").status_code, 200)
        eski = zaman.iso(zaman.simdi() - timedelta(minutes=31))
        con = baglan()
        con.execute("UPDATE oturumlar SET son_etkinlik_zamani=? WHERE kullanici_id=(SELECT kullanici_id FROM kullanicilar "
                    "WHERE eposta='ayse.yilmaz@ornek.com')", (eski,))
        con.close()
        self.assertEqual(c.get("/api/appointments/mine").status_code, 401)
        self.assertEqual(c.post("/api/auth/refresh").status_code, 401)

    def test_04_refresh_rotasyonu_ve_logout(self):
        """ADR-003: refresh token döner (eski geçersiz olur); çıkış oturumu iptal eder; token'ın kendisi değil özeti saklanır."""
        c = Istemci()
        r = c.post("/api/auth/login", json={"kimlik": "elif.demir@ornek.com", "parola": PAROLA})
        c.token = r.json["accessToken"]
        eski_cerez = c.c.get_cookie("nb_refresh", path="/api/auth").value if hasattr(c.c, "get_cookie") else None
        self.assertTrue(eski_cerez)
        self.assertNotIn(eski_cerez, " ".join(str(x[0]) for x in sorgu("SELECT refresh_token_hash FROM oturumlar")))   # ham token yok
        r2 = c.post("/api/auth/refresh")
        self.assertEqual(r2.status_code, 200)
        c.token = r2.json["accessToken"]
        yeni_cerez = c.c.get_cookie("nb_refresh", path="/api/auth").value
        self.assertNotEqual(eski_cerez, yeni_cerez)
        eski = APP.test_client()
        eski.set_cookie("nb_refresh", eski_cerez, path="/api/auth")
        self.assertEqual(eski.post("/api/auth/refresh", headers=H).status_code, 401)            # eski token artık geçersiz
        self.assertEqual(c.post("/api/auth/refresh", csrf=False).status_code, 403)               # CSRF başlığı şart
        self.assertEqual(c.post("/api/auth/logout").status_code, 204)
        self.assertEqual(c.get("/api/appointments/mine").status_code, 401)                       # iptal edilen oturum
        self.assertEqual(c.post("/api/auth/refresh").status_code, 401)

    def test_05_jwt_sahteciligi_ve_sure(self):
        """Bölüm 7.1/7.5: imzası bozuk, 'alg: none' ya da süresi dolmuş token reddedilir."""
        c = istemci("ayse.yilmaz@ornek.com")
        bozuk = c.token[:-3] + ("AAA" if not c.token.endswith("AAA") else "BBB")
        self.assertEqual(Istemci(bozuk).get("/api/appointments/mine").status_code, 401)
        import base64, json
        b = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()
        yuk = json.loads(base64.urlsafe_b64decode(c.token.split(".")[1] + "=="))
        yuk["rol"] = "yonetici"                                                  # yetki yükseltme denemesi
        self.assertEqual(Istemci(f"{b({'alg': 'none', 'typ': 'JWT'})}.{b(yuk)}.").get("/api/admin/summary").status_code, 401)
        self.assertEqual(Istemci(f"{c.token.split('.')[0]}.{b(yuk)}.{c.token.split('.')[2]}").get("/api/admin/summary").status_code, 401)
        con = baglan()
        oid = con.execute("SELECT oturum_id FROM oturumlar ORDER BY oturum_id DESC LIMIT 1").fetchone()[0]
        con.close()
        sure_dolmus = jwt_uret(1, "uye", oid, omur_dk=-1)
        self.assertEqual(Istemci(sure_dolmus).get("/api/appointments/mine").status_code, 401)

    def test_06_sifre_sifirlama_tek_kullanimlik(self):
        """FR-13: e-posta ile şifre sıfırlama (202); bağlantı bir kez kullanılabilir."""
        uye_olustur("Sıfırla", "05330000444", "sifirla@ornek.com")
        c = Istemci()
        r = c.post("/api/auth/password-reset", json={"eposta": "sifirla@ornek.com"})
        self.assertEqual(r.status_code, 202)
        self.assertEqual(c.post("/api/auth/password-reset", json={"eposta": "yok@ornek.com"}).json, r.json)   # hesap sızdırmaz
        self.assertEqual(c.post("/api/auth/password-reset", json={"eposta": "gecersiz"}).status_code, 400)
        with open(os.path.join(_GECICI, "giden_postalar.log"), encoding="utf-8") as f:
            token = f.read().rsplit("token=", 1)[1].split()[0]
        self.assertEqual(c.post("/api/auth/password-reset/confirm", json={"token": token, "yeni_parola": "YeniParola99"}).status_code, 200)
        self.assertEqual(c.post("/api/auth/login", json={"kimlik": "sifirla@ornek.com", "parola": "YeniParola99"}).status_code, 200)
        self.assertEqual(c.post("/api/auth/password-reset/confirm", json={"token": token, "yeni_parola": "BaskaParola99"}).status_code, 400)

    def test_07_ardisik_hatali_giriste_gecici_kilit(self):
        """Bölüm 7.1: 5 hatalı denemeden sonra hesap geçici kilitlenir (doğru parola bile 429)."""
        uye_olustur("Kilit Deneme", "05330000555", "kilit@ornek.com")
        ayarlar.HIZ_SINIRI_ACIK = True
        try:
            c = Istemci()
            kodlar = [c.post("/api/auth/login", json={"kimlik": "kilit@ornek.com", "parola": "yanlis"}).status_code for _ in range(5)]
            self.assertEqual(kodlar, [401] * 5)
            r = c.post("/api/auth/login", json={"kimlik": "kilit@ornek.com", "parola": PAROLA})
            self.assertEqual((r.status_code, hata_kodu(r)), (429, "RATE_LIMITED"))
        finally:
            ayarlar.HIZ_SINIRI_ACIK = False

    # ------------------------------------------------------------ yetki (Bölüm 7.2)
    def test_10_rol_izolasyonu_401_403(self):
        """NFR-02: /api/admin/* oturumsuz 401, üye ve uzman 403; randevu oluşturma ziyaretçi 401, uzman 403."""
        self.assertEqual(Istemci().get("/api/admin/appointments").status_code, 401)
        self.assertEqual(istemci("ayse.yilmaz@ornek.com").get("/api/admin/appointments").status_code, 403)
        self.assertEqual(istemci("selin.kaya@novabeauty.test").get("/api/admin/services").status_code, 403)
        self.assertEqual(istemci("yonetici@novabeauty.test").get("/api/admin/appointments").status_code, 200)
        self.assertEqual(rez(Istemci(), sonraki_gun(), "10:00").status_code, 401)
        self.assertEqual(rez(istemci("selin.kaya@novabeauty.test"), sonraki_gun(), "10:00").status_code, 403)

    def test_11_uzman_yalniz_kendi_takvimini_gorur(self):
        """FR-16, Bölüm 7.2: uzman yalnızca kendisine atanmış seansları görür (salt okunur); başkasının randevusu 403."""
        c = istemci("selin.kaya@novabeauty.test")
        r = c.get("/api/expert/appointments?from=2020-01-01&to=2099-01-01")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json["randevular"])
        self.assertTrue(all(x["uzman_ad"] == "Selin Kaya" for x in r.json["randevular"]))
        self.assertNotIn("musteri_telefon", r.json["randevular"][0])
        self.assertEqual(c.post("/api/appointments/1/cancel").status_code, 403)       # uzman değiştiremez
        ece = sorgu("SELECT randevu_id FROM randevular WHERE uzman_id=3 LIMIT 1")[0][0]
        self.assertEqual(c.get(f"/api/appointments/{ece}").status_code, 403)          # başka uzmanın seansı
        kendi = sorgu("SELECT randevu_id FROM randevular WHERE uzman_id=1 LIMIT 1")[0][0]
        self.assertEqual(c.get(f"/api/appointments/{kendi}").status_code, 200)

    def test_12_on_buro_yetkileri(self):
        """Bölüm 7.2: ön büro takvim, manuel randevu, vardiya/izin yönetir; hizmet/kampanya/galeri/analiz/üye ve uzman profili yöneticiye ait."""
        ob = istemci("onburo@novabeauty.test")
        for yol in ("/api/admin/appointments", "/api/admin/summary", "/api/admin/experts", "/api/admin/notifications/failed",
                    "/api/admin/experts/1/shifts"):
            self.assertEqual(ob.get(yol).status_code, 200, yol)
        gun = sonraki_gun(30)
        govde = {"ad_soyad": "Ön Büro Müşterisi", "telefon": "0555 111 22 33", "serviceIds": [HYDRA], "expertId": 1,
                 "date": str(gun), "time": "15:00"}
        self.assertEqual(ob.post("/api/admin/appointments", json=govde).status_code, 201)
        self.assertEqual(ob.post("/api/admin/experts/1/leaves", json={"baslangic_tarihi": str(gun + timedelta(days=40)),
                                                                      "bitis_tarihi": str(gun + timedelta(days=41))}).status_code, 201)
        for yol in ("/api/admin/services", "/api/admin/campaigns", "/api/admin/gallery", "/api/admin/analytics/services",
                    "/api/admin/members", "/api/admin/audit-log"):
            self.assertEqual(ob.get(yol).status_code, 403, yol)
        self.assertEqual(ob.patch("/api/admin/services/1", json={"fiyat": 1}).status_code, 403)
        self.assertEqual(ob.put("/api/admin/experts/1", json={"unvan": "x"}).status_code, 403)
        yon = istemci("yonetici@novabeauty.test")
        for yol in ("/api/admin/services", "/api/admin/analytics/services", "/api/admin/members", "/api/admin/audit-log"):
            self.assertEqual(yon.get(yol).status_code, 200, yol)
        self.assertEqual(yon.get("/api/admin/appointments").status_code, 200)

    def test_13_profil_guncelleme(self):
        """M2: kullanıcı kendi ad/e-posta/telefonunu günceller; rol değiştirilemez; çakışan e-posta 409."""
        kid = uye_olustur("Profil Deneme", "05380000001", "profil1@t.test")
        uye_olustur("Başka Üye", "05380000002", "profil2@t.test")
        c = oturum(kid)
        self.assertEqual(Istemci().get("/api/users/me").status_code, 401)
        self.assertEqual(c.get("/api/users/me").json["kullanici"]["eposta"], "profil1@t.test")
        r = c.patch("/api/users/me", json={"ad_soyad": "Yeni Ad", "telefon": "0538 000 00 09", "rol": "yonetici"})
        self.assertEqual(r.status_code, 200, r.json)
        self.assertEqual((r.json["kullanici"]["ad_soyad"], r.json["kullanici"]["telefon"], r.json["kullanici"]["rol"]),
                         ("Yeni Ad", "05380000009", "uye"))
        self.assertEqual(c.patch("/api/users/me", json={"eposta": "profil2@t.test"}).status_code, 409)
        self.assertEqual(c.patch("/api/users/me", json={"eposta": "gecersiz"}).status_code, 422)
        self.assertEqual(c.patch("/api/users/me", json={"ad_soyad": "Yeni Ad"}, csrf=False).status_code, 403)
        self.assertEqual(c.get("/api/admin/members").status_code, 403)

    def test_14_profil_parola_degistirme(self):
        """M2: parola değişimi mevcut parolayı ister; diğer oturumlar kapanır; yeni parolayla giriş yapılır."""
        kid = uye_olustur("Parola Deneme", "05380000003", "parola1@t.test")
        c, diger = oturum(kid), oturum(kid)
        self.assertEqual(c.patch("/api/users/me", json={"mevcut_parola": "yanlis", "yeni_parola": "YeniParola2026!"}).status_code, 403)
        self.assertEqual(c.patch("/api/users/me", json={"mevcut_parola": PAROLA, "yeni_parola": "kisa"}).status_code, 422)
        self.assertEqual(c.patch("/api/users/me", json={"mevcut_parola": PAROLA, "yeni_parola": "YeniParola2026!"}).status_code, 200)
        self.assertEqual(diger.get("/api/users/me").status_code, 401)           # başka cihazdaki oturum düştü
        self.assertEqual(c.get("/api/users/me").status_code, 200)
        a = Istemci()
        self.assertEqual(a.post("/api/auth/login", json={"kimlik": "parola1@t.test", "parola": PAROLA}).status_code, 401)
        self.assertEqual(a.post("/api/auth/login", json={"kimlik": "parola1@t.test", "parola": "YeniParola2026!"}).status_code, 200)

    # ------------------------------------------------------------ katalog, hata biçimi, sayfalama
    def test_15_katalog_kategori_sayfalama_ve_hata_bicimi(self):
        """FR-01/02, Bölüm 3.1-3.2: kategoriler, sayfalı hizmet listesi, 404 ve hata JSON biçimi."""
        c = Istemci()
        kat = c.get("/api/categories").json
        self.assertEqual(len(kat), 6)
        r = c.get("/api/services?pageSize=10&page=2").json
        self.assertEqual((r["page"], r["pageSize"], r["total"], len(r["items"])), (2, 10, 28, 10))
        ilk_kat = c.get(f"/api/services?categoryId={kat[0]['kategori_id']}").json
        self.assertEqual(ilk_kat["total"], 5)
        self.assertEqual(c.get("/api/services?featured=1").json["total"], 4)
        d = c.get("/api/services/6").json
        self.assertTrue(d["sss"] and d["yasal_uyari"] and d["kategori_adi"])
        r404 = c.get("/api/services/9999")
        self.assertEqual(r404.status_code, 404)
        self.assertEqual(set(r404.json["error"]), {"code", "message", "details"})           # Bölüm 3.2 biçimi
        self.assertEqual(c.get("/api/services?page=0").status_code, 422)
        self.assertEqual(len(c.get("/api/experts").json["items"]), 3)
        self.assertEqual(c.get("/api/experts/1").json["ad_soyad"], "Selin Kaya")
        self.assertEqual(c.get("/api/experts/999").status_code, 404)
        self.assertIn(HYDRA, [h["hizmet_id"] for h in c.get("/api/experts/1/services").json])
        self.assertEqual(c.get("/api/health").json["durum"], "ok")

    # ------------------------------------------------------------ müsaitlik ve kayıt
    def test_20_musaitlik_vardiya_mola_ve_sure(self):
        """FR-11, US-05, TC-05: 60 dk'lık işlem öğle molasına (13:00) taşan saatlerde sunulmaz; kapalı gün boş."""
        c = Istemci()
        gun = sonraki_gun(2)
        saatler = musait(c, gun)
        self.assertIn("09:30", saatler)
        self.assertIn("12:00", saatler)          # 12:00-13:00 sığar
        self.assertNotIn("12:30", saatler)       # 12:30-13:30 mola ile çakışır
        self.assertNotIn("13:00", saatler)
        self.assertIn("14:00", saatler)
        self.assertIn("18:30", saatler)          # 18:30-19:30 vardiya bitişine kadar sığar
        self.assertNotIn("19:00", saatler)       # 19:00-20:00 vardiya dışı
        pazartesi = sonraki_gun(2, 1)
        self.assertEqual(musait(c, pazartesi), [])
        self.assertEqual(musait(c, zaman.bugun() - timedelta(days=1)), [])
        gunler = c.get(f"/api/availability/days?serviceIds={HYDRA}&expertId=1&month={gun:%Y-%m}").json["gunler"]
        self.assertTrue(gunler[str(gun)])
        if f"{pazartesi:%Y-%m}" == f"{gun:%Y-%m}":
            self.assertFalse(gunler[str(pazartesi)])
        self.assertEqual(c.get("/api/availability?serviceIds=6&expertId=1").status_code, 400)          # date eksik
        self.assertEqual(c.get("/api/availability?date=2026-01-01").status_code, 400)                  # serviceIds eksik

    def test_21_randevu_olusturma_onay_ve_mesaj(self):
        """FR-12, FR-22, US-07: kayıt Onaylandi başlar, 12 haneli referans, bildirim kuyruğa yazılır ve gönderilir."""
        c = istemci("ayse.yilmaz@ornek.com")
        gun = sonraki_gun(3)
        r = rez(c, gun, "10:00", note="Hafif alerjim var")
        self.assertEqual(r.status_code, 201, r.json)
        rv = r.json["randevu"]
        self.assertEqual(rv["durum"], "Onaylandi")
        self.assertRegex(rv["referans_kodu"], r"^NB-\d{4}-\d{4}$")
        self.assertEqual((len(rv["referans_kodu"]), rv["bitis_saati"]), (12, "11:00"))
        self.assertIn("Başarıyla", r.json["mesaj"])
        b = sorgu("SELECT * FROM bildirim_kuyrugu WHERE randevu_id=?", rv["randevu_id"])
        self.assertEqual(len(b), 1)
        self.assertEqual(b[0]["durum"], "Gonderildi")                  # NOVA_SENKRON=1 -> hemen işlendi
        with open(os.path.join(_GECICI, "sms_gonderilenler.log"), encoding="utf-8") as f:
            self.assertIn(rv["referans_kodu"], f.read())
        saatler = musait(c, gun)
        self.assertNotIn("10:00", saatler)
        self.assertNotIn("09:30", saatler)       # 09:30-10:30, 10:00-11:00 ile çakışır
        self.assertNotIn("10:30", saatler)
        self.assertIn("11:00", saatler)          # hemen ardından olan serbest
        self.assertEqual(c.get(f"/api/appointments/{rv['randevu_id']}").json["referans_kodu"], rv["referans_kodu"])

    def test_22_kvkk_onayi_olmadan_randevu_yok(self):
        """US-06: KVKK kutusu işaretsizse sunucu kaydı oluşturmaz."""
        c = istemci("ayse.yilmaz@ornek.com")
        r = c.post("/api/appointments", json={"serviceIds": [HYDRA], "expertId": 1, "date": str(sonraki_gun(4)), "time": "10:00"})
        self.assertEqual(r.status_code, 422)
        self.assertIn("KVKK", r.json["error"]["message"])

    def test_23_dolu_saat_ve_ust_uste_binme_reddedilir(self):
        """FR-12, US-07: aynı saat ve çakışan saat aralığı 409 APPOINTMENT_SLOT_UNAVAILABLE; alternatif saatler önerilir."""
        gun = sonraki_gun(5)
        a, b = istemci("ayse.yilmaz@ornek.com"), istemci("merve.ozturk@ornek.com")
        self.assertEqual(rez(a, gun, "11:00").status_code, 201)
        r = rez(b, gun, "11:00")
        self.assertEqual((r.status_code, hata_kodu(r)), (409, "APPOINTMENT_SLOT_UNAVAILABLE"))
        self.assertIn("az önce doldu", r.json["error"]["message"])
        self.assertTrue(r.json["error"]["alternatifler"])
        self.assertEqual(rez(b, gun, "11:30").status_code, 409)      # 11:00-12:00 ile çakışır
        self.assertEqual(rez(b, gun, "10:30").status_code, 409)
        self.assertEqual(rez(b, gun, "12:00").status_code, 201)      # hemen ardından olan serbest

    def test_24_fark_etmez_en_az_yuklu_uzmani_atar(self):
        """FR-11: 'Fark Etmez' -> müsait olan ve o gün seans yükü en az uzman atanır."""
        con = baglan()
        con.execute("INSERT INTO uzman_hizmetleri VALUES (2, 10) ON CONFLICT DO NOTHING")
        con.execute("INSERT INTO uzman_hizmetleri VALUES (1, 10) ON CONFLICT DO NOTHING")
        con.close()
        gun = sonraki_gun(6)
        c = istemci("ayse.yilmaz@ornek.com")
        r1 = rez(c, gun, "10:00", hizmet=(10,), uzman=0)
        self.assertEqual(r1.status_code, 201, r1.json)
        ilk = r1.json["randevu"]["uzman_id"]
        r2 = rez(c, gun, "15:00", hizmet=(10,), uzman=0)
        self.assertEqual(r2.status_code, 201)
        self.assertNotEqual(r2.json["randevu"]["uzman_id"], ilk)
        self.assertEqual(rez(c, gun, "10:00", hizmet=(10,), uzman=0).status_code, 201)
        self.assertEqual(rez(c, gun, "10:00", hizmet=(10,), uzman=0).status_code, 409)

    def test_25_coklu_hizmet_toplam_sure_ve_fiyat(self):
        """FR-10: çoklu hizmetin toplam süresi/tutarı hesaplanır; yalnızca hepsini veren uzman seçilebilir."""
        c = istemci("merve.ozturk@ornek.com")
        gun = sonraki_gun(7)
        r = c.get(f"/api/availability?serviceIds={HYDRA},{LAZER}&expertId=1&date={gun}").json
        self.assertEqual((r["toplam_sure_dk"], r["toplam_fiyat"]), (105, 4250))
        self.assertEqual(c.get(f"/api/availability?serviceIds={HYDRA},{LAZER}&expertId=2&date={gun}").status_code, 422)
        self.assertEqual([u["ad_soyad"] for u in c.get(f"/api/experts?serviceIds={HYDRA},{LAZER}").json["items"]], ["Selin Kaya"])
        ok = rez(c, gun, "10:00", hizmet=(HYDRA, LAZER))
        self.assertEqual((ok.status_code, ok.json["randevu"]["bitis_saati"], ok.json["randevu"]["uygulanan_fiyat"]), (201, "11:45", 4250))

    def test_26_istemcinin_fiyat_ve_sure_degeri_dikkate_alinmaz(self):
        """Bölüm 3.2: fiyat/süre sunucuda okunur; istemci başka kullanıcı kimliği, fiyat veya süre gönderse de yok sayılır."""
        a = istemci("bilge.celik@ornek.com")
        gun = sonraki_gun(25)
        r = rez(a, gun, "10:00", musteri_id=1, fiyat=1, uygulanan_fiyat=1, sure_dk=5)
        self.assertEqual(r.status_code, 201)
        self.assertEqual((r.json["randevu"]["uygulanan_fiyat"], r.json["randevu"]["uygulanan_sure_dk"]), (1850, 60))
        self.assertEqual(sorgu("SELECT k.eposta FROM randevular r JOIN kullanicilar k ON k.kullanici_id=r.musteri_id "
                               "WHERE r.randevu_id=?", r.json["randevu"]["randevu_id"])[0][0], "bilge.celik@ornek.com")

    # ------------------------------------------------------------ eşzamanlılık (NFR-03, TC-01)
    def test_30_yuz_esZamanli_istek_tek_kayit(self):
        """NFR-03 / TC-01: 100 eşzamanlı istek, aynı uzman+saat -> yalnızca 1 kayıt (201), 99 ret (409)."""
        gun = sonraki_gun(8)
        kimlikler = [uye_olustur(f"Eş Zamanlı {i}", f"0540000{i:04d}") for i in range(100)]
        sonuc, bariyer = [], threading.Barrier(100)

        def dene(kid):
            c = oturum(kid)
            bariyer.wait()
            sonuc.append(rez(c, gun, "10:00").status_code)

        is_parcalari = [threading.Thread(target=dene, args=(k,)) for k in kimlikler]
        [t.start() for t in is_parcalari]
        [t.join() for t in is_parcalari]
        self.assertEqual(sonuc.count(201), 1, sonuc)
        self.assertEqual(sonuc.count(409), 99, sonuc)
        self.assertEqual(sorgu("SELECT COUNT(*) n FROM randevular WHERE randevu_tarihi=? AND baslangic_saati='10:00' "
                               "AND uzman_id=1", str(gun))[0]["n"], 1)

    def test_31_esZamanli_karisik_saatlerde_cakisma_olmaz(self):
        """Eşzamanlı, kısmen çakışan saat istekleri: onaylananlar arasında HİÇ çakışma olmamalı."""
        gun = sonraki_gun(9)
        saatler = ["09:30", "10:00", "10:30", "11:00", "11:30", "12:00", "14:00", "14:30", "15:00", "15:30"] * 5
        kimlikler = [uye_olustur(f"Karışık {i}", f"0541000{i:04d}") for i in range(len(saatler))]
        bariyer = threading.Barrier(len(saatler))

        def dene(kid, saat):
            c = oturum(kid)
            bariyer.wait()
            rez(c, gun, saat)

        t = [threading.Thread(target=dene, args=(k, s)) for k, s in zip(kimlikler, saatler)]
        [x.start() for x in t]
        [x.join() for x in t]
        satirlar = sorgu("SELECT baslangic_saati, bitis_saati FROM randevular WHERE uzman_id=1 AND randevu_tarihi=? "
                         "AND durum NOT IN ('IptalEdildi','Gelmedi') ORDER BY baslangic_saati", str(gun))
        self.assertGreaterEqual(len(satirlar), 3)
        aralik = [(zaman.dk(r["baslangic_saati"]), zaman.dk(r["bitis_saati"])) for r in satirlar]
        for (b1, e1), (b2, e2) in zip(aralik, aralik[1:]):
            self.assertLessEqual(e1, b2, f"çakışma: {aralik}")

    # ------------------------------------------------------------ iptal / erteleme / 12 saat / IDOR
    def _hazir(self, gun_farki, saat="10:00", uye="ayse.yilmaz@ornek.com", simdi=None):
        """Doğrudan motor üzerinden randevu kurar; `simdi` ile zamanı taklit ederiz."""
        con = baglan()
        k = con.execute("SELECT kullanici_id FROM kullanicilar WHERE eposta=?", (uye,)).fetchone()[0]
        gun = sonraki_gun(gun_farki)
        ozet = rm.randevu_olustur(con, musteri_id=k, hizmet_idleri=[HYDRA], uzman_id=1, tarih=str(gun), saat=saat, simdi=simdi)
        con.close()
        return ozet, gun, k

    def test_40_on_iki_saat_kurali(self):
        """FR-14, TC-02, TC-03: 12 saatten az kala iptal reddedilir (+ salon telefonu); 12 saat veya fazlasında iptal olur, saat açılır."""
        ozet, gun, k = self._hazir(10, "10:00")
        baslangic = zaman.ayristir_zaman(str(gun), "10:00")
        aktor = {"rol": "uye", "kullanici_id": k}
        con = baglan()
        with self.assertRaises(Cakisma) as e:
            rm.randevu_iptal(con, ozet["randevu_id"], aktor, simdi=baslangic - timedelta(hours=11))        # TC-02: 11 saat kala
        self.assertEqual(e.exception.kod_adi, "CANCELLATION_WINDOW_CLOSED")
        self.assertIn("12 saatten az", e.exception.mesaj)
        self.assertIn("+90", e.exception.mesaj)
        with self.assertRaises(Cakisma):
            rm.randevu_ertele(con, ozet["randevu_id"], aktor, str(gun), "14:00", simdi=baslangic - timedelta(hours=5))
        r = rm.randevu_iptal(con, ozet["randevu_id"], aktor, simdi=baslangic - timedelta(hours=12, minutes=1))   # TC-03
        self.assertEqual(r["durum"], "IptalEdildi")
        con.close()
        self.assertEqual(sorgu("SELECT bildirim_turu FROM bildirim_kuyrugu WHERE randevu_id=? ORDER BY 1", ozet["randevu_id"])[0][0], "Iptal")
        self.assertEqual(rez(istemci("merve.ozturk@ornek.com"), gun, "10:00").status_code, 201)      # saat yeniden alınabildi

    def test_41_iptal_ve_erteleme_http_uclari(self):
        """Bölüm 3.1: cancel 204, reschedule 200, tekrar iptal 409; ertelemede eski saat açılır, durum Onaylandi'ya döner."""
        c = istemci("ayse.yilmaz@ornek.com")
        gun = sonraki_gun(11)
        rid = rez(c, gun, "15:00").json["randevu"]["randevu_id"]
        con = baglan()
        con.execute("UPDATE randevular SET durum='HatirlatmaGonderildi' WHERE randevu_id=?", (rid,))
        con.close()
        r = c.patch(f"/api/appointments/{rid}/reschedule", json={"date": str(gun), "time": "16:30"})
        self.assertEqual(r.status_code, 200, r.json)
        self.assertEqual((r.json["randevu"]["baslangic_saati"], r.json["randevu"]["durum"]), ("16:30", "Onaylandi"))
        saatler = musait(c, gun)
        self.assertIn("15:00", saatler)
        self.assertNotIn("16:30", saatler)
        self.assertEqual(c.patch(f"/api/appointments/{rid}/reschedule", json={"date": str(gun), "time": "11:11"}).status_code, 409)
        slotlar = c.get(f"/api/appointments/{rid}/availability?date={gun}").json["slotlar"]
        self.assertIn("16:30", [s["saat"] for s in slotlar])                  # kendi saati ertelemede boş sayılır
        self.assertEqual(c.post(f"/api/appointments/{rid}/cancel").status_code, 204)
        r2 = c.post(f"/api/appointments/{rid}/cancel")
        self.assertEqual((r2.status_code, hata_kodu(r2)), (409, "INVALID_STATUS_TRANSITION"))
        self.assertIn("15:00", musait(c, gun))

    def test_42_idor_baska_uyenin_randevusu_403(self):
        """NFR-10, TC-04: üye, randevu_id değiştirerek başkasının randevusunu görüntüleyemez/iptal/erteleyemez; listede de görünmez."""
        ozet, gun, _ = self._hazir(12, "10:00", "ayse.yilmaz@ornek.com")
        rid = ozet["randevu_id"]
        diger = istemci("merve.ozturk@ornek.com")
        self.assertEqual(diger.get(f"/api/appointments/{rid}").status_code, 403)
        self.assertEqual(diger.post(f"/api/appointments/{rid}/cancel").status_code, 403)
        self.assertEqual(diger.patch(f"/api/appointments/{rid}/reschedule", json={"date": str(gun), "time": "12:00"}).status_code, 403)
        self.assertEqual(diger.get(f"/api/appointments/{rid}/availability?date={gun}").status_code, 403)
        self.assertEqual(diger.get("/api/appointments/999999").status_code, 404)
        self.assertNotIn(ozet["referans_kodu"], [x["referans_kodu"] for x in diger.get("/api/appointments/mine").json["items"]])
        self.assertIn(ozet["referans_kodu"], [x["referans_kodu"] for x in istemci("ayse.yilmaz@ornek.com").get("/api/appointments/mine").json["items"]])
        self.assertEqual(sorgu("SELECT durum FROM randevular WHERE randevu_id=?", rid)[0][0], "Onaylandi")
        self.assertEqual(istemci("onburo@novabeauty.test").get(f"/api/appointments/{rid}").status_code, 200)   # personel görebilir

    # ------------------------------------------------------------ yönetici durum geçişleri
    def test_50_durum_gecisleri(self):
        """FR-17, US-11: geçerli geçişler çalışır; Tamamlandi -> IptalEdildi engellenir; Gelmedi 20 dk kuralı."""
        ozet, gun, _ = self._hazir(13, "10:00")
        con = baglan()
        rid = ozet["randevu_id"]
        baslangic = zaman.ayristir_zaman(str(gun), "10:00")
        with self.assertRaises(IsKurali):
            rm.durum_degistir(con, rid, "Gelmedi", simdi=baslangic + timedelta(minutes=19))
        with self.assertRaises(IsKurali):
            rm.durum_degistir(con, rid, "Tamamlandi")
        self.assertEqual(rm.durum_degistir(con, rid, "Islemde")["durum"], "Islemde")
        self.assertEqual(rm.durum_degistir(con, rid, "Tamamlandi")["durum"], "Tamamlandi")
        with self.assertRaises(IsKurali) as e:
            rm.durum_degistir(con, rid, "IptalEdildi")
        self.assertEqual(e.exception.kod_adi, "INVALID_STATUS_TRANSITION")
        o2, g2, _ = self._hazir(14, "10:00")
        b2 = zaman.ayristir_zaman(str(g2), "10:00")
        self.assertEqual(rm.durum_degistir(con, o2["randevu_id"], "Gelmedi", simdi=b2 + timedelta(minutes=20))["durum"], "Gelmedi")
        con.close()
        yon = istemci("yonetici@novabeauty.test")
        o3, _, _ = self._hazir(15, "10:00")
        self.assertEqual(yon.patch(f"/api/admin/appointments/{o3['randevu_id']}/status", json={"status": "Islemde"}).status_code, 200)
        self.assertEqual(yon.patch(f"/api/admin/appointments/{o3['randevu_id']}/status", json={"status": "Onaylandi"}).status_code, 422)
        self.assertEqual(yon.patch("/api/admin/appointments/999999/status", json={"status": "Islemde"}).status_code, 404)

    def test_51_manuel_randevu(self):
        """FR-18, US-12: yönetici/ön büro telefonla gelen danışana randevu ekler; dolu saate eklenemez."""
        c = istemci("yonetici@novabeauty.test")
        gun = sonraki_gun(16)
        govde = {"ad_soyad": "Telefonla Arayan", "telefon": "0555 000 11 22", "serviceIds": [HYDRA], "expertId": 1,
                 "date": str(gun), "time": "11:00"}
        r = c.post("/api/admin/appointments", json=govde)
        self.assertEqual(r.status_code, 201, r.json)
        self.assertEqual((r.json["randevu"]["durum"], r.json["randevu"]["kaynak"]), ("Onaylandi", "manuel"))
        self.assertEqual(c.post("/api/admin/appointments", json=govde).status_code, 409)
        self.assertEqual(rez(istemci("ayse.yilmaz@ornek.com"), gun, "11:00").status_code, 409)         # web'den aynı saat alınamaz
        self.assertEqual(Istemci().post("/api/auth/login", json={"kimlik": "05550001122", "parola": "!"}).status_code, 401)   # misafir hesaba giriş yok
        liste = c.get(f"/api/admin/appointments?date={gun}&pageSize=5").json
        self.assertEqual((liste["page"], liste["pageSize"]), (1, 5))
        self.assertGreaterEqual(liste["total"], 1)

    # ------------------------------------------------------------ fiyat ve geçmiş koruması
    def test_60_fiyat_degisimi_eski_randevulari_etkilemez(self):
        """FR-20, TC-07, US-12: fiyat güncellemesi yalnızca yeni randevulara yansır; negatif fiyat reddedilir; silme mantıksal."""
        ozet, gun, _ = self._hazir(17, "10:00")
        eski = ozet["uygulanan_fiyat"]
        yon = istemci("yonetici@novabeauty.test")
        self.assertEqual(yon.patch(f"/api/admin/services/{HYDRA}", json={"fiyat": 2500}).status_code, 200)
        self.assertEqual(sorgu("SELECT uygulanan_fiyat FROM randevular WHERE randevu_id=?", ozet["randevu_id"])[0][0], eski)
        self.assertEqual(sorgu("SELECT uygulanan_fiyat FROM randevu_hizmetleri WHERE randevu_id=?", ozet["randevu_id"])[0][0], eski)
        yeni = rez(istemci("merve.ozturk@ornek.com"), gun, "12:00")
        self.assertEqual(yeni.json["randevu"]["uygulanan_fiyat"], 2500)
        self.assertEqual(yon.patch(f"/api/admin/services/{HYDRA}", json={"fiyat": -5}).status_code, 422)
        yon.patch(f"/api/admin/services/{HYDRA}", json={"fiyat": 1850})
        self.assertEqual(yon.delete("/api/admin/services/24").status_code, 204)               # mantıksal pasifleştirme
        self.assertFalse(sorgu("SELECT aktif_mi FROM hizmetler WHERE hizmet_id=24")[0][0])
        self.assertNotIn(24, [x["hizmet_id"] for x in Istemci().get("/api/services").json["items"]])
        self.assertEqual(Istemci().get("/api/services/24").status_code, 404)
        yon.patch("/api/admin/services/24", json={"aktif_mi": True})
        yeni_h = yon.post("/api/admin/services", json={"kategori_id": 1, "hizmet_adi": "Test Hizmeti", "sure_dk": 30, "fiyat": 100})
        self.assertEqual(yeni_h.status_code, 201)
        self.assertEqual(yon.post("/api/admin/services", json={"kategori_id": 999, "hizmet_adi": "X", "sure_dk": 30, "fiyat": 1}).status_code, 422)

    def test_61_kampanya_kurallari(self):
        """FR-04: süresi dolan kampanya görünmez ve kullanılamaz; yüzde indirim uygulanır; paket kampanyası paket ister."""
        pub = Istemci()
        self.assertNotIn("Yaz Fırsatı (süresi doldu)", [k["kampanya_adi"] for k in pub.get("/api/campaigns").json])
        kamp = {k["kampanya_adi"]: k["kampanya_id"] for k in sorgu("SELECT kampanya_id, kampanya_adi FROM kampanyalar")}
        c = istemci("elif.demir@ornek.com")
        gun = sonraki_gun(18)
        self.assertEqual(rez(c, gun, "10:00", campaignId=kamp["Yaz Fırsatı (süresi doldu)"]).status_code, 422)
        r = rez(c, gun, "10:00", campaignId=kamp["Hoş Geldin Fırsatı"])
        self.assertEqual(r.json["randevu"]["uygulanan_fiyat"], round(1850 * 0.85, 2))
        self.assertEqual(rez(c, gun, "14:00", campaignId=kamp["Gelin Paketi Fırsatı"]).status_code, 422)
        r = rez(c, gun, "10:00", hizmet=(25,), uzman=3, campaignId=kamp["Gelin Paketi Fırsatı"])
        self.assertEqual((r.status_code, r.json["randevu"]["uygulanan_fiyat"]), (201, 8900))
        yon = istemci("yonetici@novabeauty.test")
        yeni = yon.post("/api/admin/campaigns", json={"kampanya_adi": "Test", "indirim_orani": 10,
                                                      "baslangic_tarihi": "2026-01-01", "bitis_tarihi": "2025-01-01"})
        self.assertEqual(yeni.status_code, 422)

    def test_62_galeri_kvkk_kontrolu(self):
        """FR-21: yayın onayı olmayan görsel kaydedilemez ve API'den asla çıkmaz."""
        yon = istemci("yonetici@novabeauty.test")
        govde = {"kategori_id": 2, "once_resim": "/img/galeri/1_once.svg", "sonra_resim": "/img/galeri/1_sonra.svg"}
        self.assertEqual(yon.post("/api/admin/gallery", json=govde).status_code, 422)
        self.assertEqual(yon.post("/api/admin/gallery", json={**govde, "musteri_yayin_onayi": "true"}).status_code, 422)
        self.assertEqual(yon.post("/api/admin/gallery", json={**govde, "once_resim": "javascript:alert(1)", "musteri_yayin_onayi": True}).status_code, 422)
        con = baglan()
        gid = con.execute("INSERT INTO galeri_gorselleri (kategori_id, once_resim, sonra_resim, musteri_yayin_onayi) "
                          "VALUES (2,'/uploads/gizli_o.png','/uploads/gizli_s.png',FALSE)").lastrowid
        con.close()
        self.assertNotIn(gid, [g["gorsel_id"] for g in Istemci().get("/api/gallery").json])
        self.assertEqual(yon.post("/api/admin/gallery", json={**govde, "musteri_yayin_onayi": True}).status_code, 201)

    def test_63_vardiya_mola_izin(self):
        """FR-19, TC-05: izin dönemi günü tamamen kapatır; mola ve vardiya değişince saatler güncellenir."""
        ob, uye = istemci("onburo@novabeauty.test"), Istemci()
        gun = sonraki_gun(19)
        r = ob.post("/api/admin/experts/1/leaves", json={"baslangic_tarihi": str(gun), "bitis_tarihi": str(gun), "aciklama": "Rapor"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(musait(uye, gun), [])                                       # izinli gün: hiç saat yok
        self.assertEqual(ob.delete(f"/api/admin/leaves/{r.json['izin_id']}").status_code, 204)
        self.assertIn("10:00", musait(uye, gun))
        self.assertEqual(ob.post("/api/admin/experts/1/leaves", json={"baslangic_tarihi": str(gun), "bitis_tarihi": "2000-01-01"}).status_code, 422)
        # vardiya ve mola: o gün 10:00-16:00, 12:00-13:00 mola
        gun2 = sonraki_gun(20)
        eski = ob.get("/api/admin/experts/1/shifts").json
        yeni = {"shifts": [{"gun": gun2.isoweekday(), "baslangic_saati": "10:00", "bitis_saati": "16:00"}],
                "breaks": [{"gun": gun2.isoweekday(), "baslangic_saati": "12:00", "bitis_saati": "13:00"}]}
        self.assertEqual(ob.put("/api/admin/experts/1/shifts", json=yeni).status_code, 200)
        saatler = musait(uye, gun2)
        self.assertEqual((saatler[0], saatler[-1]), ("10:00", "15:00"))
        self.assertNotIn("11:30", saatler)                                           # 11:30-12:30 moladan taşar
        self.assertIn("13:00", saatler)
        kotu = {"shifts": [{"gun": 3, "baslangic_saati": "10:00", "bitis_saati": "12:00"}],
                "breaks": [{"gun": 3, "baslangic_saati": "11:00", "bitis_saati": "14:00"}]}
        self.assertEqual(ob.put("/api/admin/experts/1/shifts", json=kotu).status_code, 422)   # mola vardiya dışına taşıyor
        ob.put("/api/admin/experts/1/shifts", json={"shifts": eski["shifts"], "breaks": [
            {k: m[k] for k in ("gun", "baslangic_saati", "bitis_saati")} for m in eski["breaks"]]})

    # ------------------------------------------------------------ otomasyon
    def test_70_hatirlatma_24_saat_once(self):
        """FR-23: 24 saat kala hatırlatma gider, durum HatirlatmaGonderildi olur; ikinci kez gönderilmez."""
        con = baglan()
        ozet, gun, k = self._hazir(21, "10:00", simdi=zaman.simdi() - timedelta(days=3))
        rid = ozet["randevu_id"]
        bas = zaman.ayristir_zaman(str(gun), "10:00")
        self.assertEqual(isler.hatirlatmalari_tara(con, bas - timedelta(hours=25)), 0)
        self.assertEqual(sorgu("SELECT durum FROM randevular WHERE randevu_id=?", rid)[0][0], "Onaylandi")
        isler.hatirlatmalari_tara(con, bas - timedelta(hours=23, minutes=59))
        self.assertEqual(sorgu("SELECT durum FROM randevular WHERE randevu_id=?", rid)[0][0], "HatirlatmaGonderildi")
        self.assertEqual(len(sorgu("SELECT 1 FROM bildirim_kuyrugu WHERE randevu_id=? AND bildirim_turu='Hatirlatma_24sa'", rid)), 1)
        isler.hatirlatmalari_tara(con, bas - timedelta(hours=20))
        self.assertEqual(len(sorgu("SELECT 1 FROM bildirim_kuyrugu WHERE randevu_id=? AND bildirim_turu='Hatirlatma_24sa'", rid)), 1)
        b2 = zaman.ayristir_zaman(str(sonraki_gun(22)), "10:00")
        o2, _, _ = self._hazir(22, "10:00", simdi=b2 - timedelta(hours=10))
        isler.hatirlatmalari_tara(con, b2 - timedelta(hours=5))
        self.assertEqual(sorgu("SELECT durum FROM randevular WHERE randevu_id=?", o2["randevu_id"])[0][0], "Onaylandi")
        con.close()

    def test_71_bildirim_yeniden_deneme_ve_uyari(self):
        """FR-24, TC-06: servis kesintisinde randevu korunur; 5 dk arayla en fazla 3 deneme; sonra yönetim panelinde uyarı."""
        os.environ["NOVA_SMS_FAIL"] = "1"
        try:
            ozet, gun, _ = self._hazir(23, "10:00")
            rid = ozet["randevu_id"]
            self.assertEqual(sorgu("SELECT durum FROM randevular WHERE randevu_id=?", rid)[0][0], "Onaylandi")   # randevu geçerli
            b = lambda: sorgu("SELECT durum d, deneme_sayisi n, son_hata h, sonraki_deneme_zamani s FROM bildirim_kuyrugu WHERE randevu_id=?", rid)[0]
            self.assertEqual((b()["d"], b()["n"]), ("Bekliyor", 1))
            self.assertIn("simülasyon", b()["h"])
            self.assertTrue(b()["s"])                                       # sonraki deneme zamanı = +5 dk yazıldı
            con = baglan()
            t0 = zaman.simdi()
            bildirim.kuyrugu_isle(con, t0 + timedelta(minutes=2))
            self.assertEqual(b()["n"], 1)                                   # 5 dk dolmadı -> denenmedi
            bildirim.kuyrugu_isle(con, t0 + timedelta(minutes=6))
            self.assertEqual((b()["d"], b()["n"]), ("Bekliyor", 2))
            bildirim.kuyrugu_isle(con, t0 + timedelta(minutes=12))
            self.assertEqual((b()["d"], b()["n"]), ("Basarisiz", 3))
            bildirim.kuyrugu_isle(con, t0 + timedelta(minutes=30))
            self.assertEqual(b()["n"], 3)
            yon = istemci("yonetici@novabeauty.test")
            self.assertGreaterEqual(yon.get("/api/admin/summary").json["basarisiz_bildirim"], 1)
            self.assertIn(rid, [x["randevu_id"] for x in yon.get("/api/admin/notifications/failed").json["items"]])
        finally:
            os.environ["NOVA_SMS_FAIL"] = "0"
        bid = sorgu("SELECT bildirim_id FROM bildirim_kuyrugu WHERE randevu_id=?", rid)[0][0]
        self.assertEqual(yon.post(f"/api/admin/notifications/{bid}/retry").status_code, 200)
        self.assertEqual(b()["d"], "Gonderildi")

    def test_72_gece_isleri_kampanya_ve_anonimlestirme(self):
        """FR-21 + NFR-09: süresi dolan kampanya pasife alınır; 12 ay hareketsiz hesap anonimleşir, notlar silinir."""
        con = baglan()
        eski = uye_olustur("Eski Müşteri", "05360000001", "eski@ornek.com")
        con.execute("UPDATE kullanicilar SET olusturma_tarihi='2024-01-01 10:00:00' WHERE kullanici_id=?", (eski,))
        con.execute("INSERT INTO randevular (referans_kodu, musteri_id, uzman_id, randevu_tarihi, baslangic_saati, "
                    "bitis_saati, uygulanan_fiyat, uygulanan_sure_dk, musteri_notu, durum, olusturma_tarihi) "
                    "VALUES ('NB-2024-0001',?,1,'2024-02-01','10:00','11:00',1850,60,'alerji notu','Tamamlandi','2024-01-20 10:00:00')", (eski,))
        yeni = uye_olustur("Yeni Müşteri", "05360000002", "yenimus@ornek.com")
        sonuc = isler.gunluk_isler(con, zaman.simdi())
        self.assertGreaterEqual(sonuc["anonimlestirilen_hesap"], 1)
        self.assertGreaterEqual(sonuc["pasife_alinan_kampanya"], 1)
        k = con.execute("SELECT * FROM kullanicilar WHERE kullanici_id=?", (eski,)).fetchone()
        self.assertEqual((k["ad_soyad"], bool(k["aktif_mi"])), ("Anonim Üye", False))
        self.assertNotIn("eski@ornek.com", k["eposta"])
        self.assertIsNone(con.execute("SELECT musteri_notu FROM randevular WHERE referans_kodu='NB-2024-0001'").fetchone()[0])
        self.assertEqual(con.execute("SELECT ad_soyad FROM kullanicilar WHERE kullanici_id=?", (yeni,)).fetchone()[0], "Yeni Müşteri")
        con.close()

    def test_73_dahili_is_ucu_korumali(self):
        """Bölüm 3.1: /api/internal/jobs/reminders/run herkese açık değil: kimliksiz 401, yanlış token 403, doğru token 204."""
        c = Istemci()
        self.assertEqual(c.post("/api/internal/jobs/reminders/run").status_code, 401)
        self.assertEqual(c.post("/api/internal/jobs/reminders/run", headers={"X-Internal-Token": "yanlis"}).status_code, 403)
        self.assertEqual(istemci("yonetici@novabeauty.test").post("/api/internal/jobs/reminders/run").status_code, 401)   # kullanıcı JWT'si yetmez
        self.assertEqual(c.post("/api/internal/jobs/reminders/run", headers={"X-Internal-Token": "test-ic-anahtar"}).status_code, 204)

    # ------------------------------------------------------------ analiz, üyeler, denetim
    def test_80_analiz_ve_bos_arali(self):
        """US-15: en çok talep gören hizmetler ve üye-işlem listesi; veri yoksa boş sonuç."""
        yon = istemci("yonetici@novabeauty.test")
        r = yon.get("/api/admin/analytics/services").json
        self.assertTrue(r["veri_var"])
        self.assertTrue(r["en_cok"][0]["adet"] >= r["en_cok"][-1]["adet"])
        self.assertTrue(r["uye_islem"])
        self.assertFalse(yon.get("/api/admin/analytics/services?from=2001-01-01&to=2001-02-01").json["veri_var"])

    def test_81_pasif_uye_giris_yapamaz_ve_randevulari_acilir(self):
        """R-07: yönetici hesabı pasife alınca giriş ve açık oturum engellenir, yaklaşan randevuları iptal olur."""
        kid = uye_olustur("Kötü Niyetli", "05370000001", "kotu@ornek.com")
        gun = sonraki_gun(24)
        c = oturum(kid)
        self.assertEqual(rez(c, gun, "10:00").status_code, 201)
        yon = istemci("yonetici@novabeauty.test")
        self.assertEqual(yon.patch(f"/api/admin/members/{kid}", json={"aktif_mi": False}).status_code, 200)
        self.assertEqual(c.get("/api/appointments/mine").status_code, 401)
        self.assertEqual(Istemci().post("/api/auth/login", json={"kimlik": "kotu@ornek.com", "parola": PAROLA}).status_code, 401)
        self.assertEqual(rez(istemci("ayse.yilmaz@ornek.com"), gun, "10:00").status_code, 201)

    def test_82_denetim_kaydi(self):
        """Bölüm 7.3: kritik işlemler denetim kaydına yazılır; parola/token yazılmaz."""
        yon = istemci("yonetici@novabeauty.test")
        yon.patch(f"/api/admin/services/{LAZER}", json={"fiyat": 2400})
        kayit = yon.get("/api/admin/audit-log?pageSize=200").json
        islemler = {k["islem"] for k in kayit["items"]}
        self.assertTrue({"kullanici.giris", "hizmet.guncelle", "randevu.olustur"} <= islemler, islemler)
        metin = str(kayit["items"]).lower()
        self.assertNotIn(PAROLA.lower(), metin)
        self.assertNotIn("eyj", metin)                                 # JWT içeriği yok

    def test_83_sema_rapor_tablolari(self):
        """Ödev 3 Bölüm 4: raporda adı geçen tüm tablolar ve temel alanlar mevcut; roller doğru."""
        self.assertEqual([r["rol_adi"] for r in sorgu("SELECT rol_adi FROM roller ORDER BY rol_id")], ["uye", "uzman", "on_buro", "yonetici"])
        sut = lambda t: {r[0] for r in sorgu("SELECT column_name FROM information_schema.columns WHERE table_name = ?", t)} if _PG_TEST \
            else {r["name"] for r in sorgu(f"PRAGMA table_info({t})")}
        beklenen = {
            "kullanicilar": {"kullanici_id", "rol_id", "ad_soyad", "telefon", "eposta", "parola_hash", "kvkk_onay_tarihi", "aktif_mi", "son_etkinlik_zamani", "olusturma_tarihi"},
            "uzmanlar": {"uzman_id", "kullanici_id", "unvan", "deneyim_yili", "uzmanlik_alanlari", "aktif_mi"},
            "kategoriler": {"kategori_id", "kategori_adi", "aktif_mi"},
            "hizmetler": {"hizmet_id", "kategori_id", "hizmet_adi", "aciklama", "sure_dk", "fiyat", "one_cikan_mi", "aktif_mi"},
            "uzman_vardiyalari": {"vardiya_id", "uzman_id", "gun", "baslangic_saati", "bitis_saati"},
            "uzman_molalari": {"mola_id", "uzman_id", "gun", "baslangic_saati", "bitis_saati"},
            "uzman_izinleri": {"izin_id", "uzman_id", "baslangic_tarihi", "bitis_tarihi", "aciklama"},
            "randevular": {"randevu_id", "musteri_id", "uzman_id", "randevu_tarihi", "baslangic_saati", "bitis_saati", "durum",
                           "musteri_notu", "uygulanan_fiyat", "uygulanan_sure_dk", "referans_kodu", "olusturma_tarihi"},
            "randevu_hizmetleri": {"randevu_id", "hizmet_id", "uygulanan_fiyat", "uygulanan_sure_dk"},
            "kampanyalar": {"kampanya_id", "kampanya_adi", "indirim_orani", "baslangic_tarihi", "bitis_tarihi", "aktif_mi"},
            "galeri_gorselleri": {"gorsel_id", "kategori_id", "once_resim", "sonra_resim", "musteri_yayin_onayi", "aktif_mi"},
            "bildirim_kuyrugu": {"bildirim_id", "randevu_id", "kanal", "mesaj", "durum", "deneme_sayisi", "sonraki_deneme_zamani",
                                 "son_hata", "olusturma_tarihi", "gonderim_tarihi"},
            "oturumlar": {"oturum_id", "kullanici_id", "refresh_token_hash", "son_etkinlik_zamani", "sona_erme_zamani", "iptal_tarihi"},
        }
        for tablo, alanlar in beklenen.items():
            self.assertTrue(alanlar <= sut(tablo), f"{tablo}: eksik alan {alanlar - sut(tablo)}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
