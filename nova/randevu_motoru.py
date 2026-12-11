"""Randevu motoru: müsaitlik (FR-11), kayıt + eşzamanlılık (FR-12), iptal/erteleme (FR-14),
durum geçişleri (FR-17). Sistemin en kritik dosyası burası."""
import random
from datetime import date, datetime, timedelta

from . import ayarlar, bildirim, zaman
from .db import IntegrityError, islem
from .hatalar import Bulunamadi, Cakisma, IsKurali, Yasak
from .zaman import dk, saat_str

# Bir uzmanın saatini "dolduran" durumlar. İptal ve Gelmedi saati serbest bırakır.
ENGELLEYEN = ("Onaylandi", "HatirlatmaGonderildi", "Islemde", "Tamamlandi")
ENGEL_SQL = ",".join(f"'{d}'" for d in ENGELLEYEN)
AKTIF_DURUMLAR = ("Onaylandi", "HatirlatmaGonderildi")
SON_DURUMLAR = ("Tamamlandi", "IptalEdildi", "Gelmedi")

# Durum diyagramı (Şekil 2) -> yöneticinin yapabileceği geçişler
YONETICI_GECISLERI = {
    "Onaylandi":            {"Islemde", "IptalEdildi", "Gelmedi"},
    "HatirlatmaGonderildi": {"Islemde", "IptalEdildi", "Gelmedi"},
    "Islemde":              {"Tamamlandi"},
}

LISTE_SQL = """
SELECT r.*, k.ad_soyad AS musteri_ad, k.telefon AS musteri_telefon, k.eposta AS musteri_eposta,
       uk.ad_soyad AS uzman_ad, u.unvan AS uzman_unvan,
       (SELECT GROUP_CONCAT(h.hizmet_adi, ', ') FROM randevu_hizmetleri rh
          JOIN hizmetler h ON h.hizmet_id = rh.hizmet_id WHERE rh.randevu_id = r.randevu_id) AS hizmet_adlari
FROM randevular r
JOIN kullanicilar k  ON k.kullanici_id = r.musteri_id
JOIN uzmanlar u      ON u.uzman_id = r.uzman_id
JOIN kullanicilar uk ON uk.kullanici_id = u.kullanici_id
"""


# ============================================================ yardımcılar
def tarih_al(metin):
    try:
        return zaman.ayristir_tarih(metin)
    except (TypeError, ValueError):
        raise IsKurali("Geçersiz tarih. Biçim: YYYY-AA-GG")


def saat_al(metin):
    try:
        datetime.strptime(metin, "%H:%M")
        return metin
    except (TypeError, ValueError):
        raise IsKurali("Geçersiz saat. Biçim: SS:DD")


def randevu_ozeti(con, randevu_id):
    r = con.execute(LISTE_SQL + " WHERE r.randevu_id = ?", (randevu_id,)).fetchone()
    return dict(r) if r else None


def baslangic_zamani(r):
    return zaman.ayristir_zaman(r["randevu_tarihi"], r["baslangic_saati"])


def hizmetleri_getir(con, idler):
    try:
        idler = list(dict.fromkeys(int(i) for i in idler))
    except (TypeError, ValueError):
        raise IsKurali("Geçersiz hizmet seçimi.")
    if not idler:
        raise IsKurali("En az bir hizmet seçmelisiniz.")
    if len(idler) > 6:
        raise IsKurali("Tek randevuda en fazla 6 hizmet seçebilirsiniz.")
    q = ",".join("?" * len(idler))
    satirlar = {r["hizmet_id"]: r for r in con.execute(
        f"""SELECT h.*, k.kategori_adi FROM hizmetler h JOIN kategoriler k ON k.kategori_id = h.kategori_id
            WHERE h.aktif_mi = 1 AND h.hizmet_id IN ({q})""", idler)}
    if len(satirlar) != len(idler):
        raise Bulunamadi("Seçilen hizmetlerden biri bulunamadı veya artık aktif değil.")
    return [satirlar[i] for i in idler]


