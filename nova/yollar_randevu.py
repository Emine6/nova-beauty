"""Üye randevu uçları (FR-10 – FR-14) ve uzmanın salt-okunur takvimi (FR-16)."""
from datetime import timedelta

from flask import Blueprint, g, jsonify, request

from . import ayarlar, randevu_motoru as rm, zaman
from .db import db
from .guvenlik import giris_gerekli, rol_gerekli, sinirli
from .hatalar import IsKurali

bp = Blueprint("randevu", __name__, url_prefix="/api")


def _idler(metin):
    try:
        return [int(x) for x in (metin or "").split(",") if x]
    except ValueError:
        raise IsKurali("Geçersiz hizmet listesi.")


def _uzman_param():
    """'0' veya boş = 'Fark Etmez'."""
    try:
        return int(request.args.get("uzman") or 0) or None
    except ValueError:
        raise IsKurali("Geçersiz uzman.")


@bp.get("/musaitlik")
@giris_gerekli
def musaitlik():
    """FR-11: seçilen hizmetlerin TOPLAM süresini kesintisiz karşılayan boş başlangıç saatleri."""
    idler = _idler(request.args.get("hizmet"))
    tarih_d = rm.tarih_al(request.args.get("tarih"))
    hizmetler = rm.hizmetleri_getir(db(), idler)
    slotlar = rm.musait_saatler(db(), idler, _uzman_param(), tarih_d, zaman.simdi())
    return jsonify(slotlar=slotlar,
                   toplam_sure_dk=sum(h["guncel_sure_dk"] for h in hizmetler),
                   toplam_fiyat=sum(h["guncel_fiyat"] for h in hizmetler))


@bp.get("/musaitlik/gunler")
@giris_gerekli
def musaitlik_gunler():
    """Takvimde hangi günlerin seçilebilir olduğu (geçmiş/kapalı/dolu günler pasif)."""
    ay = request.args.get("ay") or ""
    try:
        yil, ayn = map(int, ay.split("-"))
        assert 1 <= ayn <= 12
    except (ValueError, AssertionError):
        raise IsKurali("Geçersiz ay. Biçim: YYYY-AA")
    return jsonify(gunler=rm.gun_musaitligi(db(), _idler(request.args.get("hizmet")), _uzman_param(),
                                            yil, ayn, zaman.simdi()))


@bp.post("/randevular")
@rol_gerekli("musteri")
@sinirli(30)
def randevu_olustur():
    """FR-12: kayıt, oturum açmış üyenin kimliğiyle (musteri_id) yapılır; istemciden gelen kimlik DİKKATE ALINMAZ."""
    v = request.get_json(silent=True) or {}
    # FR-15 / US-06: KVKK onayı sunucu tarafında da zorunlu
    if v.get("kvkk_onay") is not True:
        raise IsKurali("Randevu oluşturmak için KVKK Aydınlatma Metnini onaylamalısınız.")
    ozet = rm.randevu_olustur(
        db(), musteri_id=g.kullanici["kullanici_id"], hizmet_idleri=v.get("hizmet_idleri") or [],
        uzman_id=int(v.get("uzman_id") or 0) or None, tarih=v.get("tarih"), saat=v.get("saat"),
        musteri_notu=v.get("musteri_notu"), kampanya_id=v.get("kampanya_id") or None, kaynak="web")
    return jsonify(randevu=_cikti(ozet), mesaj="Randevunuz Başarıyla Oluşturuldu ve Onaylandı"), 201


def _cikti(r, gizle_not=False):
    """Randevu satırını JSON'a hazırlar. Üyenin kendi randevusunda iptal/erteleme izni de hesaplanır."""
    k = {a: r[a] for a in ("randevu_id", "referans_kodu", "randevu_tarihi", "baslangic_saati", "bitis_saati",
                           "uygulanan_fiyat", "uygulanan_sure_dk", "durum", "hizmet_adlari", "uzman_ad",
                           "uzman_unvan", "musteri_ad", "musteri_telefon", "kaynak", "kampanya_id", "uzman_id")}
    if not gizle_not:
        k["musteri_notu"] = r["musteri_notu"]
    kalan = rm.baslangic_zamani(r) - zaman.simdi()
    aktif = r["durum"] in rm.AKTIF_DURUMLAR
    k["degistirilebilir"] = aktif and kalan >= timedelta(hours=ayarlar.IPTAL_ESIGI_SAAT)
    k["gecmis_mi"] = r["durum"] in rm.SON_DURUMLAR
    k["salon_telefonu"] = ayarlar.SALON["telefon"]
    return k


