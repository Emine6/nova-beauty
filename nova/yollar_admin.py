"""Yönetim paneli uçları (FR-16 – FR-21). Hepsi /api/admin/* altındadır.

Tüm uçlar tek yerden korunur: oturum yoksa 401, rol 'admin' değilse 403 (NFR-02).
Bir üyenin ya da uzmanın belirteciyle bu uçlara erişmesi mümkün değildir.
"""
import os
import re
import secrets
import sqlite3
from datetime import datetime, timedelta

from flask import Blueprint, g, jsonify, request

from . import ayarlar, bildirim, randevu_motoru as rm, zaman
from .db import db, islem
from .guvenlik import mevcut_kullanici, parola_hashle, telefon_normalle, eposta_gecerli
from .hatalar import Bulunamadi, IsKurali
from .yollar_randevu import _cikti

bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@bp.before_request
def yetki_kontrolu():
    kul = mevcut_kullanici()
    if not kul:
        return jsonify(hata="Bu işlem için oturum açmalısınız.", oturum_gerekli=True), 401
    if kul["rol"] != "admin":
        return jsonify(hata="Bu işlem için yetkiniz yok."), 403
    g.kullanici = kul


# ---------------------------------------------------------------- yardımcılar
def _json():
    return request.get_json(silent=True) or {}


def _para(v, alan="Fiyat"):
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise IsKurali(f"{alan} sayısal olmalıdır.")
    if x < 0:                                  # US-12 olumsuz durum: negatif fiyat reddedilir
        raise IsKurali(f"{alan} negatif olamaz.")
    return round(x, 2)


def _tam(v, alan, min_=1):
    try:
        x = int(v)
    except (TypeError, ValueError):
        raise IsKurali(f"{alan} tam sayı olmalıdır.")
    if x < min_:
        raise IsKurali(f"{alan} en az {min_} olmalıdır.")
    return x


def _bayrak(v):
    return 1 if v in (True, 1, "1", "true") else 0


# ---------------------------------------------------------------- özet ve randevular
@bp.get("/ozet")
def ozet():
    con = db()
    tarih = request.args.get("tarih") or zaman.bugun().isoformat()
    rm.tarih_al(tarih)
    sayac = {r["durum"]: r["n"] for r in con.execute(
        "SELECT durum, COUNT(*) n FROM randevular WHERE randevu_tarihi = ? GROUP BY durum", (tarih,))}
    son30 = (zaman.bugun() - timedelta(days=30)).isoformat()
    kaynak = {r["kaynak"]: r["n"] for r in con.execute(
        "SELECT kaynak, COUNT(*) n FROM randevular WHERE randevu_tarihi >= ? AND durum != 'IptalEdildi' GROUP BY kaynak",
        (son30,))}
    toplam_k = sum(kaynak.values())
    return jsonify(
        tarih=tarih, toplam=sum(sayac.values()),
        aktif=sayac.get("Onaylandi", 0) + sayac.get("HatirlatmaGonderildi", 0), islemde=sayac.get("Islemde", 0),
        tamamlanan=sayac.get("Tamamlandi", 0), gelmedi=sayac.get("Gelmedi", 0), iptal=sayac.get("IptalEdildi", 0),
        web_payi=round(100 * kaynak.get("web", 0) / toplam_k) if toplam_k else None,   # Bölüm 3.1 başarı ölçütü
        web=kaynak.get("web", 0), manuel=kaynak.get("manuel", 0),
        basarisiz_bildirim=con.execute("SELECT COUNT(*) FROM bildirim_kuyrugu WHERE gonderim_durumu='Basarisiz'").fetchone()[0])


@bp.get("/randevular")
def randevular():
    tarih = request.args.get("tarih") or zaman.bugun().isoformat()
    rm.tarih_al(tarih)
    satirlar = db().execute(rm.LISTE_SQL + " WHERE r.randevu_tarihi = ? ORDER BY r.baslangic_saati, r.uzman_id", (tarih,))
    return jsonify([_cikti(dict(r)) for r in satirlar])


