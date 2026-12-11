"""Rapordaki doğrulama senaryolarını otomatik sınar.

Çalıştırma:   python -m unittest tests.test_senaryolari -v

Her test, rapordaki bir gereksinime (FR/NFR/US) karşılık gelir; docstring'inde belirtilmiştir.
Test, gerçek veritabanına DOKUNMAZ: geçici bir klasörde kendi veritabanını kurar.
"""
import os
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta

_GECICI = tempfile.mkdtemp(prefix="nova_test_")
os.environ.update(NOVA_VERI_DIR=_GECICI, NOVA_DB=os.path.join(_GECICI, "test.db"), NOVA_HIZ_SINIRI="0",
                  NOVA_ISLER="0", NOVA_SENKRON="1", NOVA_DEV="1")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nova import bildirim, create_app, isler, randevu_motoru as rm, zaman          # noqa: E402
from nova.db import baglan                                                         # noqa: E402
from nova.guvenlik import parola_hashle                                            # noqa: E402
from nova.hatalar import Cakisma, IsKurali, Yasak                                  # noqa: E402

H = {"X-Nova": "1"}
PAROLA = "Nova2026!"
APP = create_app()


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
    c = APP.test_client()
    if kimlik:
        r = c.post("/api/auth/giris", json={"kimlik": kimlik, "parola": PAROLA}, headers=H)
        assert r.status_code == 200, r.json
    return c


def uye_olustur(ad, tel, eposta=None):
    con = baglan()
    kid = con.execute("INSERT INTO kullanicilar (rol_id, ad_soyad, eposta, telefon, parola_hash, kvkk_onay_tarihi) "
                      "VALUES (1,?,?,?,?,?)", (ad, eposta or f"{tel}@t.test", tel, _HASH, zaman.iso(zaman.simdi()))).lastrowid
    con.close()
    return kid


def oturum(kid):
    """Hızlı test için oturumu doğrudan kurar (giriş ekranının scrypt maliyetini 100 kez ödememek için)."""
    c = APP.test_client()
    with c.session_transaction() as s:
        s["kid"], s["son"] = kid, __import__("time").time()
    return c


_HASH = parola_hashle(PAROLA)
HYDRA = 6          # HydraFacial MD Cilt Yenileme (60 dk, yalnızca Selin)
LAZER = 1          # Buz Başlıklı Tüm Vücut Lazer (45 dk, yalnızca Selin)


def rez(c, tarih, saat, hizmet=(HYDRA,), uzman=1, **ek):
    return c.post("/api/randevular", headers=H, json={"hizmet_idleri": list(hizmet), "uzman_id": uzman, "tarih": str(tarih),
                                                      "saat": saat, "kvkk_onay": True, **ek})


