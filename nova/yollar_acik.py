"""Herkese açık uçlar (giriş gerekmez): katalog, uzmanlar, kampanyalar, galeri, iletişim."""
import json
import os
import re

from flask import Blueprint, jsonify, request

from . import ayarlar, guvenlik, zaman
from .db import db
from .hatalar import Bulunamadi, IsKurali
from .randevu_motoru import uygun_uzmanlar

bp = Blueprint("acik", __name__, url_prefix="/api")

GUNLER = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]


def slug(metin):
    t = metin.lower().translate(str.maketrans("çğıöşü", "cgiosu"))
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def hizmet_json(h):
    d = dict(h)
    d["slug"] = slug(d["hizmet_adi"])
    return d


@bp.get("/ayarlar")
def ayarlar_ver():
    veri = {"salon": ayarlar.SALON, "yasal_uyari": ayarlar.YASAL_UYARI,
            "whatsapp_mesaji": ayarlar.WHATSAPP_MESAJI, "kategoriler": ayarlar.KATEGORILER,
            "galeri_kategorileri": ayarlar.GALERI_KATEGORILERI, "bugun": zaman.bugun().isoformat(),
            "paket_kategorisi": ayarlar.PAKET_KATEGORISI, "iptal_esigi_saat": ayarlar.IPTAL_ESIGI_SAAT}
    if ayarlar.GELISTIRME:     # demo giriş butonları SADECE geliştirme modunda
        from .seed import DEMO_PAROLA
        veri["demo_hesaplar"] = [
            {"etiket": "Kayıtlı Üye", "ad": "Ayşe Yılmaz", "kimlik": "ayse.yilmaz@ornek.com", "parola": DEMO_PAROLA},
            {"etiket": "Salon Yöneticisi", "ad": "Yönetim Paneli", "kimlik": "yonetici@novabeauty.test", "parola": DEMO_PAROLA},
            {"etiket": "Uzman Estetisyen", "ad": "Selin Kaya", "kimlik": "selin.kaya@novabeauty.test", "parola": DEMO_PAROLA}]
    return jsonify(veri)


@bp.get("/hizmetler")
def hizmetler():
    """FR-01: yalnızca AKTİF hizmetler (US-03: pasif kayıtlar ziyaretçiye gösterilmez)."""
    sql = "SELECT * FROM hizmetler WHERE aktif_mi = 1"
    par = []
    if request.args.get("kategori"):
        sql += " AND kategori_adi = ?"
        par.append(request.args["kategori"])
    if request.args.get("one_cikan") == "1":
        sql += " AND one_cikan_mi = 1"
    satirlar = [hizmet_json(h) for h in db().execute(sql + " ORDER BY hizmet_id", par)]
    sira = {k: i for i, k in enumerate(ayarlar.KATEGORILER)}
    satirlar.sort(key=lambda h: (sira.get(h["kategori_adi"], 99), h["hizmet_id"]))
    return jsonify(satirlar)


@bp.get("/hizmetler/<int:hid>")
def hizmet_detay(hid):
    h = db().execute("SELECT * FROM hizmetler WHERE hizmet_id = ? AND aktif_mi = 1", (hid,)).fetchone()
    if not h:
        raise Bulunamadi("Hizmet bulunamadı.")
    d = hizmet_json(h)
    d["sss"] = [dict(s) for s in db().execute(
        "SELECT soru, cevap FROM hizmet_sss WHERE hizmet_id = ? ORDER BY sira, sss_id", (hid,))]
    d["yasal_uyari"] = ayarlar.YASAL_UYARI      # FR-25
    return jsonify(d)


def vardiya_ozeti(satirlar):
    calisan = sorted((s["gun_no"], s["baslangic_saati"], s["bitis_saati"]) for s in satirlar if s["calisiyor_mu"])
    if not calisan:
        return "Çalışma saati tanımlı değil"
    saatler = {(b, s) for _, b, s in calisan}
    gunler = [g for g, _, _ in calisan]
    if len(saatler) == 1:
        b, s = next(iter(saatler))
        ardisik = gunler == list(range(gunler[0], gunler[-1] + 1))
        gun = f"{GUNLER[gunler[0] - 1]} – {GUNLER[gunler[-1] - 1]}" if ardisik and len(gunler) > 1 else \
            ", ".join(GUNLER[g - 1] for g in gunler)
        return f"{gun} {b} – {s}"
    return ", ".join(f"{GUNLER[g - 1]} {b}–{s}" for g, b, s in calisan)


