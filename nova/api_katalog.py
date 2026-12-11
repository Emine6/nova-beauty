"""Herkese açık uçlar (giriş gerekmez): kategoriler, hizmetler, uzmanlar, kampanyalar, galeri, iletişim, ayarlar.

GET /api/categories
GET /api/services, /api/services/{id}
GET /api/experts, /api/experts/{id}, /api/experts/{id}/services
GET /api/campaigns, /api/gallery, /api/settings, /api/social, /api/health
POST /api/contact
"""
import json
import os
import re

from flask import Blueprint, jsonify, request

from . import ayarlar, guvenlik, zaman
from .api_ortak import idler, sayfa_cevabi, sayfalama
from .db import db
from .hatalar import Bulunamadi, IsKurali
from .randevu_motoru import uygun_uzmanlar

bp = Blueprint("katalog", __name__, url_prefix="/api")

GUNLER = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
HIZMET_SQL = """SELECT h.hizmet_id, h.kategori_id, k.kategori_adi, h.hizmet_adi, h.aciklama, h.sure_dk, h.fiyat,
                       h.one_cikan_mi, h.aktif_mi, h.cihaz_bilgisi, h.onerilen_seans, h.islem_oncesi_sonrasi
                FROM hizmetler h JOIN kategoriler k ON k.kategori_id = h.kategori_id"""


def slug(metin):
    t = metin.lower().translate(str.maketrans("çğıöşü", "cgiosu"))
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def hizmet_json(h):
    d = dict(h)
    d["slug"] = slug(d["hizmet_adi"])
    return d


@bp.get("/health")
def saglik():
    """Sağlık kontrolü (Bölüm 7.6): veritabanına ulaşılıyorsa 200."""
    db().execute("SELECT 1").fetchone()
    return jsonify(durum="ok", zaman=zaman.iso(zaman.simdi()))


@bp.get("/settings")
def ayarlar_ver():
    veri = {"salon": ayarlar.SALON, "yasal_uyari": ayarlar.YASAL_UYARI, "whatsapp_mesaji": ayarlar.WHATSAPP_MESAJI,
            "bugun": zaman.bugun().isoformat(), "paket_kategorisi": ayarlar.PAKET_KATEGORISI,
            "iptal_esigi_saat": ayarlar.IPTAL_ESIGI_SAAT, "maks_ileri_gun": ayarlar.MAKS_ILERI_GUN}
    if ayarlar.GELISTIRME:     # demo giriş butonları SADECE geliştirme modunda
        from .seed import DEMO_PAROLA
        veri["demo_hesaplar"] = [
            {"etiket": "Kayıtlı Üye", "ad": "Ayşe Yılmaz", "kimlik": "ayse.yilmaz@ornek.com", "parola": DEMO_PAROLA},
            {"etiket": "Salon Yöneticisi", "ad": "Tam yetki", "kimlik": "yonetici@novabeauty.test", "parola": DEMO_PAROLA},
            {"etiket": "Ön Büro", "ad": "Randevu işlemleri", "kimlik": "onburo@novabeauty.test", "parola": DEMO_PAROLA},
            {"etiket": "Uzman Estetisyen", "ad": "Selin Kaya", "kimlik": "selin.kaya@novabeauty.test", "parola": DEMO_PAROLA}]
    return jsonify(veri)


@bp.get("/categories")
def kategoriler():
    return jsonify([dict(k) for k in db().execute(
        "SELECT kategori_id, kategori_adi, kisa_ad FROM kategoriler WHERE aktif_mi = TRUE ORDER BY kategori_id")])


@bp.get("/services")
def hizmetler():
    """FR-01: yalnızca AKTİF hizmetler (US-03). Süzgeçler: categoryId, featured=1. Sayfalama: page, pageSize."""
    sql, par = HIZMET_SQL + " WHERE h.aktif_mi = TRUE AND k.aktif_mi = TRUE", []
    if request.args.get("categoryId"):
        sql += " AND h.kategori_id = ?"
        par.append(int(request.args["categoryId"]) if request.args["categoryId"].isdigit() else 0)
    if request.args.get("featured") == "1":
        sql += " AND h.one_cikan_mi = TRUE"
    sayfa, boyut, ofset = sayfalama(varsayilan=100)
    toplam = db().execute(f"SELECT COUNT(*) FROM ({sql}) t", par).fetchone()[0]
    satirlar = db().execute(sql + " ORDER BY h.kategori_id, h.hizmet_id LIMIT ? OFFSET ?", par + [boyut, ofset])
    return jsonify(sayfa_cevabi([hizmet_json(h) for h in satirlar], sayfa, boyut, toplam))


@bp.get("/services/<int:hid>")
def hizmet_detay(hid):
    h = db().execute(HIZMET_SQL + " WHERE h.hizmet_id = ? AND h.aktif_mi = TRUE", (hid,)).fetchone()
    if not h:
        raise Bulunamadi("Hizmet bulunamadı.")
    d = hizmet_json(h)
    d["sss"] = [dict(s) for s in db().execute(
        "SELECT soru, cevap FROM hizmet_sss WHERE hizmet_id = ? ORDER BY sira, sss_id", (hid,))]
    d["yasal_uyari"] = ayarlar.YASAL_UYARI      # FR-25
    return jsonify(d)


def vardiya_ozeti(satirlar):
    calisan = sorted((s["gun"], s["baslangic_saati"], s["bitis_saati"]) for s in satirlar)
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


