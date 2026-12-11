"""Müsaitlik ve randevu uçları (FR-10 – FR-14, FR-16).

GET   /api/availability?date=&serviceIds=&expertId=       200; 400
GET   /api/availability/days?month=YYYY-AA&serviceIds=&expertId=
POST  /api/appointments                                   201; 401/409/422
GET   /api/appointments/mine                              200; 401
GET   /api/appointments/{id}                              200; 403/404
PATCH /api/appointments/{id}/reschedule                   200; 403/404/409/422
POST  /api/appointments/{id}/cancel                       204; 403/404/409
GET   /api/appointments/{id}/availability[/days]          erteleme ekranı
GET   /api/expert/appointments                            uzmanın salt-okunur takvimi
"""
from datetime import timedelta

from flask import Blueprint, g, jsonify, make_response, request

from . import ayarlar, randevu_motoru as rm, zaman
from .api_ortak import govde, idler, sayfa_cevabi, sayfalama
from .db import db
from .guvenlik import denetim, rol_gerekli, sinirli, giris_gerekli
from .hatalar import Bulunamadi, IsKurali, Yasak

bp = Blueprint("randevu", __name__, url_prefix="/api")


def _uzman_param():
    """expertId yok / 0 = 'Fark Etmez'."""
    try:
        return int(request.args.get("expertId") or 0) or None
    except ValueError:
        raise IsKurali("Geçersiz expertId.", 400)


def _gerekli(ad):
    if not request.args.get(ad):
        raise IsKurali(f"'{ad}' parametresi zorunludur.", 400)
    return request.args[ad]


def _ay():
    ay = _gerekli("month")
    try:
        yil, ayn = map(int, ay.split("-"))
        assert 1 <= ayn <= 12
    except (ValueError, AssertionError):
        raise IsKurali("Geçersiz month. Biçim: YYYY-AA", 400)
    return yil, ayn


@bp.get("/availability")
@sinirli(120)
def musaitlik():
    """FR-11: seçilen hizmetlerin TOPLAM süresini kesintisiz karşılayan boş başlangıç saatleri."""
    liste = idler(_gerekli("serviceIds"))
    tarih_d = rm.tarih_al(_gerekli("date"))
    hizmetler = rm.hizmetleri_getir(db(), liste)
    slotlar = rm.musait_saatler(db(), liste, _uzman_param(), tarih_d, zaman.simdi())
    return jsonify(slotlar=slotlar, toplam_sure_dk=sum(h["sure_dk"] for h in hizmetler),
                   toplam_fiyat=sum(h["fiyat"] for h in hizmetler))


@bp.get("/availability/days")
@sinirli(120)
def musaitlik_gunler():
    """Takvimde hangi günlerin seçilebilir olduğu (geçmiş/kapalı/dolu günler pasif)."""
    yil, ayn = _ay()
    return jsonify(gunler=rm.gun_musaitligi(db(), idler(_gerekli("serviceIds")), _uzman_param(), yil, ayn, zaman.simdi()))


def _cikti(r, gizle_not=False):
    """Randevu satırını JSON'a hazırlar. İptal/erteleme izni de hesaplanır."""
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


@bp.post("/appointments")
@rol_gerekli(ayarlar.ROL_UYE)
@sinirli(30)
def randevu_olustur():
    """FR-12: kayıt, oturum açmış üyenin kimliğiyle (musteri_id) yapılır; istemciden gelen kimlik/fiyat/süre DİKKATE ALINMAZ."""
    v = govde()
    if v.get("kvkk_onay") is not True:          # FR-15 / US-06: sunucu tarafında da zorunlu
        raise IsKurali("Randevu oluşturmak için KVKK Aydınlatma Metnini onaylamalısınız.")
    ozet = rm.randevu_olustur(
        db(), musteri_id=g.kullanici["kullanici_id"], hizmet_idleri=v.get("serviceIds") or [],
        uzman_id=int(v.get("expertId") or 0) or None, tarih=v.get("date"), saat=v.get("time"),
        musteri_notu=v.get("note"), kampanya_id=v.get("campaignId") or None, kaynak="web")
    denetim("randevu.olustur", "randevu", ozet["randevu_id"])
    return jsonify(randevu=_cikti(ozet), mesaj="Randevunuz Başarıyla Oluşturuldu ve Onaylandı"), 201