class Senaryolar(unittest.TestCase):

    # ------------------------------------------------------------ üyelik
    def test_01_kayit_kvkk_zorunlu_ve_tekrar_engeli(self):
        """FR-13/15, NFR-09, US-01: KVKK onayı olmadan sunucu kaydı reddeder (422); aynı e-posta/telefon 409."""
        c = APP.test_client()
        govde = {"ad_soyad": "Yeni Üye", "telefon": "0533 111 22 33", "eposta": "yeni@ornek.com", "parola": "uzunparola1"}
        self.assertEqual(c.post("/api/auth/kayit", json=govde, headers=H).status_code, 422)
        self.assertEqual(sorgu("SELECT COUNT(*) n FROM kullanicilar WHERE eposta='yeni@ornek.com'")[0]["n"], 0)
        r = c.post("/api/auth/kayit", json={**govde, "kvkk_onay": True}, headers=H)
        self.assertEqual(r.status_code, 201, r.json)
        k = sorgu("SELECT * FROM kullanicilar WHERE eposta='yeni@ornek.com'")[0]
        self.assertTrue(k["kvkk_onay_tarihi"])                      # zaman damgası saklandı
        self.assertNotIn("uzunparola1", k["parola_hash"])           # parola açık metin değil
        self.assertEqual(k["telefon"], "05331112233")               # normalleştirildi
        r = c.post("/api/auth/kayit", json={**govde, "kvkk_onay": True}, headers=H)
        self.assertEqual(r.status_code, 409)
        self.assertEqual(c.post("/api/auth/kayit", json={**govde, "kvkk_onay": True, "parola": "kisa"}, headers=H).status_code, 422)

    def test_02_giris_hatali_parola_ve_csrf_basligi(self):
        """US-02: yanlış parola 401 + genel mesaj. Özel başlık olmadan POST 403 (CSRF)."""
        c = APP.test_client()
        r = c.post("/api/auth/giris", json={"kimlik": "ayse.yilmaz@ornek.com", "parola": "yanlis"}, headers=H)
        self.assertEqual(r.status_code, 401)
        self.assertIn("hatalı", r.json["hata"])
        self.assertEqual(c.post("/api/auth/giris", json={"kimlik": "a", "parola": "b"}).status_code, 403)
        r = c.post("/api/auth/giris", json={"kimlik": "0532 410 22 11", "parola": PAROLA}, headers=H)   # telefonla giriş
        self.assertEqual(r.status_code, 200)

    def test_03_oturum_30_dakikada_biter(self):
        """NFR-02: 30 dakika işlem yapılmazsa oturum sonlanır."""
        c = istemci("ayse.yilmaz@ornek.com")
        self.assertEqual(c.get("/api/randevularim").status_code, 200)
        with c.session_transaction() as s:
            s["son"] -= 31 * 60
        self.assertEqual(c.get("/api/randevularim").status_code, 401)

    def test_04_sifre_sifirlama_tek_kullanimlik(self):
        """FR-13: e-posta ile şifre sıfırlama; bağlantı bir kez kullanılabilir."""
        uye_olustur("Sıfırla", "05330000444", "sifirla@ornek.com")
        c = APP.test_client()
        r = c.post("/api/auth/sifre-sifirla-iste", json={"eposta": "sifirla@ornek.com"}, headers=H)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(c.post("/api/auth/sifre-sifirla-iste", json={"eposta": "yok@ornek.com"}, headers=H).json, r.json)
        with open(os.path.join(_GECICI, "giden_postalar.log"), encoding="utf-8") as f:
            token = f.read().rsplit("token=", 1)[1].split()[0]
        self.assertEqual(c.post("/api/auth/sifre-sifirla", json={"token": token, "yeni_parola": "YeniParola99"}, headers=H).status_code, 200)
        self.assertEqual(c.post("/api/auth/giris", json={"kimlik": "sifirla@ornek.com", "parola": "YeniParola99"}, headers=H).status_code, 200)
        self.assertEqual(c.post("/api/auth/sifre-sifirla", json={"token": token, "yeni_parola": "BaskaParola99"}, headers=H).status_code, 400)

    # ------------------------------------------------------------ yetki
    def test_05_rol_izolasyonu_401_403(self):
        """NFR-02: /api/admin/* oturumsuz 401, üye ve uzman 403."""
        self.assertEqual(APP.test_client().get("/api/admin/randevular").status_code, 401)
        self.assertEqual(istemci("ayse.yilmaz@ornek.com").get("/api/admin/randevular").status_code, 403)
        self.assertEqual(istemci("selin.kaya@novabeauty.test").get("/api/admin/hizmetler").status_code, 403)
        self.assertEqual(istemci("yonetici@novabeauty.test").get("/api/admin/randevular").status_code, 200)
        # randevu oluşturma: ziyaretçi 401, uzman 403
        self.assertEqual(rez(APP.test_client(), sonraki_gun(), "10:00").status_code, 401)
        self.assertEqual(rez(istemci("selin.kaya@novabeauty.test"), sonraki_gun(), "10:00").status_code, 403)

    def test_06_uzman_yalniz_kendi_takvimini_gorur(self):
        """FR-16: uzman yalnızca kendisine atanmış seansları görür (salt okunur)."""
        c = istemci("selin.kaya@novabeauty.test")
        r = c.get("/api/uzman/takvim?bas=2020-01-01&bit=2099-01-01")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json["randevular"])
        self.assertTrue(all(x["uzman_ad"] == "Selin Kaya" for x in r.json["randevular"]))
        self.assertNotIn("musteri_telefon", r.json["randevular"][0])
        self.assertEqual(c.post("/api/randevular/1/iptal", headers=H).status_code, 403)   # uzman değiştiremez

    # ------------------------------------------------------------ müsaitlik ve kayıt
    def test_10_musaitlik_vardiya_mola_ve_sure(self):
        """FR-11, US-05: 60 dk'lık işlem öğle molasına (13:00) taşan saatlerde sunulmaz; kapalı gün boş."""
        c = istemci("ayse.yilmaz@ornek.com")
        gun = sonraki_gun(2)
        saatler = [s["saat"] for s in c.get(f"/api/musaitlik?hizmet={HYDRA}&uzman=1&tarih={gun}").json["slotlar"]]
        self.assertIn("09:30", saatler)
        self.assertIn("12:00", saatler)          # 12:00-13:00 sığar
        self.assertNotIn("12:30", saatler)       # 12:30-13:30 mola ile çakışır
        self.assertNotIn("13:00", saatler)
        self.assertIn("14:00", saatler)
        self.assertIn("18:30", saatler)          # 18:30-19:30 vardiya bitişine kadar sığar
        self.assertNotIn("19:00", saatler)       # 19:00-20:00 vardiya dışı
        pazartesi = sonraki_gun(2, 1)
        self.assertEqual(c.get(f"/api/musaitlik?hizmet={HYDRA}&uzman=1&tarih={pazartesi}").json["slotlar"], [])
        dun = zaman.bugun() - timedelta(days=1)
        self.assertEqual(c.get(f"/api/musaitlik?hizmet={HYDRA}&uzman=1&tarih={dun}").json["slotlar"], [])
        gunler = c.get(f"/api/musaitlik/gunler?hizmet={HYDRA}&uzman=1&ay={gun:%Y-%m}").json["gunler"]
        self.assertTrue(gunler[str(gun)])                       # çalışılan gün seçilebilir
        if f"{pazartesi:%Y-%m}" == f"{gun:%Y-%m}":
            self.assertFalse(gunler[str(pazartesi)])            # pazartesi (kapalı) pasif
        self.assertFalse(gunler[f"{gun:%Y-%m}-01"] and zaman.ayristir_tarih(f"{gun:%Y-%m}-01") < zaman.bugun())   # geçmiş gün pasif

    def test_11_randevu_olusturma_onay_ve_mesaj(self):
        """FR-12, FR-22, US-07: kayıt Onaylandi başlar, 12 haneli referans, bildirim kuyruğa yazılır ve gönderilir."""
        c = istemci("ayse.yilmaz@ornek.com")
        gun = sonraki_gun(3)
        r = rez(c, gun, "10:00", musteri_notu="Hafif alerjim var")
        self.assertEqual(r.status_code, 201, r.json)
        rv = r.json["randevu"]
        self.assertEqual(rv["durum"], "Onaylandi")
        self.assertRegex(rv["referans_kodu"], r"^NB-\d{4}-\d{4}$")
        self.assertEqual(len(rv["referans_kodu"]), 12)
        self.assertEqual(rv["bitis_saati"], "11:00")
        self.assertIn("Başarıyla", r.json["mesaj"])
        b = sorgu("SELECT * FROM bildirim_kuyrugu WHERE randevu_id=?", rv["randevu_id"])
        self.assertEqual(len(b), 1)
        self.assertEqual(b[0]["gonderim_durumu"], "Gonderildi")      # NOVA_SENKRON=1 -> hemen işlendi
        with open(os.path.join(_GECICI, "sms_gonderilenler.log"), encoding="utf-8") as f:
            self.assertIn(rv["referans_kodu"], f.read())
        # saat takvimden hemen kapandı
        saatler = [s["saat"] for s in c.get(f"/api/musaitlik?hizmet={HYDRA}&uzman=1&tarih={gun}").json["slotlar"]]
        self.assertNotIn("10:00", saatler)
        self.assertNotIn("09:30", saatler)       # 09:30-10:30, 10:00-11:00 ile çakışır
        self.assertNotIn("10:30", saatler)       # 10:30-11:30 de çakışır
        self.assertIn("11:00", saatler)          # 11:00'de başlayan hemen ardından, serbest

    def test_12_kvkk_onayi_olmadan_randevu_yok(self):
        """US-06: KVKK kutusu işaretsizse sunucu kaydı oluşturmaz."""
        c = istemci("ayse.yilmaz@ornek.com")
        r = c.post("/api/randevular", headers=H, json={"hizmet_idleri": [HYDRA], "uzman_id": 1,
                                                       "tarih": str(sonraki_gun(4)), "saat": "10:00"})
        self.assertEqual(r.status_code, 422)
        self.assertIn("KVKK", r.json["hata"])

    def test_13_dolu_saat_ve_ust_uste_binme_reddedilir(self):
        """FR-12, US-07: aynı saat ve çakışan saat aralığı 409; alternatif saatler önerilir."""
        gun = sonraki_gun(5)
        a, b = istemci("ayse.yilmaz@ornek.com"), istemci("merve.ozturk@ornek.com")
        self.assertEqual(rez(a, gun, "11:00").status_code, 201)
        r = rez(b, gun, "11:00")
        self.assertEqual(r.status_code, 409)
        self.assertIn("az önce doldu", r.json["hata"])
        self.assertTrue(r.json["alternatifler"])
        self.assertEqual(rez(b, gun, "11:30").status_code, 409)      # 11:30 başlayan, 11:00-12:00 ile çakışır
        self.assertEqual(rez(b, gun, "10:30").status_code, 409)      # 10:30-11:30 çakışır
        self.assertEqual(rez(b, gun, "12:00").status_code, 201)      # hemen ardından olan serbest

    def test_14_fark_etmez_en_az_yuklu_uzmani_atar(self):
        """FR-11: 'Fark Etmez' -> müsait olan ve o gün seans yükü en az uzman atanır."""
        con = baglan()
        con.execute("INSERT OR IGNORE INTO uzman_hizmetleri VALUES (2, 10)")     # Zeynep de Kimyasal Peeling (10) yapsın
        con.execute("INSERT OR IGNORE INTO uzman_hizmetleri VALUES (1, 10)")
        con.close()
        gun = sonraki_gun(6)
        c = istemci("ayse.yilmaz@ornek.com")
        r1 = rez(c, gun, "10:00", hizmet=(10,), uzman=0)
        self.assertEqual(r1.status_code, 201, r1.json)
        ilk = r1.json["randevu"]["uzman_id"]
        r2 = rez(c, gun, "15:00", hizmet=(10,), uzman=0)     # ilk uzmanın yükü 1, diğerinin 0 -> diğeri atanmalı
        self.assertEqual(r2.status_code, 201)
        self.assertNotEqual(r2.json["randevu"]["uzman_id"], ilk)
        r3 = rez(c, gun, "10:00", hizmet=(10,), uzman=0)     # aynı saatte diğer uzman müsait
        self.assertEqual(r3.status_code, 201)
        self.assertEqual(rez(c, gun, "10:00", hizmet=(10,), uzman=0).status_code, 409)   # artık ikisi de dolu

    def test_15_coklu_hizmet_toplam_sure_ve_fiyat(self):
        """FR-10: çoklu hizmetin toplam süresi/tutarı hesaplanır; yalnızca hepsini veren uzman seçilebilir."""
        c = istemci("merve.ozturk@ornek.com")
        gun = sonraki_gun(7)
        r = c.get(f"/api/musaitlik?hizmet={HYDRA},{LAZER}&uzman=1&tarih={gun}").json
        self.assertEqual(r["toplam_sure_dk"], 105)
        self.assertEqual(r["toplam_fiyat"], 4250)
        self.assertEqual(c.get(f"/api/musaitlik?hizmet={HYDRA},{LAZER}&uzman=2&tarih={gun}").status_code, 422)
        self.assertEqual([u["ad_soyad"] for u in c.get(f"/api/uzmanlar?hizmetler={HYDRA},{LAZER}").json], ["Selin Kaya"])
        ok = rez(c, gun, "10:00", hizmet=(HYDRA, LAZER))
        self.assertEqual(ok.status_code, 201)
        self.assertEqual(ok.json["randevu"]["bitis_saati"], "11:45")
        self.assertEqual(ok.json["randevu"]["uygulanan_fiyat"], 4250)

    # ------------------------------------------------------------ eşzamanlılık (NFR-03)
    def test_20_yuz_esZamanli_istek_tek_kayit(self):
        """NFR-03 / R-01 / Bölüm 3.1: 100 eşzamanlı istek, aynı uzman+saat -> yalnızca 1 kayıt, 99 ret."""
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

    def test_21_esZamanli_karisik_saatlerde_cakisma_olmaz(self):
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

    def test_30_on_iki_saat_kurali(self):
        """FR-14, US-10: başlangıca ≥12 saat varsa iptal olur ve saat açılır; <12 saatse reddedilir + telefon."""
        ozet, gun, k = self._hazir(10, "10:00")
        baslangic = zaman.ayristir_zaman(str(gun), "10:00")
        aktor = {"rol": "musteri", "kullanici_id": k}
        con = baglan()
        with self.assertRaises(IsKurali) as e:
            rm.randevu_iptal(con, ozet["randevu_id"], aktor, simdi=baslangic - timedelta(hours=11, minutes=59))
        self.assertIn("12 saatten az", e.exception.mesaj)
        self.assertIn("+90", e.exception.mesaj)
        with self.assertRaises(IsKurali):
            rm.randevu_ertele(con, ozet["randevu_id"], aktor, str(gun), "14:00", simdi=baslangic - timedelta(hours=5))
        r = rm.randevu_iptal(con, ozet["randevu_id"], aktor, simdi=baslangic - timedelta(hours=12))   # tam 12 saat: serbest
        self.assertEqual(r["durum"], "IptalEdildi")
        con.close()
        self.assertEqual(sorgu("SELECT bildirim_tipi FROM bildirim_kuyrugu WHERE randevu_id=? ORDER BY 1", ozet["randevu_id"])[0][0], "Iptal")
        c = istemci("merve.ozturk@ornek.com")        # iptal edilen saat yeniden alınabilir
        self.assertEqual(rez(c, gun, "10:00").status_code, 201)

    def test_31_erteleme_ayni_uzman_durum_sifirlanir(self):
        """FR-14/23: erteleme -> yeni saat dolar, eski saat açılır, durum Onaylandi'ya döner."""
        ozet, gun, k = self._hazir(11, "15:00")
        con = baglan()
        con.execute("UPDATE randevular SET durum='HatirlatmaGonderildi' WHERE randevu_id=?", (ozet["randevu_id"],))
        r = rm.randevu_ertele(con, ozet["randevu_id"], {"rol": "musteri", "kullanici_id": k}, str(gun), "16:30")
        con.close()
        self.assertEqual((r["baslangic_saati"], r["durum"]), ("16:30", "Onaylandi"))
        c = istemci("ayse.yilmaz@ornek.com")
        saatler = [s["saat"] for s in c.get(f"/api/musaitlik?hizmet={HYDRA}&uzman=1&tarih={gun}").json["slotlar"]]
        self.assertIn("15:00", saatler)
        self.assertNotIn("16:30", saatler)

    def test_32_idor_baska_uyenin_randevusuna_erisim_403(self):
        """NFR-10: üye, randevu_id değiştirerek başkasının randevusunu iptal/erteleyemez; listede de görünmez."""
        ozet, gun, _ = self._hazir(12, "10:00", "ayse.yilmaz@ornek.com")
        diger = istemci("merve.ozturk@ornek.com")
        self.assertEqual(diger.post(f"/api/randevular/{ozet['randevu_id']}/iptal", headers=H).status_code, 403)
        self.assertEqual(diger.post(f"/api/randevular/{ozet['randevu_id']}/ertele", headers=H,
                                    json={"tarih": str(gun), "saat": "12:00"}).status_code, 403)
        self.assertNotIn(ozet["referans_kodu"], [x["referans_kodu"] for x in diger.get("/api/randevularim").json])
        self.assertIn(ozet["referans_kodu"], [x["referans_kodu"] for x in istemci("ayse.yilmaz@ornek.com").get("/api/randevularim").json])
        self.assertEqual(sorgu("SELECT durum FROM randevular WHERE randevu_id=?", ozet["randevu_id"])[0][0], "Onaylandi")

    # ------------------------------------------------------------ yönetici durum geçişleri
    def test_40_durum_gecisleri(self):
        """FR-17, US-11, Şekil 2: geçerli geçişler çalışır; Tamamlandi -> IptalEdildi engellenir; Gelmedi 20 dk kuralı."""
        ozet, gun, _ = self._hazir(13, "10:00")
        con = baglan()
        rid = ozet["randevu_id"]
        baslangic = zaman.ayristir_zaman(str(gun), "10:00")
        with self.assertRaises(IsKurali):                                   # randevu saati gelmeden 'Gelmedi' olmaz
            rm.durum_degistir(con, rid, "Gelmedi", simdi=baslangic + timedelta(minutes=19))
        with self.assertRaises(IsKurali):                                   # Islemde'den önce Tamamlandi olmaz
            rm.durum_degistir(con, rid, "Tamamlandi")
        self.assertEqual(rm.durum_degistir(con, rid, "Islemde")["durum"], "Islemde")
        self.assertEqual(rm.durum_degistir(con, rid, "Tamamlandi")["durum"], "Tamamlandi")
        with self.assertRaises(IsKurali):
            rm.durum_degistir(con, rid, "IptalEdildi")
        o2, g2, _ = self._hazir(14, "10:00")
        b2 = zaman.ayristir_zaman(str(g2), "10:00")
        self.assertEqual(rm.durum_degistir(con, o2["randevu_id"], "Gelmedi", simdi=b2 + timedelta(minutes=20))["durum"], "Gelmedi")
        con.close()

    def test_41_manuel_randevu(self):
        """FR-18, US-12: yönetici telefonla gelen danışana randevu ekler; dolu saate eklenemez."""
        c = istemci("yonetici@novabeauty.test")
        gun = sonraki_gun(15)
        govde = {"ad_soyad": "Telefonla Arayan", "telefon": "0555 000 11 22", "hizmet_idleri": [HYDRA], "uzman_id": 1,
                 "tarih": str(gun), "saat": "11:00"}
        r = c.post("/api/admin/randevular", json=govde, headers=H)
        self.assertEqual(r.status_code, 201, r.json)
        self.assertEqual((r.json["randevu"]["durum"], r.json["randevu"]["kaynak"]), ("Onaylandi", "manuel"))
        self.assertEqual(c.post("/api/admin/randevular", json=govde, headers=H).status_code, 409)
        musteri = istemci("ayse.yilmaz@ornek.com")
        self.assertEqual(rez(musteri, gun, "11:00").status_code, 409)         # web'den aynı saat artık alınamaz
        # misafir hesaba giriş yapılamaz
        self.assertEqual(APP.test_client().post("/api/auth/giris", json={"kimlik": "05550001122", "parola": "!"}, headers=H).status_code, 401)

    # ------------------------------------------------------------ fiyat ve geçmiş koruması
    def test_50_fiyat_degisimi_eski_randevulari_etkilemez(self):
        """FR-20, R-06, US-12: fiyat güncellemesi yalnızca yeni randevulara yansır; negatif fiyat reddedilir; silme mantıksal."""
        ozet, gun, _ = self._hazir(16, "10:00")
        eski = ozet["uygulanan_fiyat"]
        yon = istemci("yonetici@novabeauty.test")
        h = [x for x in yon.get("/api/admin/hizmetler").json if x["hizmet_id"] == HYDRA][0]
        h["guncel_fiyat"] = 2500
        self.assertEqual(yon.put(f"/api/admin/hizmetler/{HYDRA}", json=h, headers=H).status_code, 200)
        self.assertEqual(sorgu("SELECT uygulanan_fiyat FROM randevular WHERE randevu_id=?", ozet["randevu_id"])[0][0], eski)
        yeni = rez(istemci("merve.ozturk@ornek.com"), gun, "12:00")
        self.assertEqual(yeni.json["randevu"]["uygulanan_fiyat"], 2500)
        h["guncel_fiyat"] = -5
        r = yon.put(f"/api/admin/hizmetler/{HYDRA}", json=h, headers=H)
        self.assertEqual(r.status_code, 422)
        h["guncel_fiyat"] = 1850
        yon.put(f"/api/admin/hizmetler/{HYDRA}", json=h, headers=H)
        # mantıksal pasifleştirme
        self.assertEqual(yon.delete("/api/admin/hizmetler/24", headers=H).status_code, 200)
        self.assertEqual(sorgu("SELECT aktif_mi FROM hizmetler WHERE hizmet_id=24")[0][0], 0)
        self.assertNotIn(24, [x["hizmet_id"] for x in APP.test_client().get("/api/hizmetler").json])
        self.assertEqual(APP.test_client().get("/api/hizmetler/24").status_code, 404)
        yon.put("/api/admin/hizmetler/24", json={**[x for x in yon.get("/api/admin/hizmetler").json if x["hizmet_id"] == 24][0],
                                                  "aktif_mi": 1}, headers=H)

    def test_51_kampanya_kurallari(self):
        """FR-04: süresi dolan kampanya görünmez ve kullanılamaz; yüzde indirim uygulanır; paket kampanyası paket ister."""
        pub = APP.test_client()
        basliklar = [k["baslik"] for k in pub.get("/api/kampanyalar").json]
        self.assertNotIn("Yaz Fırsatı (süresi doldu)", basliklar)
        kamp = {k["baslik"]: k["kampanya_id"] for k in sorgu_kamp()}
        c = istemci("elif.demir@ornek.com")
        gun = sonraki_gun(17)
        self.assertEqual(rez(c, gun, "10:00", kampanya_id=kamp["Yaz Fırsatı (süresi doldu)"]).status_code, 422)
        r = rez(c, gun, "10:00", kampanya_id=kamp["Hoş Geldin Fırsatı"])
        self.assertEqual(r.json["randevu"]["uygulanan_fiyat"], round(1850 * 0.85, 2))
        self.assertEqual(rez(c, gun, "14:00", kampanya_id=kamp["Gelin Paketi Fırsatı"]).status_code, 422)
        r = rez(c, gun, "10:00", hizmet=(25,), uzman=3, kampanya_id=kamp["Gelin Paketi Fırsatı"])
        self.assertEqual((r.status_code, r.json["randevu"]["uygulanan_fiyat"]), (201, 8900))

    def test_52_galeri_kvkk_kontrolu(self):
        """FR-21, NFR: yayın onayı olmayan görsel kaydedilemez ve API'den asla çıkmaz."""
        yon = istemci("yonetici@novabeauty.test")
        govde = {"kategori_adi": "Cilt Bakımı", "oncesi_uri": "/static/img/galeri/1_once.svg", "sonrasi_uri": "/static/img/galeri/1_sonra.svg"}
        self.assertEqual(yon.post("/api/admin/galeri", json=govde, headers=H).status_code, 422)
        self.assertEqual(yon.post("/api/admin/galeri", json={**govde, "musteri_yayin_onayi": "true"}, headers=H).status_code, 422)
        self.assertEqual(yon.post("/api/admin/galeri", json={**govde, "oncesi_uri": "javascript:alert(1)", "musteri_yayin_onayi": True},
                                  headers=H).status_code, 422)
        con = baglan()
        gid = con.execute("INSERT INTO galeri_gorselleri (kategori_adi, oncesi_uri, sonrasi_uri, musteri_yayin_onayi) "
                          "VALUES ('Cilt Bakımı','/static/gizli_o.png','/static/gizli_s.png',0)").lastrowid
        con.close()
        liste = APP.test_client().get("/api/galeri").json
        self.assertNotIn(gid, [g["galeri_id"] for g in liste])
        self.assertEqual(yon.post("/api/admin/galeri", json={**govde, "musteri_yayin_onayi": True}, headers=H).status_code, 201)

    def test_53_vardiya_izin_pasif_saat(self):
        """FR-19: izin/mola bloğu eklenince o saatler sihirbazda pasifleşir; çakışan randevu sayısı bildirilir."""
        yon, uye = istemci("yonetici@novabeauty.test"), istemci("ayse.yilmaz@ornek.com")
        gun = sonraki_gun(18)
        r = yon.post("/api/admin/uzmanlar/1/izin", json={"baslangic": f"{gun} 15:00", "bitis": f"{gun} 17:00", "neden": "Rapor"}, headers=H)
        self.assertEqual(r.status_code, 201)
        saatler = [s["saat"] for s in uye.get(f"/api/musaitlik?hizmet={HYDRA}&uzman=1&tarih={gun}").json["slotlar"]]
        for kapali in ("14:30", "15:00", "16:00", "16:30"):
            self.assertNotIn(kapali, saatler)
        self.assertIn("17:00", saatler)
        # günü tamamen kapat
        gun2 = sonraki_gun(19)
        v = [{"gun_no": gun2.isoweekday(), "baslangic_saati": "09:30", "bitis_saati": "19:30", "calisiyor_mu": 0}]
        self.assertEqual(yon.put("/api/admin/uzmanlar/1/vardiya", json={"vardiyalar": v}, headers=H).status_code, 200)
        self.assertEqual(uye.get(f"/api/musaitlik?hizmet={HYDRA}&uzman=1&tarih={gun2}").json["slotlar"], [])
        v[0]["calisiyor_mu"] = 1
        yon.put("/api/admin/uzmanlar/1/vardiya", json={"vardiyalar": v}, headers=H)

    # ------------------------------------------------------------ otomasyon
    def test_60_hatirlatma_24_saat_once(self):
        """FR-23: 24 saat kala hatırlatma gider, durum HatirlatmaGonderildi olur; erteleme sonrası yeniden hesaplanır."""
        con = baglan()
        ozet, gun, k = self._hazir(20, "10:00", simdi=zaman.simdi() - timedelta(days=3))     # 3 gün önce alınmış
        rid = ozet["randevu_id"]
        bas = zaman.ayristir_zaman(str(gun), "10:00")
        self.assertEqual(isler.hatirlatmalari_tara(con, bas - timedelta(hours=25)), 0)       # henüz erken
        self.assertEqual(sorgu("SELECT durum FROM randevular WHERE randevu_id=?", rid)[0][0], "Onaylandi")
        isler.hatirlatmalari_tara(con, bas - timedelta(hours=23, minutes=59))
        self.assertEqual(sorgu("SELECT durum FROM randevular WHERE randevu_id=?", rid)[0][0], "HatirlatmaGonderildi")
        self.assertEqual(len(sorgu("SELECT 1 FROM bildirim_kuyrugu WHERE randevu_id=? AND bildirim_tipi='Hatirlatma_24sa'", rid)), 1)
        isler.hatirlatmalari_tara(con, bas - timedelta(hours=20))                             # ikinci kez gönderilmez
        self.assertEqual(len(sorgu("SELECT 1 FROM bildirim_kuyrugu WHERE randevu_id=? AND bildirim_tipi='Hatirlatma_24sa'", rid)), 1)
        # son dakika alınan randevuya "hatırlatma" gönderilmez (onay mesajı yeni gitti)
        b2 = zaman.ayristir_zaman(str(sonraki_gun(21)), "10:00")
        o2, _, _ = self._hazir(21, "10:00", simdi=b2 - timedelta(hours=10))     # randevudan 10 saat önce alınmış
        isler.hatirlatmalari_tara(con, b2 - timedelta(hours=5))
        self.assertEqual(sorgu("SELECT durum FROM randevular WHERE randevu_id=?", o2["randevu_id"])[0][0], "Onaylandi")
        con.close()

    def test_61_bildirim_yeniden_deneme_ve_uyari(self):
        """FR-24, R-02: servis kesintisinde 5 dk arayla en fazla 3 deneme; sonra yönetim panelinde uyarı. Randevu etkilenmez."""
        os.environ["NOVA_SMS_FAIL"] = "1"
        try:
            ozet, gun, _ = self._hazir(22, "10:00")      # NOVA_SENKRON: ilk deneme başarısız
            rid = ozet["randevu_id"]
            self.assertEqual(sorgu("SELECT durum FROM randevular WHERE randevu_id=?", rid)[0][0], "Onaylandi")   # randevu geçerli (8b)
            b = lambda: sorgu("SELECT gonderim_durumu d, deneme_sayisi n FROM bildirim_kuyrugu WHERE randevu_id=?", rid)[0]
            self.assertEqual((b()["d"], b()["n"]), ("Bekliyor", 1))
            con = baglan()
            t0 = zaman.simdi()
            bildirim.kuyrugu_isle(con, t0 + timedelta(minutes=2))
            self.assertEqual(b()["n"], 1)                                   # 5 dk dolmadı -> denenmedi
            bildirim.kuyrugu_isle(con, t0 + timedelta(minutes=6))
            self.assertEqual((b()["d"], b()["n"]), ("Bekliyor", 2))
            bildirim.kuyrugu_isle(con, t0 + timedelta(minutes=12))
            self.assertEqual((b()["d"], b()["n"]), ("Basarisiz", 3))        # 3. denemeden sonra pes
            bildirim.kuyrugu_isle(con, t0 + timedelta(minutes=30))
            self.assertEqual(b()["n"], 3)                                   # artık denenmez
            yon = istemci("yonetici@novabeauty.test")
            self.assertGreaterEqual(yon.get("/api/admin/ozet").json["basarisiz_bildirim"], 1)
            self.assertIn(rid, [x["randevu_id"] for x in yon.get("/api/admin/bildirimler").json if x["gonderim_durumu"] == "Basarisiz"])
        finally:
            os.environ["NOVA_SMS_FAIL"] = "0"
        bid = sorgu("SELECT bildirim_id FROM bildirim_kuyrugu WHERE randevu_id=?", rid)[0][0]
        self.assertEqual(yon.post(f"/api/admin/bildirimler/{bid}/tekrar", headers=H).status_code, 200)      # servis düzelince tekrar gönder
        self.assertEqual(b()["d"], "Gonderildi")

    def test_62_gece_isleri_kampanya_ve_anonimlestirme(self):
        """FR-21 + NFR-09: süresi dolan kampanya pasife alınır; 12 ay hareketsiz hesap anonimleşir, notlar silinir."""
        con = baglan()
        eski = uye_olustur("Eski Müşteri", "05360000001", "eski@ornek.com")
        con.execute("UPDATE kullanicilar SET olusturma_tarihi='2024-01-01 10:00:00' WHERE kullanici_id=?", (eski,))
        con.execute("INSERT INTO randevular (referans_kodu, musteri_id, uzman_id, hizmet_id, randevu_tarihi, baslangic_saati, "
                    "bitis_saati, uygulanan_fiyat, uygulanan_sure_dk, musteri_notu, durum, olusturma_tarihi) "
                    "VALUES ('NB-2024-0001',?,1,6,'2024-02-01','10:00','11:00',1850,60,'alerji notu','Tamamlandi','2024-01-20 10:00:00')", (eski,))
        yeni = uye_olustur("Yeni Müşteri", "05360000002", "yenimus@ornek.com")
        sonuc = isler.gunluk_isler(con, zaman.simdi())
        self.assertGreaterEqual(sonuc["anonimlestirilen_hesap"], 1)
        self.assertGreaterEqual(sonuc["pasife_alinan_kampanya"], 1)
        k = con.execute("SELECT * FROM kullanicilar WHERE kullanici_id=?", (eski,)).fetchone()
        self.assertEqual((k["ad_soyad"], k["aktif_mi"]), ("Anonim Üye", 0))
        self.assertNotIn("eski@ornek.com", k["eposta"])
        self.assertIsNone(con.execute("SELECT musteri_notu FROM randevular WHERE referans_kodu='NB-2024-0001'").fetchone()[0])
        self.assertEqual(con.execute("SELECT ad_soyad FROM kullanicilar WHERE kullanici_id=?", (yeni,)).fetchone()[0], "Yeni Müşteri")
        con.close()

    # ------------------------------------------------------------ analiz
    def test_70_analiz_ve_bos_arali(self):
        """US-15: en çok talep gören hizmetler ve üye-işlem listesi; veri yoksa boş sonuç."""
        yon = istemci("yonetici@novabeauty.test")
        r = yon.get("/api/admin/analiz").json
        self.assertTrue(r["veri_var"])
        self.assertTrue(r["en_cok"][0]["adet"] >= r["en_cok"][-1]["adet"])
        self.assertTrue(r["uye_islem"])
        self.assertFalse(yon.get("/api/admin/analiz?bas=2001-01-01&bit=2001-02-01").json["veri_var"])

    def test_71_pasif_uye_giris_yapamaz_ve_randevulari_acilir(self):
        """R-07: yönetici hesabı pasife alınca giriş engellenir, yaklaşan randevuları iptal olur (saat takvime döner)."""
        kid = uye_olustur("Kötü Niyetli", "05370000001", "kotu@ornek.com")
        gun = sonraki_gun(23)
        self.assertEqual(rez(oturum(kid), gun, "10:00").status_code, 201)
        yon = istemci("yonetici@novabeauty.test")
        self.assertEqual(yon.patch(f"/api/admin/uyeler/{kid}", json={"aktif_mi": False}, headers=H).status_code, 200)
        self.assertEqual(oturum(kid).get("/api/randevularim").status_code, 401)
        self.assertEqual(rez(istemci("ayse.yilmaz@ornek.com"), gun, "10:00").status_code, 201)


def sorgu_kamp():
    return sorgu("SELECT kampanya_id, baslik FROM kampanyalar")


if __name__ == "__main__":
    unittest.main(verbosity=2)