def _danisan(con, v):
    """Manuel randevuda danışanı bulur ya da oluşturur (telefonla gelen, üyeliği olmayan müşteri)."""
    if v.get("musteri_id"):
        k = con.execute("SELECT kullanici_id, aktif_mi FROM kullanicilar WHERE kullanici_id=? AND rol_id=1",
                        (v["musteri_id"],)).fetchone()
        if not k:
            raise Bulunamadi("Danışan bulunamadı.")
        return k["kullanici_id"]
    tel = telefon_normalle(v.get("telefon"))
    ad = (v.get("ad_soyad") or "").strip()
    if not tel:
        raise IsKurali("Geçerli bir telefon numarası girin.")
    k = con.execute("SELECT kullanici_id, aktif_mi FROM kullanicilar WHERE telefon = ?", (tel,)).fetchone()
    if k:
        return k["kullanici_id"]
    if len(ad) < 2:
        raise IsKurali("Yeni danışan için ad soyad girin.")
    eposta = (v.get("eposta") or "").strip().lower()
    if not eposta_gecerli(eposta) or con.execute("SELECT 1 FROM kullanicilar WHERE eposta=?", (eposta,)).fetchone():
        eposta = f"misafir-{tel}@nova.local"
    # Parola özeti '!' = bu hesaba giriş yapılamaz. Danışan isterse "Kayıt Ol" ile kendi hesabını açar.
    return con.execute("INSERT INTO kullanicilar (rol_id, ad_soyad, eposta, telefon, parola_hash, olusturma_tarihi) "
                       "VALUES (1,?,?,?,'!',?)", (ad[:80], eposta, tel, zaman.iso(zaman.simdi()))).lastrowid


@bp.post("/randevular")
def manuel_randevu():
    """FR-18: telefonla/yüzyüze alınan randevu. Aynı çakışma kontrolü uygulanır (dolu saate kayıt -> hata)."""
    v = _json()
    con = db()
    with islem(con):
        musteri = _danisan(con, v)
    ozet = rm.randevu_olustur(
        con, musteri_id=musteri, hizmet_idleri=v.get("hizmet_idleri") or [],
        uzman_id=int(v.get("uzman_id") or 0) or None, tarih=v.get("tarih"), saat=v.get("saat"),
        musteri_notu=v.get("musteri_notu"), kampanya_id=None, kaynak="manuel")
    return jsonify(randevu=_cikti(ozet), mesaj="Randevu takvime eklendi."), 201


@bp.patch("/randevular/<int:rid>/durum")
def durum(rid):
    return jsonify(randevu=_cikti(rm.durum_degistir(db(), rid, _json().get("durum"))))


@bp.post("/randevular/<int:rid>/ertele")
def ertele(rid):
    v = _json()
    return jsonify(randevu=_cikti(rm.randevu_ertele(db(), rid, g.kullanici, v.get("tarih"), v.get("saat"))))


# ---------------------------------------------------------------- hizmetler (FR-20)
def _hizmet_alanlari(v):
    ad = (v.get("hizmet_adi") or "").strip()
    kat = (v.get("kategori_adi") or "").strip()
    if len(ad) < 2 or len(kat) < 2:
        raise IsKurali("Hizmet adı ve kategori zorunludur.")
    return dict(kategori_adi=kat[:80], hizmet_adi=ad[:120], aciklama=(v.get("aciklama") or "")[:1000],
                cihaz_bilgisi=(v.get("cihaz_bilgisi") or "")[:200], onerilen_seans=_tam(v.get("onerilen_seans") or 1, "Seans sayısı"),
                guncel_fiyat=_para(v.get("guncel_fiyat")), guncel_sure_dk=_tam(v.get("guncel_sure_dk"), "Süre"),
                one_cikan_mi=_bayrak(v.get("one_cikan_mi")), aktif_mi=_bayrak(v.get("aktif_mi", 1)),
                islem_oncesi_sonrasi=(v.get("islem_oncesi_sonrasi") or "")[:1000])