@bp.get("/uzmanlar")
def uzmanlar():
    """FR-06. ?hizmetler=1,2 verilirse yalnızca o hizmetlerin HEPSİNİ verebilen uzmanlar döner (sihirbaz adım 2)."""
    con = db()
    izinli = None
    if request.args.get("hizmetler"):
        try:
            idler = [int(x) for x in request.args["hizmetler"].split(",") if x]
        except ValueError:
            raise IsKurali("Geçersiz hizmet listesi.")
        izinli = set(uygun_uzmanlar(con, idler)) if idler else None
    sonuc = []
    for u in con.execute("""SELECT u.*, k.ad_soyad FROM uzmanlar u JOIN kullanicilar k ON k.kullanici_id = u.kullanici_id
                            WHERE u.aktif_mi = 1 AND k.aktif_mi = 1 ORDER BY u.uzman_id"""):
        if izinli is not None and u["uzman_id"] not in izinli:
            continue
        hizm = [r["hizmet_adi"] for r in con.execute(
            """SELECT h.hizmet_adi, h.hizmet_id FROM uzman_hizmetleri uh JOIN hizmetler h ON h.hizmet_id = uh.hizmet_id
               WHERE uh.uzman_id = ? AND h.aktif_mi = 1 ORDER BY h.hizmet_id""", (u["uzman_id"],))]
        vard = con.execute("SELECT * FROM uzman_vardiyalari WHERE uzman_id = ?", (u["uzman_id"],)).fetchall()
        sonuc.append({"uzman_id": u["uzman_id"], "ad_soyad": u["ad_soyad"], "unvan": u["unvan"],
                      "deneyim_yili": u["deneyim_yili"], "biyografi": u["biyografi"],
                      "sertifikalar": u["sertifikalar"], "fotograf_url": u["fotograf_url"],
                      "vardiya_ozeti": vardiya_ozeti(vard), "uzmanlik": hizm[:3], "hizmet_sayisi": len(hizm)})
    return jsonify(sonuc)


@bp.get("/kampanyalar")
def kampanyalar():
    """FR-04: yalnızca bugün aktif tarih aralığında olanlar."""
    bugun = zaman.bugun().isoformat()
    return jsonify([dict(k) for k in db().execute(
        "SELECT * FROM kampanyalar WHERE aktif_mi = 1 AND baslangic_tarihi <= ? AND bitis_tarihi >= ? "
        "ORDER BY bitis_tarihi", (bugun, bugun))])


@bp.get("/galeri")
def galeri():
    """FR-05 + FR-21: yazılı yayın onayı OLMAYAN görsel, API'den hiç çıkmaz (teknik kısıt)."""
    sql = "SELECT galeri_id, kategori_adi, hizmet_id, oncesi_uri, sonrasi_uri FROM galeri_gorselleri " \
          "WHERE aktif_mi = 1 AND musteri_yayin_onayi = 1"
    par = []
    if request.args.get("kategori"):
        sql += " AND kategori_adi = ?"
        par.append(request.args["kategori"])
    return jsonify([dict(g) for g in db().execute(sql + " ORDER BY galeri_id DESC", par)])


@bp.get("/sosyal")
def sosyal():
    """FR-07 / FR-08: Google yorumları ve Instagram gönderileri.

    Bu veriler dış servislerden (Google Business / Instagram Graph API, API anahtarı gerekir) çekilip
    `veri/sosyal_onbellek.json` dosyasına yazılmalıdır. Dosya yoksa veya servis kesintideyse sayfa
    bozulmaz: boş döner ve arayüz bu blokları gizler (NFR-05 graceful degradation).
    Uydurma yorum gösterilmez.
    """
    bos = {"puan": None, "yorum_sayisi": 0, "yorumlar": [], "instagram": [], "instagram_profil": None}
    yol = os.path.join(ayarlar.VERI_DIZINI, "sosyal_onbellek.json")
    try:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
        return jsonify({**bos, **{k: veri[k] for k in bos if k in veri}})
    except (OSError, ValueError):
        return jsonify(bos)


@bp.post("/iletisim-formu")
@guvenlik.sinirli(5)
def iletisim_formu():
    """FR-15: KVKK onayı işaretlenmeden form hem istemcide hem SUNUCUDA reddedilir."""
    v = request.get_json(silent=True) or {}
    if v.get("kvkk_onay") is not True:
        raise IsKurali("Devam etmek için KVKK Aydınlatma Metnini onaylamalısınız.")
    ad = (v.get("ad_soyad") or "").strip()
    tel = guvenlik.telefon_normalle(v.get("telefon"))
    mesaj = (v.get("mesaj") or "").strip()
    if len(ad) < 2 or not tel or len(mesaj) < 3:
        raise IsKurali("Lütfen ad soyad, geçerli bir telefon numarası ve mesaj girin.")
    db().execute("INSERT INTO iletisim_mesajlari (ad_soyad, telefon, mesaj, kvkk_onay_tarihi) VALUES (?,?,?,?)",
                 (ad[:80], tel, mesaj[:1000], zaman.iso(zaman.simdi())))
    return jsonify(mesaj="Mesajınız alındı. En kısa sürede sizinle iletişime geçeceğiz."), 201