def _uzman_json(con, u):
    hizm = [r["hizmet_adi"] for r in con.execute(
        """SELECT h.hizmet_adi, h.hizmet_id FROM uzman_hizmetleri uh JOIN hizmetler h ON h.hizmet_id = uh.hizmet_id
           WHERE uh.uzman_id = ? AND h.aktif_mi = TRUE ORDER BY h.hizmet_id""", (u["uzman_id"],))]
    vard = con.execute("SELECT gun, baslangic_saati, bitis_saati FROM uzman_vardiyalari WHERE uzman_id = ?",
                       (u["uzman_id"],)).fetchall()
    return {"uzman_id": u["uzman_id"], "ad_soyad": u["ad_soyad"], "unvan": u["unvan"],
            "deneyim_yili": u["deneyim_yili"], "uzmanlik_alanlari": u["uzmanlik_alanlari"], "biyografi": u["biyografi"],
            "sertifikalar": u["sertifikalar"], "fotograf_url": u["fotograf_url"],
            "vardiya_ozeti": vardiya_ozeti(vard), "uzmanlik": hizm[:3], "hizmet_sayisi": len(hizm)}


_UZMAN_SQL = """SELECT u.*, k.ad_soyad FROM uzmanlar u JOIN kullanicilar k ON k.kullanici_id = u.kullanici_id
                WHERE u.aktif_mi = TRUE AND k.aktif_mi = TRUE"""


@bp.get("/experts")
def uzmanlar():
    """FR-06. ?serviceIds=1,2 verilirse yalnızca o hizmetlerin HEPSİNİ verebilen uzmanlar döner (sihirbaz adım 2)."""
    con = db()
    izinli = None
    if request.args.get("serviceIds"):
        liste = idler(request.args["serviceIds"])
        izinli = set(uygun_uzmanlar(con, liste)) if liste else None
    sonuc = [_uzman_json(con, u) for u in con.execute(_UZMAN_SQL + " ORDER BY u.uzman_id")
             if izinli is None or u["uzman_id"] in izinli]
    sayfa, boyut, ofset = sayfalama(varsayilan=100)
    return jsonify(sayfa_cevabi(sonuc[ofset:ofset + boyut], sayfa, boyut, len(sonuc)))


@bp.get("/experts/<int:uid>")
def uzman_detay(uid):
    u = db().execute(_UZMAN_SQL + " AND u.uzman_id = ?", (uid,)).fetchone()
    if not u:
        raise Bulunamadi("Uzman bulunamadı.")
    return jsonify(_uzman_json(db(), u))


@bp.get("/experts/<int:uid>/services")
def uzman_hizmetleri(uid):
    if not db().execute(_UZMAN_SQL + " AND u.uzman_id = ?", (uid,)).fetchone():
        raise Bulunamadi("Uzman bulunamadı.")
    return jsonify([hizmet_json(h) for h in db().execute(
        HIZMET_SQL + """ JOIN uzman_hizmetleri uh ON uh.hizmet_id = h.hizmet_id
                        WHERE uh.uzman_id = ? AND h.aktif_mi = TRUE ORDER BY h.hizmet_id""", (uid,))])


@bp.get("/campaigns")
def kampanyalar():
    """FR-04: yalnızca bugün aktif tarih aralığında olanlar."""
    bugun = zaman.bugun().isoformat()
    return jsonify([dict(k) for k in db().execute(
        "SELECT * FROM kampanyalar WHERE aktif_mi = TRUE AND baslangic_tarihi <= ? AND bitis_tarihi >= ? "
        "ORDER BY bitis_tarihi", (bugun, bugun))])


@bp.get("/gallery")
def galeri():
    """FR-05 + FR-21: yazılı yayın onayı OLMAYAN görsel, API'den hiç çıkmaz (teknik kısıt)."""
    sql = """SELECT g.gorsel_id, g.kategori_id, k.kategori_adi, k.kisa_ad, g.once_resim, g.sonra_resim
             FROM galeri_gorselleri g JOIN kategoriler k ON k.kategori_id = g.kategori_id
             WHERE g.aktif_mi = TRUE AND g.musteri_yayin_onayi = TRUE"""
    par = []
    if request.args.get("categoryId"):
        sql += " AND g.kategori_id = ?"
        par.append(int(request.args["categoryId"]) if request.args["categoryId"].isdigit() else 0)
    return jsonify([dict(g) for g in db().execute(sql + " ORDER BY g.gorsel_id DESC", par)])


@bp.get("/social")
def sosyal():
    """FR-07 / FR-08: Google yorumları ve Instagram gönderileri (dış servis önbelleği; yoksa boş döner, uydurma veri yok)."""
    bos = {"puan": None, "yorum_sayisi": 0, "yorumlar": [], "instagram": [], "instagram_profil": None}
    try:
        with open(os.path.join(ayarlar.VERI_DIZINI, "sosyal_onbellek.json"), encoding="utf-8") as f:
            veri = json.load(f)
        return jsonify({**bos, **{k: veri[k] for k in bos if k in veri}})
    except (OSError, ValueError):
        return jsonify(bos)


@bp.post("/contact")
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
    db().execute("INSERT INTO iletisim_mesajlari (ad_soyad, telefon, mesaj, kvkk_onay_tarihi, olusturma_tarihi) VALUES (?,?,?,?,?)",
                 (ad[:80], tel, mesaj[:1000], zaman.iso(zaman.simdi()), zaman.iso(zaman.simdi())))
    return jsonify(mesaj="Mesajınız alındı. En kısa sürede sizinle iletişime geçeceğiz."), 201