def _sss_yaz(con, hid, liste):
    con.execute("DELETE FROM hizmet_sss WHERE hizmet_id=?", (hid,))
    for i, s in enumerate(liste or []):
        soru, cevap = (s.get("soru") or "").strip(), (s.get("cevap") or "").strip()
        if soru and cevap:
            con.execute("INSERT INTO hizmet_sss (hizmet_id, soru, cevap, sira) VALUES (?,?,?,?)", (hid, soru[:200], cevap[:1000], i))


@bp.get("/hizmetler")
def hizmetler():
    liste = []
    for h in db().execute("SELECT * FROM hizmetler ORDER BY aktif_mi DESC, hizmet_id"):
        d = dict(h)
        d["sss"] = [dict(s) for s in db().execute("SELECT soru, cevap FROM hizmet_sss WHERE hizmet_id=? ORDER BY sira", (h["hizmet_id"],))]
        liste.append(d)
    return jsonify(liste)


@bp.post("/hizmetler")
def hizmet_ekle():
    v = _json()
    a = _hizmet_alanlari(v)
    con = db()
    with islem(con):
        cols = ",".join(a)
        hid = con.execute(f"INSERT INTO hizmetler ({cols}) VALUES ({','.join('?' * len(a))})", list(a.values())).lastrowid
        _sss_yaz(con, hid, v.get("sss"))
    return jsonify(hizmet_id=hid, mesaj="Hizmet eklendi."), 201


@bp.put("/hizmetler/<int:hid>")
def hizmet_guncelle(hid):
    """Fiyat/süre değişikliği YALNIZCA yeni randevulara yansır: eski randevular kendi `uygulanan_fiyat`
    ve `uygulanan_sure_dk` değerlerini taşıdığı için bu UPDATE onlara dokunmaz (FR-20)."""
    v = _json()
    a = _hizmet_alanlari(v)
    con = db()
    with islem(con):
        if not con.execute("SELECT 1 FROM hizmetler WHERE hizmet_id=?", (hid,)).fetchone():
            raise Bulunamadi("Hizmet bulunamadı.")
        con.execute(f"UPDATE hizmetler SET {','.join(k + '=?' for k in a)} WHERE hizmet_id=?", list(a.values()) + [hid])
        _sss_yaz(con, hid, v.get("sss"))
    return jsonify(mesaj="Hizmet güncellendi.")


@bp.delete("/hizmetler/<int:hid>")
def hizmet_pasife_al(hid):
    """Fiziksel silme YOK: aktif_mi = 0 (mantıksal pasifleştirme). Geçmiş randevular bozulmaz."""
    db().execute("UPDATE hizmetler SET aktif_mi=0, one_cikan_mi=0 WHERE hizmet_id=?", (hid,))
    return jsonify(mesaj="Hizmet pasife alındı.")


# ---------------------------------------------------------------- kampanyalar (FR-21)
def _kampanya_alanlari(v):
    baslik = (v.get("baslik") or "").strip()
    if len(baslik) < 2:
        raise IsKurali("Kampanya başlığı zorunludur.")
    rm.tarih_al(v.get("baslangic_tarihi")), rm.tarih_al(v.get("bitis_tarihi"))
    if v["bitis_tarihi"] < v["baslangic_tarihi"]:
        raise IsKurali("Bitiş tarihi başlangıçtan önce olamaz.")
    oran = _para(v["indirim_orani"], "İndirim oranı") if v.get("indirim_orani") not in (None, "") else None
    paket = _para(v["paket_tutari"], "Paket tutarı") if v.get("paket_tutari") not in (None, "") else None
    if oran is None and paket is None:
        raise IsKurali("İndirim oranı veya paket tutarından birini girin.")
    if oran is not None and oran > 100:
        raise IsKurali("İndirim oranı 100'den büyük olamaz.")
    return dict(baslik=baslik[:120], icerik_aciklamasi=(v.get("icerik_aciklamasi") or "")[:600], indirim_orani=oran,
                paket_tutari=paket, baslangic_tarihi=v["baslangic_tarihi"], bitis_tarihi=v["bitis_tarihi"],
                aktif_mi=_bayrak(v.get("aktif_mi", 1)))


