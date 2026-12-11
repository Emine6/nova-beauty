"""Arka plan işleri (FR-21, FR-23, FR-24, NFR-09).

Raporda "cron/worker" geçiyor. Burada her 30 saniyede bir uyanan basit bir iş parçacığı
(thread) kullanıyoruz; canlı sunucuda aynı fonksiyonlar gerçek bir cron'dan da çağrılabilir.
"""
import logging
import threading
import time
from datetime import timedelta

from . import ayarlar, bildirim, zaman
from .db import baglan, islem

log = logging.getLogger("nova.isler")


def hatirlatmalari_tara(con, simdi):
    """FR-23: başlangıcına 24 saat ya da daha az kalan 'Onaylandi' randevulara hatırlatma gönder,
    durumu 'HatirlatmaGonderildi' yap.

    Not: Randevu zaten 24 saatten KISA süre sonrasına alınmışsa, onay mesajının hemen ardından
    bir de "hatırlatma" göndermek anlamsız olacağından o randevular atlanır.
    """
    sinir = simdi + timedelta(hours=ayarlar.HATIRLATMA_SAAT)
    adaylar = con.execute(
        "SELECT randevu_id FROM randevular WHERE durum='Onaylandi' AND randevu_tarihi BETWEEN ? AND ?",
        (simdi.date().isoformat(), sinir.date().isoformat())).fetchall()
    sayi = 0
    for a in adaylar:
        with islem(con):
            r = con.execute("SELECT * FROM randevular WHERE randevu_id=?", (a["randevu_id"],)).fetchone()
            if r["durum"] != "Onaylandi":
                continue
            bas = zaman.ayristir_zaman(r["randevu_tarihi"], r["baslangic_saati"])
            olusturma = zaman.ayristir_zaman(r["olusturma_tarihi"][:10], r["olusturma_tarihi"][11:16])
            if not (simdi < bas <= sinir) or (bas - olusturma) <= timedelta(hours=ayarlar.HATIRLATMA_SAAT):
                continue
            con.execute("UPDATE randevular SET durum='HatirlatmaGonderildi' WHERE randevu_id=?", (r["randevu_id"],))
            bildirim.ekle(con, r["randevu_id"], "Hatirlatma_24sa")
            sayi += 1
    return sayi


def kampanyalari_pasife_al(con, simdi):
    """FR-21: süresi dolan kampanyalar pasife alınır."""
    return con.execute("UPDATE kampanyalar SET aktif_mi=0 WHERE aktif_mi=1 AND bitis_tarihi < ?",
                       (simdi.date().isoformat(),)).rowcount


def eski_hesaplari_anonimlestir(con, simdi):
    """NFR-09: son işleminin üzerinden 12 ay geçmiş müşteri hesaplarının kişisel verisini sil.
    Sağlık/alerji notları da temizlenir. Yaklaşan randevusu olan hesaplara dokunulmaz."""
    sinir = zaman.iso(simdi - timedelta(days=30 * ayarlar.SAKLAMA_AY))
    adaylar = con.execute(
        """SELECT k.kullanici_id FROM kullanicilar k JOIN roller r ON r.rol_id = k.rol_id
           WHERE r.rol_adi='uye' AND k.eposta NOT LIKE 'anonim-%'
             AND k.olusturma_tarihi < ?
             AND COALESCE((SELECT MAX(olusturma_tarihi) FROM randevular WHERE musteri_id=k.kullanici_id),'1970-01-01 00:00:00') < ?
             AND NOT EXISTS (SELECT 1 FROM randevular WHERE musteri_id=k.kullanici_id
                             AND durum IN ('Onaylandi','HatirlatmaGonderildi','Islemde') AND randevu_tarihi >= ?)""",
        (sinir, sinir, simdi.date().isoformat())).fetchall()
    for a in adaylar:
        kid = a["kullanici_id"]
        with islem(con):
            con.execute("""UPDATE kullanicilar SET ad_soyad='Anonim Üye', eposta=?, telefon=?, parola_hash='!',
                           kvkk_onay_tarihi=NULL, aktif_mi=0 WHERE kullanici_id=?""",
                        (f"anonim-{kid}@anonim.invalid", f"anonim-{kid}", kid))
            con.execute("UPDATE randevular SET musteri_notu=NULL WHERE musteri_id=?", (kid,))
    return len(adaylar)


def gunluk_isler(con, simdi):
    return {"pasife_alinan_kampanya": kampanyalari_pasife_al(con, simdi),
            "anonimlestirilen_hesap": eski_hesaplari_anonimlestir(con, simdi)}


def dongu_adimi(con, simdi, son_gun):
    """Bir tur çalışma: hatırlatmalar + bildirim kuyruğu + (gün değiştiyse) günlük işler."""
    hatirlatmalari_tara(con, simdi)
    bildirim.kuyrugu_isle(con, simdi)
    if son_gun != simdi.date():
        gunluk_isler(con, simdi)
    return simdi.date()


_basladi = False


def baslat(aralik_sn=30):
    global _basladi
    if _basladi:
        return
    _basladi = True

    def dongu():
        son_gun = None
        while True:
            try:
                con = baglan()
                try:
                    son_gun = dongu_adimi(con, zaman.simdi(), son_gun)
                finally:
                    con.close()
            except Exception:
                log.exception("arka plan işi hatası")
            time.sleep(aralik_sn)

    threading.Thread(target=dongu, name="nova-isler", daemon=True).start()