@bp.get("/appointments/mine")
@rol_gerekli(ayarlar.ROL_UYE)
def randevularim():
    """FR-14 / US-09: YALNIZCA oturumdaki üyenin randevuları (URL'den kimlik alınmaz -> IDOR yok)."""
    sayfa, boyut, ofset = sayfalama(varsayilan=100)
    kid = g.kullanici["kullanici_id"]
    toplam = db().execute("SELECT COUNT(*) FROM randevular WHERE musteri_id = ?", (kid,)).fetchone()[0]
    satirlar = db().execute(rm.LISTE_SQL + " WHERE r.musteri_id = ? ORDER BY r.randevu_tarihi DESC, r.baslangic_saati DESC "
                                           "LIMIT ? OFFSET ?", (kid, boyut, ofset)).fetchall()
    return jsonify(sayfa_cevabi([_cikti(dict(r)) for r in satirlar], sayfa, boyut, toplam))


def _erisilebilir_randevu(rid):
    """Kimlik -> rol -> KAYNAK SAHİPLİĞİ sırasıyla denetler (Bölüm 7.2). NFR-10: ID tahmini erişim vermez."""
    r = rm.randevu_ozeti(db(), rid)
    if not r:
        raise Bulunamadi("Randevu bulunamadı.")
    k = g.kullanici
    if k["rol"] == ayarlar.ROL_UYE and r["musteri_id"] != k["kullanici_id"]:
        raise Yasak("Bu randevuya erişim yetkiniz yok.")
    if k["rol"] == ayarlar.ROL_UZMAN:
        u = db().execute("SELECT uzman_id FROM uzmanlar WHERE kullanici_id = ?", (k["kullanici_id"],)).fetchone()
        if not u or u["uzman_id"] != r["uzman_id"]:
            raise Yasak("Bu randevuya erişim yetkiniz yok.")
    return r


@bp.get("/appointments/<int:rid>")
@giris_gerekli
def randevu_detay(rid):
    r = _erisilebilir_randevu(rid)
    c = _cikti(r)
    if g.kullanici["rol"] == ayarlar.ROL_UZMAN:
        c.pop("musteri_telefon", None)
    return jsonify(c)


@bp.post("/appointments/<int:rid>/cancel")
@rol_gerekli(ayarlar.ROL_UYE)
def randevu_iptal(rid):
    rm.randevu_iptal(db(), rid, g.kullanici)
    denetim("randevu.iptal", "randevu", rid)
    return make_response("", 204)


@bp.patch("/appointments/<int:rid>/reschedule")
@rol_gerekli(ayarlar.ROL_UYE)
def randevu_ertele(rid):
    v = govde()
    r = rm.randevu_ertele(db(), rid, g.kullanici, v.get("date"), v.get("time"))
    denetim("randevu.ertele", "randevu", rid)
    return jsonify(randevu=_cikti(r), mesaj="Randevunuz ertelendi.")


@bp.get("/appointments/<int:rid>/availability")
@rol_gerekli(ayarlar.ROL_UYE, *ayarlar.PERSONEL)
def erteleme_musaitlik(rid):
    tarih_d = rm.tarih_al(_gerekli("date"))
    return jsonify(slotlar=rm.erteleme_saatleri(db(), rid, g.kullanici, tarih_d))


@bp.get("/appointments/<int:rid>/availability/days")
@rol_gerekli(ayarlar.ROL_UYE, *ayarlar.PERSONEL)
def erteleme_gunleri(rid):
    yil, ay = _ay()
    return jsonify(gunler=rm.erteleme_gunleri(db(), rid, g.kullanici, yil, ay))


# ---------------------------------------------------------------- uzman paneli (salt okunur)
@bp.get("/expert/appointments")
@rol_gerekli(ayarlar.ROL_UZMAN)
def uzman_takvim():
    """FR-16: uzman YALNIZCA kendisine atanmış seansları ve o danışanların notlarını (salt okunur) görür."""
    u = db().execute("SELECT uzman_id FROM uzmanlar WHERE kullanici_id = ?", (g.kullanici["kullanici_id"],)).fetchone()
    if not u:
        raise Bulunamadi("Uzman profiliniz bulunamadı.")
    bas = request.args.get("from") or zaman.bugun().isoformat()
    bit = request.args.get("to") or (zaman.bugun() + timedelta(days=14)).isoformat()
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