@bp.get("/kampanyalar")
def kampanyalar():
    return jsonify([dict(k) for k in db().execute("SELECT * FROM kampanyalar ORDER BY aktif_mi DESC, bitis_tarihi DESC")])


@bp.post("/kampanyalar")
def kampanya_ekle():
    a = _kampanya_alanlari(_json())
    kid = db().execute(f"INSERT INTO kampanyalar ({','.join(a)}) VALUES ({','.join('?' * len(a))})", list(a.values())).lastrowid
    return jsonify(kampanya_id=kid, mesaj="Kampanya yayınlandı."), 201


@bp.put("/kampanyalar/<int:kid>")
def kampanya_guncelle(kid):
    a = _kampanya_alanlari(_json())
    db().execute(f"UPDATE kampanyalar SET {','.join(k + '=?' for k in a)} WHERE kampanya_id=?", list(a.values()) + [kid])
    return jsonify(mesaj="Kampanya güncellendi.")


@bp.delete("/kampanyalar/<int:kid>")
def kampanya_pasife_al(kid):
    db().execute("UPDATE kampanyalar SET aktif_mi=0 WHERE kampanya_id=?", (kid,))
    return jsonify(mesaj="Kampanya pasife alındı.")


# ---------------------------------------------------------------- galeri (FR-21, KVKK kontrollü)
_URI = re.compile(r"^(https?://|/static/)\S+$")


@bp.get("/galeri")
def galeri():
    return jsonify([dict(r) for r in db().execute("SELECT * FROM galeri_gorselleri ORDER BY aktif_mi DESC, galeri_id DESC")])


@bp.post("/galeri")
def galeri_ekle():
    v = _json()
    # FR-21: yazılı yayın onayı kutusu işaretlenmeden görsel KAYDEDİLMEZ (sunucu tarafı kontrol)
    if v.get("musteri_yayin_onayi") is not True:
        raise IsKurali("Müşteriden yazılı KVKK ve yayın onam formu alındığını onaylamadan görsel yayınlanamaz.")
    once, sonra, kat = (v.get("oncesi_uri") or "").strip(), (v.get("sonrasi_uri") or "").strip(), (v.get("kategori_adi") or "").strip()
    if not (_URI.match(once) and _URI.match(sonra)) or not kat:
        raise IsKurali("Kategori, öncesi ve sonrası görselleri zorunludur.")
    gid = db().execute("INSERT INTO galeri_gorselleri (hizmet_id, kategori_adi, oncesi_uri, sonrasi_uri, musteri_yayin_onayi) "
                       "VALUES (?,?,?,?,1)", (v.get("hizmet_id") or None, kat[:60], once, sonra)).lastrowid
    return jsonify(galeri_id=gid, mesaj="Görsel yayına alındı."), 201


@bp.delete("/galeri/<int:gid>")
def galeri_pasife_al(gid):
    db().execute("UPDATE galeri_gorselleri SET aktif_mi=0 WHERE galeri_id=?", (gid,))
    return jsonify(mesaj="Görsel yayından kaldırıldı.")


_IMZA = {b"\xff\xd8\xff": "jpg", b"\x89PNG\r\n\x1a\n": "png"}


@bp.post("/galeri/yukle")
def galeri_yukle():
    """Görsel yükleme. Dosya uzantısına değil İÇERİĞİNE (ilk baytlar) bakılır; yalnızca JPG/PNG/WebP kabul edilir."""
    f = request.files.get("dosya")
    if not f:
        raise IsKurali("Dosya seçilmedi.")
    ham = f.read(5 * 1024 * 1024 + 1)
    if len(ham) > 5 * 1024 * 1024:
        raise IsKurali("Dosya 5 MB'dan büyük olamaz.", 413)
    uz = next((e for imza, e in _IMZA.items() if ham.startswith(imza)), None)
    if not uz and ham[:4] == b"RIFF" and ham[8:12] == b"WEBP":
        uz = "webp"
    if not uz:
        raise IsKurali("Yalnızca JPG, PNG veya WebP görsel yükleyebilirsiniz.")
    klasor = os.path.join(ayarlar.KOK, "static", "yuklemeler")
    os.makedirs(klasor, exist_ok=True)
    ad = f"{secrets.token_hex(8)}.{uz}"
    with open(os.path.join(klasor, ad), "wb") as dosya:
        dosya.write(ham)
    return jsonify(url=f"/static/yuklemeler/{ad}"), 201