def uygun_uzmanlar(con, hizmet_idleri, uzman_id=None):
    """Seçilen TÜM hizmetleri uygulayabilen aktif uzmanlar."""
    idler = list(dict.fromkeys(int(i) for i in hizmet_idleri))
    q = ",".join("?" * len(idler))
    sql = f"""SELECT u.uzman_id FROM uzmanlar u JOIN kullanicilar k ON k.kullanici_id = u.kullanici_id
              WHERE u.aktif_mi = 1 AND k.aktif_mi = 1
                AND (SELECT COUNT(DISTINCT uh.hizmet_id) FROM uzman_hizmetleri uh
                     WHERE uh.uzman_id = u.uzman_id AND uh.hizmet_id IN ({q})) = ?"""
    par = idler + [len(idler)]
    if uzman_id:
        sql += " AND u.uzman_id = ?"
        par.append(int(uzman_id))
    return [r["uzman_id"] for r in con.execute(sql + " ORDER BY u.uzman_id", par)]


# ============================================================ müsaitlik (FR-11)
def _mesgul(con, uzman_id, tarih, haric_id=None):
    """Uzmanın o gün dolu olduğu aralıklar (dakika): randevular + haftalık mola blokları + tarih aralığı izinleri."""
    aralik = []
    for r in con.execute(
            f"""SELECT baslangic_saati, bitis_saati FROM randevular
                WHERE uzman_id = ? AND randevu_tarihi = ? AND durum IN ({ENGEL_SQL})
                  AND randevu_id != ?""", (uzman_id, tarih, haric_id or 0)):
        aralik.append((dk(r["baslangic_saati"]), dk(r["bitis_saati"])))
    gun = zaman.ayristir_tarih(tarih).isoweekday()
    for r in con.execute("SELECT baslangic_saati, bitis_saati FROM uzman_molalari WHERE uzman_id = ? AND gun = ?",
                         (uzman_id, gun)):
        aralik.append((dk(r["baslangic_saati"]), dk(r["bitis_saati"])))
    if con.execute("SELECT 1 FROM uzman_izinleri WHERE uzman_id = ? AND baslangic_tarihi <= ? AND bitis_tarihi >= ?",
                   (uzman_id, tarih, tarih)).fetchone():
        aralik.append((0, 1440))            # izin/rapor: o günün tamamı müsaitlikten çıkar
    return aralik


def _uzman_baslangiclari(con, uzman_id, sure, tarih_d, simdi, haric_id=None):
    """Bu uzmanın o gün, `sure` dakikalık işlem için boş başlangıç saatleri (dakika)."""
    if tarih_d < simdi.date() or tarih_d > simdi.date() + timedelta(days=ayarlar.MAKS_ILERI_GUN):
        return []
    vardiya = con.execute(
        "SELECT baslangic_saati, bitis_saati FROM uzman_vardiyalari "
        "WHERE uzman_id = ? AND gun = ?", (uzman_id, tarih_d.isoweekday())).fetchall()
    if not vardiya:
        return []
    mesgul = _mesgul(con, uzman_id, tarih_d.isoformat(), haric_id)
    simdi_dk = simdi.hour * 60 + simdi.minute if tarih_d == simdi.date() else -1
    sonuc = []
    for v in vardiya:
        t, bitis = dk(v["baslangic_saati"]), dk(v["bitis_saati"])
        while t + sure <= bitis:     # işlem, vardiya bitmeden KESİNTİSİZ bitebilmeli
            cakisir = any(not (t + sure <= b0 or t >= b1) for b0, b1 in mesgul)
            if not cakisir and t > simdi_dk:
                sonuc.append(t)
            t += ayarlar.SLOT_DK
    return sonuc


def _gunluk_yuk(con, uzman_id, tarih):
    return con.execute(f"SELECT COUNT(*) FROM randevular WHERE uzman_id=? AND randevu_tarihi=? "
                       f"AND durum IN ({ENGEL_SQL})", (uzman_id, tarih)).fetchone()[0]


def _saatleri_hesapla(con, adaylar, uzman_secimi, sure, tarih_d, simdi, haric_id=None):
    """adaylar: uygun uzman id'leri. uzman_secimi: belirli uzman ya da None ('Fark Etmez')."""
    gun = tarih_d.isoformat()
    sonuc = {}   # başlangıç_dk -> uzman_id
    yuk = {u: _gunluk_yuk(con, u, gun) for u in adaylar} if not uzman_secimi else {}
    for u in adaylar:
        for t in _uzman_baslangiclari(con, u, sure, tarih_d, simdi, haric_id):
            if t not in sonuc:
                sonuc[t] = u
            elif not uzman_secimi and (yuk[u], u) < (yuk[sonuc[t]], sonuc[t]):
                sonuc[t] = u   # "Fark Etmez": o saatte müsait olan, gün yükü en az uzman
    return [{"saat": saat_str(t), "uzman_id": sonuc[t]} for t in sorted(sonuc)]