@bp.get("/randevularim")
@rol_gerekli("musteri")
def randevularim():
    """FR-14 / US-09: YALNIZCA oturumdaki üyenin randevuları (URL'den kimlik alınmaz -> IDOR yok)."""
    satirlar = db().execute(rm.LISTE_SQL + " WHERE r.musteri_id = ? ORDER BY r.randevu_tarihi DESC, r.baslangic_saati DESC",
                            (g.kullanici["kullanici_id"],)).fetchall()
    return jsonify([_cikti(dict(r)) for r in satirlar])


@bp.post("/randevular/<int:rid>/iptal")
@rol_gerekli("musteri")
def randevu_iptal(rid):
    return jsonify(randevu=_cikti(rm.randevu_iptal(db(), rid, g.kullanici)), mesaj="Randevunuz iptal edildi.")


@bp.post("/randevular/<int:rid>/ertele")
@rol_gerekli("musteri")
def randevu_ertele(rid):
    v = request.get_json(silent=True) or {}
    return jsonify(randevu=_cikti(rm.randevu_ertele(db(), rid, g.kullanici, v.get("tarih"), v.get("saat"))),
                   mesaj="Randevunuz ertelendi.")


@bp.get("/randevular/<int:rid>/musaitlik")
@rol_gerekli("musteri", "admin")
def erteleme_musaitlik(rid):
    tarih_d = rm.tarih_al(request.args.get("tarih"))
    return jsonify(slotlar=rm.erteleme_saatleri(db(), rid, g.kullanici, tarih_d))


@bp.get("/randevular/<int:rid>/musaitlik/gunler")
@rol_gerekli("musteri", "admin")
def erteleme_gunleri(rid):
    try:
        yil, ay = map(int, (request.args.get("ay") or "").split("-"))
        assert 1 <= ay <= 12
    except (ValueError, AssertionError):
        raise IsKurali("Geçersiz ay. Biçim: YYYY-AA")
    return jsonify(gunler=rm.erteleme_gunleri(db(), rid, g.kullanici, yil, ay))


# ---------------------------------------------------------------- uzman paneli (salt okunur)
@bp.get("/uzman/takvim")
@rol_gerekli("uzman")
def uzman_takvim():
    """FR-16: uzman YALNIZCA kendisine atanmış seansları ve o danışanların notlarını (salt okunur) görür."""
    u = db().execute("SELECT uzman_id FROM uzmanlar WHERE kullanici_id = ?", (g.kullanici["kullanici_id"],)).fetchone()
    if not u:
        raise IsKurali("Uzman profiliniz bulunamadı.", 404)
    bas = request.args.get("bas") or zaman.bugun().isoformat()
    bit = request.args.get("bit") or (zaman.bugun() + timedelta(days=14)).isoformat()
    rm.tarih_al(bas), rm.tarih_al(bit)
    satirlar = db().execute(
        rm.LISTE_SQL + " WHERE r.uzman_id = ? AND r.randevu_tarihi BETWEEN ? AND ? "
                       "AND r.durum NOT IN ('IptalEdildi') ORDER BY r.randevu_tarihi, r.baslangic_saati",
        (u["uzman_id"], bas, bit)).fetchall()
    cikti = []
    for r in satirlar:
        c = _cikti(dict(r))
        c.pop("musteri_telefon", None)    # uzmanın telefona ihtiyacı yok (veri en azlığı)
        cikti.append(c)
    return jsonify(randevular=cikti, uzman=g.kullanici["ad_soyad"])