# ---------------------------------------------------------------- uzmanlar, vardiya, izin (FR-19)
@bp.get("/uzmanlar")
def uzmanlar():
    con = db()
    cikti = []
    for u in con.execute("SELECT u.*, k.ad_soyad FROM uzmanlar u JOIN kullanicilar k ON k.kullanici_id=u.kullanici_id ORDER BY u.uzman_id"):
        d = dict(u)
        d["hizmet_idleri"] = [r[0] for r in con.execute("SELECT hizmet_id FROM uzman_hizmetleri WHERE uzman_id=?", (u["uzman_id"],))]
        d["vardiyalar"] = [dict(r) for r in con.execute("SELECT gun_no, baslangic_saati, bitis_saati, calisiyor_mu FROM uzman_vardiyalari "
                                                         "WHERE uzman_id=? ORDER BY gun_no", (u["uzman_id"],))]
        d["izinler"] = [dict(r) for r in con.execute("SELECT * FROM uzman_izinleri WHERE uzman_id=? AND substr(bitis_zamani,1,10) >= ? "
                                                      "ORDER BY baslangic_zamani LIMIT 60", (u["uzman_id"], zaman.bugun().isoformat()))]
        cikti.append(d)
    return jsonify(cikti)


@bp.put("/uzmanlar/<int:uid>")
def uzman_guncelle(uid):
    v = _json()
    con = db()
    with islem(con):
        if not con.execute("SELECT 1 FROM uzmanlar WHERE uzman_id=?", (uid,)).fetchone():
            raise Bulunamadi("Uzman bulunamadı.")
        con.execute("UPDATE uzmanlar SET unvan=?, deneyim_yili=?, biyografi=?, sertifikalar=?, aktif_mi=? WHERE uzman_id=?",
                    ((v.get("unvan") or "").strip()[:120] or "Uzman", _tam(v.get("deneyim_yili") or 0, "Deneyim", 0),
                     (v.get("biyografi") or "")[:800], (v.get("sertifikalar") or "")[:400], _bayrak(v.get("aktif_mi", 1)), uid))
        if "hizmet_idleri" in v:
            con.execute("DELETE FROM uzman_hizmetleri WHERE uzman_id=?", (uid,))
            for hid in {int(x) for x in v["hizmet_idleri"]}:
                con.execute("INSERT INTO uzman_hizmetleri VALUES (?,?)", (uid, hid))
    return jsonify(mesaj="Uzman bilgileri güncellendi.")


def _saat(v, alan):
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", str(v or "")):
        raise IsKurali(f"{alan} biçimi SS:DD olmalıdır.")
    return v


@bp.put("/uzmanlar/<int:uid>/vardiya")
def vardiya_guncelle(uid):
    """Haftalık standart çalışma saatleri. Kapatılan günler sihirbazda otomatik pasif olur."""
    liste = _json().get("vardiyalar") or []
    con = db()
    with islem(con):
        for s in liste:
            gun = _tam(s.get("gun_no"), "Gün", 1)
            if gun > 7:
                raise IsKurali("Gün 1-7 arasında olmalıdır.")
            b, e = _saat(s.get("baslangic_saati"), "Başlangıç"), _saat(s.get("bitis_saati"), "Bitiş")
            if b >= e:
                raise IsKurali("Bitiş saati başlangıçtan sonra olmalıdır.")
            con.execute("""INSERT INTO uzman_vardiyalari (uzman_id, gun_no, baslangic_saati, bitis_saati, calisiyor_mu)
                           VALUES (?,?,?,?,?) ON CONFLICT(uzman_id, gun_no) DO UPDATE SET
                           baslangic_saati=excluded.baslangic_saati, bitis_saati=excluded.bitis_saati,
                           calisiyor_mu=excluded.calisiyor_mu""", (uid, gun, b, e, _bayrak(s.get("calisiyor_mu"))))
    return jsonify(mesaj="Çalışma saatleri kaydedildi.")