def musait_saatler(con, hizmet_idleri, uzman_id, tarih_d, simdi, haric_id=None):
    hizmetler = hizmetleri_getir(con, hizmet_idleri)
    sure = sum(h["sure_dk"] for h in hizmetler)
    adaylar = uygun_uzmanlar(con, [h["hizmet_id"] for h in hizmetler], uzman_id or None)
    if uzman_id and not adaylar:
        raise IsKurali("Seçilen uzman bu hizmetleri veremiyor veya aktif değil.")
    return _saatleri_hesapla(con, adaylar, uzman_id or None, sure, tarih_d, simdi, haric_id)


def gun_musaitligi(con, hizmet_idleri, uzman_id, yil, ay, simdi):
    """Takvimde hangi günlerin tıklanabilir olduğu (US-05: geçmiş/kapalı günler pasif)."""
    hizmetler = hizmetleri_getir(con, hizmet_idleri)
    sure = sum(h["sure_dk"] for h in hizmetler)
    adaylar = uygun_uzmanlar(con, [h["hizmet_id"] for h in hizmetler], uzman_id or None)
    sonuc = {}
    d = date(yil, ay, 1)
    while d.month == ay:
        sonuc[d.isoformat()] = bool(adaylar) and any(
            _uzman_baslangiclari(con, u, sure, d, simdi) for u in adaylar)
        d += timedelta(days=1)
    return sonuc


# ============================================================ randevu oluşturma (FR-12)
def _fiyat_hesapla(con, hizmetler, kampanya_id, simdi):
    toplam = sum(h["fiyat"] for h in hizmetler)
    if not kampanya_id:
        return round(toplam, 2), None
    bugun = simdi.date().isoformat()
    k = con.execute("SELECT * FROM kampanyalar WHERE kampanya_id=? AND aktif_mi=1 "
                    "AND baslangic_tarihi<=? AND bitis_tarihi>=?", (kampanya_id, bugun, bugun)).fetchone()
    if not k:
        raise IsKurali("Seçtiğiniz kampanya artık geçerli değil.")
    if k["indirim_orani"]:
        toplam = toplam * (1 - k["indirim_orani"] / 100)
    elif k["paket_fiyati"]:
        if not any(h["kategori_adi"] == ayarlar.PAKET_KATEGORISI for h in hizmetler):
            raise IsKurali("Bu kampanya yalnızca 'Özel Konsept ve Gelin Paketleri' hizmetleriyle geçerlidir.")
        toplam = k["paket_fiyati"]
    return round(toplam, 2), k["kampanya_id"]


def _referans_uret(con, yil):
    for _ in range(50):
        kod = f"NB-{yil}-{random.randint(0, 9999):04d}"     # 12 hane: NB-2026-8492
        if not con.execute("SELECT 1 FROM randevular WHERE referans_kodu=?", (kod,)).fetchone():
            return kod
    raise IsKurali("Referans kodu üretilemedi, lütfen tekrar deneyin.", 500)


