"""Bildirim kuyruğu (FR-22, FR-24).

Önemli fikir: randevu kaydı ile mesaj gönderimi BİRBİRİNDEN BAĞIMSIZDIR.
Randevu kaydedilirken mesaj sadece `bildirim_kuyrugu` tablosuna "Bekliyor" diye yazılır.
Gerçek gönderimi arka plan işçisi yapar; SMS servisi çökse bile randevu kaybolmaz (R-02).
"""
import os
import threading
from datetime import timedelta
from urllib.parse import quote

from . import ayarlar, zaman
from .db import baglan, islem


class SaglayiciHatasi(Exception):
    pass


def sms_gonder(telefon, mesaj):
    """SMS/WhatsApp sağlayıcısına gönderim.

    ŞİMDİLİK SAHTE: mesajı veri/sms_gonderilenler.log dosyasına yazar.
    Gerçek servisi (Netgsm, İleti Merkezi, Twilio vb.) bağlarken yalnızca bu fonksiyonun
    içini değiştirmen yeter; geri kalan sistem (kuyruk, yeniden deneme) aynen çalışır.

    NOVA_SMS_FAIL=1 ortam değişkeni servis kesintisini simüle eder (test için).
    """
    if os.environ.get("NOVA_SMS_FAIL") == "1":
        raise SaglayiciHatasi("SMS servisine ulaşılamadı (simülasyon)")
    os.makedirs(ayarlar.VERI_DIZINI, exist_ok=True)
    with open(os.path.join(ayarlar.VERI_DIZINI, "sms_gonderilenler.log"), "a", encoding="utf-8") as f:
        f.write(f"[{zaman.iso(zaman.simdi())}] -> {telefon}: {mesaj}\n")


def harita_baglantisi():
    return f"https://www.google.com/maps/search/?api=1&query={ayarlar.SALON['enlem']},{ayarlar.SALON['boylam']}"


def mesaj_olustur(tip, o):
    """o: randevu özeti sözlüğü."""
    ayrinti = (f"{o['hizmet_adlari']} | {zaman.tarih_tr(o['randevu_tarihi'])} {o['baslangic_saati']} | "
               f"Uzman: {o['uzman_ad']} | Ref: {o['referans_kodu']}")
    konum = f" Konum: {harita_baglantisi()}"
    if tip == "Onay":
        return f"Nova Beauty: Randevunuz onaylandı. {ayrinti}.{konum}"
    if tip == "Hatirlatma_24sa":
        return (f"Nova Beauty hatırlatma: Randevunuza 24 saat kaldı. {ayrinti}. "
                f"12 saatten az kala değişiklik için lütfen bizi arayın: {ayarlar.SALON['telefon']}.{konum}")
    if tip == "Iptal":
        return f"Nova Beauty: Randevunuz iptal edildi. {ayrinti}. Yeni randevu için web sitemizi ziyaret edebilirsiniz."
    raise ValueError(tip)


def ekle(con, randevu_id, tip):
    """Kuyruğa mesaj ekler. Çağıran, açık bir işlemin (transaction) içinde olmalı."""
    from .randevu_motoru import randevu_ozeti   # döngüsel import'u önlemek için burada
    o = randevu_ozeti(con, randevu_id)
    con.execute(
        """INSERT INTO bildirim_kuyrugu (randevu_id, bildirim_turu, kanal, alici_telefon, mesaj, olusturma_tarihi)
           VALUES (?, ?, 'SMS', ?, ?, ?)""",
        (randevu_id, tip, o["musteri_telefon"], mesaj_olustur(tip, o), zaman.iso(zaman.simdi())))


def kuyrugu_isle(con, simdi=None, limit=50):
    """Bekleyen mesajları göndermeyi dener (FR-24).

    Başarısız olursa deneme sayısı artar, hata kaydedilir ve `sonraki_deneme_zamani` = şimdi + 5 dk yapılır.
    3. başarısız denemeden sonra durum 'Basarisiz' olur ve yönetim panelinde uyarı olarak görünür.
    Gönderim hatası randevu kaydını ASLA geri almaz (randevu transaction'ı çoktan bitmiştir).
    """
    simdi = simdi or zaman.simdi()
    satirlar = con.execute(
        """SELECT bildirim_id, alici_telefon, mesaj, deneme_sayisi FROM bildirim_kuyrugu
           WHERE durum = 'Bekliyor' AND (sonraki_deneme_zamani IS NULL OR sonraki_deneme_zamani <= ?)
           ORDER BY bildirim_id LIMIT ?""", (zaman.iso(simdi), limit)).fetchall()
    gonderilen = 0
    for s in satirlar:
        deneme = s["deneme_sayisi"] + 1
        try:
            sms_gonder(s["alici_telefon"], s["mesaj"])
            con.execute("UPDATE bildirim_kuyrugu SET durum='Gonderildi', deneme_sayisi=?, gonderim_tarihi=?, "
                        "sonraki_deneme_zamani=NULL, son_hata=NULL WHERE bildirim_id=?",
                        (deneme, zaman.iso(simdi), s["bildirim_id"]))
            gonderilen += 1
        except Exception as e:
            durum = "Basarisiz" if deneme >= ayarlar.BILDIRIM_MAKS_DENEME else "Bekliyor"
            sonraki = None if durum == "Basarisiz" else zaman.iso(simdi + timedelta(minutes=ayarlar.BILDIRIM_ARALIK_DK))
            con.execute("UPDATE bildirim_kuyrugu SET durum=?, deneme_sayisi=?, sonraki_deneme_zamani=?, son_hata=? "
                        "WHERE bildirim_id=?", (durum, deneme, sonraki, str(e)[:300], s["bildirim_id"]))
    return gonderilen


def arka_planda_tetikle():
    """Randevu kaydından hemen sonra kuyruğu ayrı bir iş parçacığında işler;
    böylece kullanıcının ekranı SMS servisini beklemez."""
    def is_():
        con = baglan()
        try:
            kuyrugu_isle(con)
        except Exception:
            pass
        finally:
            con.close()
    if os.environ.get("NOVA_SENKRON") == "1":
        is_()
    else:
        threading.Thread(target=is_, daemon=True).start()