@bp.post("/uzmanlar/<int:uid>/izin")
def izin_ekle(uid):
    """Mola / izin / rapor bloğu. `tekrar_gun` > 1 ise aynı saat aralığı art arda günler için eklenir
    (örn. her gün 13:00-14:00 öğle molası, 30 gün)."""
    v = _json()
    try:
        b = datetime.strptime(v.get("baslangic", ""), "%Y-%m-%d %H:%M")
        e = datetime.strptime(v.get("bitis", ""), "%Y-%m-%d %H:%M")
    except ValueError:
        raise IsKurali("Tarih biçimi YYYY-AA-GG SS:DD olmalıdır.")
    if e <= b:
        raise IsKurali("Bitiş, başlangıçtan sonra olmalıdır.")
    tekrar = min(_tam(v.get("tekrar_gun") or 1, "Tekrar", 1), 366)
    neden = (v.get("neden") or "İzin").strip()[:60]
    con = db()
    cakisan = 0
    with islem(con):
        if not con.execute("SELECT 1 FROM uzmanlar WHERE uzman_id=?", (uid,)).fetchone():
            raise Bulunamadi("Uzman bulunamadı.")
        for i in range(tekrar):
            bb, ee = b + timedelta(days=i), e + timedelta(days=i)
            con.execute("INSERT INTO uzman_izinleri (uzman_id, baslangic_zamani, bitis_zamani, neden) VALUES (?,?,?,?)",
                        (uid, bb.strftime("%Y-%m-%d %H:%M"), ee.strftime("%Y-%m-%d %H:%M"), neden))
            # Bu bloğa denk gelen MEVCUT randevu varsa yöneticiyi uyarmak için say (otomatik iptal edilmez)
            for r in con.execute(f"SELECT randevu_tarihi, baslangic_saati, bitis_saati FROM randevular WHERE uzman_id=? "
                                 f"AND durum IN ({rm.ENGEL_SQL}) AND randevu_tarihi BETWEEN ? AND ?",
                                 (uid, bb.date().isoformat(), ee.date().isoformat())):
                rb = zaman.ayristir_zaman(r["randevu_tarihi"], r["baslangic_saati"])
                re_ = zaman.ayristir_zaman(r["randevu_tarihi"], r["bitis_saati"])
                if rb < ee and re_ > bb:
                    cakisan += 1
    return jsonify(mesaj="Zaman bloğu eklendi.", cakisan_randevu=cakisan), 201


@bp.delete("/izinler/<int:iid>")
def izin_sil(iid):
    db().execute("DELETE FROM uzman_izinleri WHERE izin_id=?", (iid,))
    return jsonify(mesaj="Blok kaldırıldı.")


# ---------------------------------------------------------------- analiz, üyeler (FR-21, US-15)
@bp.get("/analiz")
def analiz():
    bas = request.args.get("bas") or (zaman.bugun() - timedelta(days=90)).isoformat()
    bit = request.args.get("bit") or (zaman.bugun() + timedelta(days=90)).isoformat()
    rm.tarih_al(bas), rm.tarih_al(bit)
    con = db()
    kosul = "r.durum IN ('Tamamlandi','Onaylandi','HatirlatmaGonderildi','Islemde') AND r.randevu_tarihi BETWEEN ? AND ?"
    en_cok = [dict(r) for r in con.execute(
        f"""SELECT h.hizmet_adi, h.kategori_adi, COUNT(*) AS adet, COUNT(DISTINCT r.musteri_id) AS uye_sayisi
            FROM randevu_hizmetleri rh JOIN randevular r ON r.randevu_id = rh.randevu_id
            JOIN hizmetler h ON h.hizmet_id = rh.hizmet_id WHERE {kosul}
            GROUP BY h.hizmet_id ORDER BY adet DESC, h.hizmet_adi LIMIT 15""", (bas, bit))]
    uye_islem = [dict(r) for r in con.execute(
        f"""SELECT k.kullanici_id, k.ad_soyad, k.telefon, h.hizmet_adi, COUNT(*) AS adet, MAX(r.randevu_tarihi) AS son_tarih
            FROM randevu_hizmetleri rh JOIN randevular r ON r.randevu_id = rh.randevu_id
            JOIN kullanicilar k ON k.kullanici_id = r.musteri_id JOIN hizmetler h ON h.hizmet_id = rh.hizmet_id
            WHERE {kosul} GROUP BY k.kullanici_id, h.hizmet_id ORDER BY k.ad_soyad, adet DESC""", (bas, bit))]
    return jsonify(bas=bas, bit=bit, en_cok=en_cok, uye_islem=uye_islem, veri_var=bool(en_cok))