def randevu_olustur(con, *, musteri_id, hizmet_idleri, uzman_id, tarih, saat,
                    musteri_notu=None, kampanya_id=None, kaynak="web", simdi=None):
    simdi = simdi or zaman.simdi()
    tarih_d = tarih_al(tarih)
    saat = saat_al(saat)
    if musteri_notu is not None:
        musteri_notu = str(musteri_notu).strip()[:1000] or None

    try:
        # ---- Buradan COMMIT'e kadar veritabanı yazma kilidi bizde (NFR-03) ----
        with islem(con):
            hizmetler = hizmetleri_getir(con, hizmet_idleri)
            sure = sum(h["sure_dk"] for h in hizmetler)
            fiyat, kampanya_id = _fiyat_hesapla(con, hizmetler, kampanya_id, simdi)
            adaylar = uygun_uzmanlar(con, [h["hizmet_id"] for h in hizmetler], uzman_id or None)
            if uzman_id and not adaylar:
                raise IsKurali("Seçilen uzman bu hizmetleri veremiyor veya aktif değil.")

            # Müsaitliği KİLİT ALTINDA yeniden hesapla: kullanıcı ekranı açıkken
            # başkası aynı saati almış olabilir.
            slotlar = _saatleri_hesapla(con, adaylar, uzman_id or None, sure, tarih_d, simdi)
            eslesen = next((s for s in slotlar if s["saat"] == saat), None)
            if not eslesen:
                raise Cakisma("Seçtiğiniz saat dilimi az önce doldu. Lütfen güncel saatlerden birini seçin.",
                              kod_adi="APPOINTMENT_SLOT_UNAVAILABLE", alternatifler=[s["saat"] for s in slotlar][:8])

            atanan = eslesen["uzman_id"]
            bitis = saat_str(dk(saat) + sure)
            cur = con.execute(
                """INSERT INTO randevular (referans_kodu, musteri_id, uzman_id, kampanya_id,
                       randevu_tarihi, baslangic_saati, bitis_saati, uygulanan_fiyat, uygulanan_sure_dk,
                       musteri_notu, durum, olusturma_tarihi, kaynak)
                   VALUES (?,?,?,?,?,?,?,?,?,?, 'Onaylandi', ?, ?)""",
                (_referans_uret(con, tarih_d.year), musteri_id, atanan, kampanya_id,
                 tarih_d.isoformat(), saat, bitis, fiyat, sure, musteri_notu, zaman.iso(simdi), kaynak))
            rid = cur.lastrowid
            for h in hizmetler:   # her hizmetin İŞLEM ANI fiyat/süresi kopyalanır (FR-20)
                con.execute("INSERT INTO randevu_hizmetleri VALUES (?,?,?,?)",
                            (rid, h["hizmet_id"], h["fiyat"], h["sure_dk"]))
            bildirim.ekle(con, rid, "Onay")
    except IntegrityError:
        # Son güvenlik ağı: veritabanındaki UNIQUE indeks çifte kaydı yine de reddeder.
        raise Cakisma("Seçtiğiniz saat dilimi az önce doldu. Lütfen başka bir saat seçin.", kod_adi="APPOINTMENT_SLOT_UNAVAILABLE")

    bildirim.arka_planda_tetikle()
    return randevu_ozeti(con, rid)


# ============================================================ iptal / erteleme / durum
def _kendi_randevusu(con, randevu_id, aktor):
    r = randevu_ozeti(con, randevu_id)
    if not r:
        raise Bulunamadi("Randevu bulunamadı.")
    # IDOR koruması (NFR-10): üye yalnızca KENDİ randevusuna dokunabilir
    if aktor["rol"] == ayarlar.ROL_UYE and r["musteri_id"] != aktor["kullanici_id"]:
        raise Yasak("Bu randevuya erişim yetkiniz yok.")
    return r


def _on_iki_saat_kurali(r, aktor, simdi, islem_adi):
    if aktor["rol"] != ayarlar.ROL_UYE:
        return
    if baslangic_zamani(r) - simdi < timedelta(hours=ayarlar.IPTAL_ESIGI_SAAT):
        raise Cakisma(f"Randevunuza {ayarlar.IPTAL_ESIGI_SAAT} saatten az kaldığı için online {islem_adi} "
                      f"yapılamamaktadır; lütfen salonumuzla iletişime geçiniz: {ayarlar.SALON['telefon']}",
                      kod_adi="CANCELLATION_WINDOW_CLOSED", telefon=ayarlar.SALON["telefon"])


def randevu_iptal(con, randevu_id, aktor, simdi=None):
    simdi = simdi or zaman.simdi()
    with islem(con):
        r = _kendi_randevusu(con, randevu_id, aktor)
        if r["durum"] not in AKTIF_DURUMLAR:
            raise Cakisma("Bu durumdaki randevu iptal edilemez.", kod_adi="INVALID_STATUS_TRANSITION")
        _on_iki_saat_kurali(r, aktor, simdi, "iptal")
        con.execute("UPDATE randevular SET durum='IptalEdildi' WHERE randevu_id=?", (randevu_id,))
        bildirim.ekle(con, randevu_id, "Iptal")
    bildirim.arka_planda_tetikle()
    return randevu_ozeti(con, randevu_id)


def randevu_ertele(con, randevu_id, aktor, tarih, saat, simdi=None):
    """Aynı uzman, aynı hizmetler; yalnızca tarih/saat değişir. Durum 'Onaylandi'ya döner,
    böylece 24 saatlik hatırlatma yeni tarihe göre yeniden hesaplanır (FR-23)."""
    simdi = simdi or zaman.simdi()
    tarih_d, saat = tarih_al(tarih), saat_al(saat)
    with islem(con):
        r = _kendi_randevusu(con, randevu_id, aktor)
        if r["durum"] not in AKTIF_DURUMLAR:
            raise Cakisma("Bu durumdaki randevu ertelenemez.", kod_adi="INVALID_STATUS_TRANSITION")
        _on_iki_saat_kurali(r, aktor, simdi, "erteleme")
        # Süre, randevunun KAYITLI süresidir (fiyat/süre değişse bile bozulmaz)
        slotlar = _saatleri_hesapla(con, [r["uzman_id"]], r["uzman_id"], r["uygulanan_sure_dk"],
                                    tarih_d, simdi, haric_id=randevu_id)
        if saat not in [s["saat"] for s in slotlar]:
            raise Cakisma("Seçtiğiniz saat müsait değil. Lütfen başka bir saat seçin.", kod_adi="APPOINTMENT_SLOT_UNAVAILABLE",
                          alternatifler=[s["saat"] for s in slotlar][:8])
        con.execute("UPDATE randevular SET randevu_tarihi=?, baslangic_saati=?, bitis_saati=?, durum='Onaylandi' "
                    "WHERE randevu_id=?",
                    (tarih_d.isoformat(), saat, saat_str(dk(saat) + r["uygulanan_sure_dk"]), randevu_id))
        bildirim.ekle(con, randevu_id, "Onay")
    bildirim.arka_planda_tetikle()
    return randevu_ozeti(con, randevu_id)


def durum_degistir(con, randevu_id, yeni, simdi=None):
    """Yönetici/ön büro durum geçişi (FR-17). Geçersiz geçişler (örn. Tamamlandi -> IptalEdildi) reddedilir."""
    simdi = simdi or zaman.simdi()
    with islem(con):
        r = randevu_ozeti(con, randevu_id)
        if not r:
            raise Bulunamadi("Randevu bulunamadı.")
        izinli = YONETICI_GECISLERI.get(r["durum"], set())
        if yeni not in izinli:
            raise IsKurali(f"'{r['durum']}' durumundaki randevu '{yeni}' durumuna alınamaz.", kod_adi="INVALID_STATUS_TRANSITION")
        if yeni == "Gelmedi" and simdi < baslangic_zamani(r) + timedelta(minutes=ayarlar.GELMEDI_BEKLEME_DK):
            raise IsKurali(f"'Gelmedi' yalnızca randevu saatinden {ayarlar.GELMEDI_BEKLEME_DK} dakika "
                           f"sonra işaretlenebilir.")
        con.execute("UPDATE randevular SET durum=? WHERE randevu_id=?", (yeni, randevu_id))
        if yeni == "IptalEdildi":
            bildirim.ekle(con, randevu_id, "Iptal")
    if yeni == "IptalEdildi":
        bildirim.arka_planda_tetikle()
    return randevu_ozeti(con, randevu_id)


def erteleme_saatleri(con, randevu_id, aktor, tarih_d, simdi=None):
    """Erteleme ekranı için: aynı uzman, randevunun KAYITLI süresi, kendi saati boş sayılır."""
    r = _kendi_randevusu(con, randevu_id, aktor)
    return _saatleri_hesapla(con, [r["uzman_id"]], r["uzman_id"], r["uygulanan_sure_dk"], tarih_d,
                             simdi or zaman.simdi(), haric_id=randevu_id)


def erteleme_gunleri(con, randevu_id, aktor, yil, ay, simdi=None):
    r = _kendi_randevusu(con, randevu_id, aktor)
    simdi = simdi or zaman.simdi()
    sonuc, d = {}, date(yil, ay, 1)
    while d.month == ay:
        sonuc[d.isoformat()] = bool(_uzman_baslangiclari(con, r["uzman_id"], r["uygulanan_sure_dk"], d, simdi, randevu_id))
        d += timedelta(days=1)
    return sonuc