@bp.get("/uyeler")
def uyeler():
    return jsonify([dict(r) for r in db().execute(
        """SELECT k.kullanici_id, k.ad_soyad, k.telefon, k.eposta, k.aktif_mi, k.kvkk_onay_tarihi,
                  COUNT(r.randevu_id) AS randevu_sayisi,
                  SUM(CASE WHEN r.durum='Gelmedi' THEN 1 ELSE 0 END) AS gelmedi_sayisi
           FROM kullanicilar k LEFT JOIN randevular r ON r.musteri_id = k.kullanici_id
           WHERE k.rol_id = 1 AND k.eposta NOT LIKE 'anonim-%'
           GROUP BY k.kullanici_id ORDER BY gelmedi_sayisi DESC, k.ad_soyad""")])


@bp.patch("/uyeler/<int:kid>")
def uye_durumu(kid):
    """R-07: kötü niyetli / ardışık 'Gelmedi' olan hesabı pasife al (aktif_mi = 0); saatleri takvime geri açılır."""
    con = db()
    aktif = _bayrak(_json().get("aktif_mi"))
    with islem(con):
        if not con.execute("SELECT 1 FROM kullanicilar WHERE kullanici_id=? AND rol_id=1", (kid,)).fetchone():
            raise Bulunamadi("Üye bulunamadı.")
        con.execute("UPDATE kullanicilar SET aktif_mi=? WHERE kullanici_id=?", (aktif, kid))
        if not aktif:
            for r in con.execute("SELECT randevu_id FROM randevular WHERE musteri_id=? AND durum IN ('Onaylandi','HatirlatmaGonderildi') "
                                 "AND randevu_tarihi >= ?", (kid, zaman.bugun().isoformat())).fetchall():
                con.execute("UPDATE randevular SET durum='IptalEdildi' WHERE randevu_id=?", (r[0],))
                bildirim.ekle(con, r[0], "Iptal")
    bildirim.arka_planda_tetikle()
    return jsonify(mesaj="Hesap pasife alındı." if not aktif else "Hesap yeniden aktif.")


# ---------------------------------------------------------------- bildirim uyarıları, iletişim mesajları
@bp.get("/bildirimler")
def bildirimler():
    """FR-24: 3 denemede de gönderilemeyen mesajlar burada uyarı olarak görünür; ön büro müşteriyi arar."""
    satirlar = db().execute(
        """SELECT b.*, r.referans_kodu FROM bildirim_kuyrugu b JOIN randevular r ON r.randevu_id = b.randevu_id
           WHERE b.gonderim_durumu IN ('Basarisiz','Bekliyor') ORDER BY b.bildirim_id DESC LIMIT 100""")
    return jsonify([dict(r) for r in satirlar])


@bp.post("/bildirimler/<int:bid>/tekrar")
def bildirim_tekrar(bid):
    db().execute("UPDATE bildirim_kuyrugu SET gonderim_durumu='Bekliyor', deneme_sayisi=0, son_deneme_zamani=NULL WHERE bildirim_id=?", (bid,))
    bildirim.arka_planda_tetikle()
    return jsonify(mesaj="Mesaj yeniden kuyruğa alındı.")


@bp.get("/mesajlar")
def mesajlar():
    return jsonify([dict(r) for r in db().execute("SELECT * FROM iletisim_mesajlari ORDER BY mesaj_id DESC LIMIT 100")])
