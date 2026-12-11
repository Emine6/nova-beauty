"""Kimlik doğrulama ve profil uçları (Ödev 3 Bölüm 3.1, ADR-003).

POST /api/auth/register         201; 400/409/422
POST /api/auth/login            200; 401/429   (JWT access token + HttpOnly refresh çerezi)
POST /api/auth/refresh          200; 401
POST /api/auth/logout           204; 401
POST /api/auth/password-reset   202; 400
POST /api/auth/password-reset/confirm
GET/PATCH /api/users/me
"""
import os

from flask import Blueprint, g, jsonify, make_response, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from . import ayarlar, guvenlik, zaman
from .api_ortak import govde
from .db import IntegrityError, db
from .guvenlik import (eposta_gecerli, giris_gerekli, jwt_uret, mevcut_kullanici, oturum_gecerli_mi, oturum_olustur,
                       parola_dogrula, parola_hashle, sinirli, telefon_normalle, token_ozeti, denetim)
from .hatalar import IsKurali, hata_json

bp = Blueprint("auth", __name__, url_prefix="/api")
CEREZ = "nb_refresh"


def kullanici_json(k):
    return {"kullanici_id": k["kullanici_id"], "ad_soyad": k["ad_soyad"], "eposta": k["eposta"],
            "telefon": k["telefon"], "rol": k["rol"]}


def _cerez_koy(yanit, refresh):
    yanit.set_cookie(CEREZ, refresh, max_age=ayarlar.YENILEME_OMRU_GUN * 86400, httponly=True, samesite="Strict",
                     secure=not ayarlar.GELISTIRME, path="/api/auth")      # refresh token JavaScript'ten okunamaz
    return yanit


def _oturum_cevabi(kul, oturum_id, refresh, durum=200):
    yanit = make_response(jsonify(accessToken=jwt_uret(kul["kullanici_id"], kul["rol"], oturum_id),
                                  expiresIn=ayarlar.ERISIM_OMRU_DK * 60, kullanici=kullanici_json(kul)), durum)
    return _cerez_koy(yanit, refresh)


@bp.post("/auth/register")
@sinirli(10)
def register():
    v = govde()
    ad = (v.get("ad_soyad") or "").strip()
    eposta = (v.get("eposta") or "").strip().lower()
    tel = telefon_normalle(v.get("telefon"))
    parola = v.get("parola") or ""
    # NFR-09 / TC-08: KVKK onayı yoksa hesap HİÇ oluşturulmaz (istemci kutuyu atlasa bile burada durur)
    if v.get("kvkk_onay") is not True:
        raise IsKurali("Devam etmek için KVKK Aydınlatma Metnini onaylamalısınız.", ayrinti=[{"field": "kvkk_onay"}])
    if len(ad) < 2 or len(ad) > 80:
        raise IsKurali("Lütfen ad ve soyadınızı girin.", ayrinti=[{"field": "ad_soyad"}])
    if not eposta_gecerli(eposta):
        raise IsKurali("Geçerli bir e-posta adresi girin.", ayrinti=[{"field": "eposta"}])
    if not tel:
        raise IsKurali("Geçerli bir cep telefonu numarası girin (örn. 05XX XXX XX XX).", ayrinti=[{"field": "telefon"}])
    if len(parola) < 8 or len(parola) > 128:
        raise IsKurali("Parola en az 8 karakter olmalıdır.", ayrinti=[{"field": "parola"}])
    try:
        kid = db().execute(
            "INSERT INTO kullanicilar (rol_id, ad_soyad, eposta, telefon, parola_hash, kvkk_onay_tarihi, olusturma_tarihi) "
            "VALUES (1,?,?,?,?,?,?)",
            (ad, eposta, tel, parola_hashle(parola), zaman.iso(zaman.simdi()), zaman.iso(zaman.simdi()))).lastrowid
    except IntegrityError:
        raise IsKurali("Bu telefon numarası veya e-posta zaten kullanımda.", 409)
    denetim("kullanici.kayit", "kullanici", kid, kullanici_id=kid)
    return jsonify(mesaj="Kaydınız başarıyla oluşturuldu. Şimdi giriş yapabilirsiniz."), 201


@bp.post("/auth/login")
@sinirli(10)
def login():
    v = govde()
    kimlik = (v.get("kimlik") or "").strip()
    parola = v.get("parola") or ""
    anahtar = kimlik.lower()
    if guvenlik.giris_kilitli_mi(anahtar):          # Bölüm 7.1: geçici kilitleme
        return jsonify(hata_json(429, f"Çok fazla hatalı deneme. {ayarlar.GIRIS_KILIT_DK} dakika sonra tekrar deneyin.")), 429
    tel = telefon_normalle(kimlik)
    k = db().execute("SELECT * FROM kullanicilar WHERE eposta = ? OR (? IS NOT NULL AND telefon = ?)",
                     (anahtar, tel, tel)).fetchone()
    # Kullanıcı yoksa da sahte bir doğrulama yaparız: yanıt süresinden "bu e-posta kayıtlı mı" anlaşılmasın.
    dogru = parola_dogrula(parola, k["parola_hash"] if k else guvenlik._SAHTE_HASH)
    if not k or not dogru or not k["aktif_mi"]:
        guvenlik.giris_hatasi_kaydet(anahtar)
        raise IsKurali("E-posta/telefon numarası veya parola hatalı.", 401)
    guvenlik.giris_hatalarini_sil(anahtar)
    oid, refresh = oturum_olustur(db(), k["kullanici_id"])
    kul = guvenlik._kullanici_satiri(db(), k["kullanici_id"])
    denetim("kullanici.giris", "oturum", oid, kullanici_id=k["kullanici_id"])
    return _oturum_cevabi(kul, oid, refresh)


@bp.post("/auth/refresh")
def refresh():
    """Access token'ı yeniler; refresh token döndürülür (rotasyon). 30 dk hareketsiz kalan oturum yenilenemez."""
    token = request.cookies.get(CEREZ)
    if not token:
        raise IsKurali("Oturum bulunamadı.", 401)
    con, simdi = db(), zaman.simdi()
    o = con.execute("SELECT * FROM oturumlar WHERE refresh_token_hash = ?", (token_ozeti(token),)).fetchone()
    if not oturum_gecerli_mi(o, simdi):
        raise IsKurali("Oturumunuzun süresi doldu. Lütfen tekrar giriş yapın.", 401)
    kul = guvenlik._kullanici_satiri(con, o["kullanici_id"])
    if not kul or not kul["aktif_mi"]:
        raise IsKurali("Oturum geçersiz.", 401)
    yeni = __import__("secrets").token_urlsafe(48)
    con.execute("UPDATE oturumlar SET refresh_token_hash=?, son_etkinlik_zamani=? WHERE oturum_id=?",
                (token_ozeti(yeni), zaman.iso(simdi), o["oturum_id"]))
    return _oturum_cevabi(kul, o["oturum_id"], yeni)


@bp.post("/auth/logout")
@giris_gerekli
def logout():
    db().execute("UPDATE oturumlar SET iptal_tarihi=? WHERE oturum_id=?", (zaman.iso(zaman.simdi()), g.kullanici["oturum_id"]))
    denetim("kullanici.cikis", "oturum", g.kullanici["oturum_id"])
    yanit = make_response("", 204)
    yanit.delete_cookie(CEREZ, path="/api/auth")
    return yanit


# ---------------------------------------------------------------- profil (M2)
@bp.get("/users/me")
@giris_gerekli
def profil_getir():
    return jsonify(kullanici=kullanici_json(mevcut_kullanici()))


@bp.patch("/users/me")
@giris_gerekli
@sinirli(20)
def profil_guncelle():
    """Ad, e-posta, telefon ve (isteğe bağlı) parola günceller. Rol ASLA buradan değişmez."""
    k = mevcut_kullanici()
    v = govde()
    ad = (v.get("ad_soyad", k["ad_soyad"]) or "").strip()
    eposta = (v.get("eposta", k["eposta"]) or "").strip().lower()
    tel = telefon_normalle(v.get("telefon", k["telefon"]))
    if len(ad) < 2 or len(ad) > 80:
        raise IsKurali("Lütfen ad ve soyadınızı girin.")
    if not eposta_gecerli(eposta):
        raise IsKurali("Geçerli bir e-posta adresi girin.")
    if not tel:
        raise IsKurali("Geçerli bir cep telefonu numarası girin (örn. 05XX XXX XX XX).")
    yeni_hash = None
    if v.get("yeni_parola"):
        yeni = v["yeni_parola"]
        if len(yeni) < 8 or len(yeni) > 128:
            raise IsKurali("Yeni parola en az 8 karakter olmalıdır.")
        mevcut = db().execute("SELECT parola_hash FROM kullanicilar WHERE kullanici_id = ?", (k["kullanici_id"],)).fetchone()
        if not parola_dogrula(v.get("mevcut_parola") or "", mevcut["parola_hash"]):
            raise IsKurali("Mevcut parolanız hatalı.", 403)
        yeni_hash = parola_hashle(yeni)
    try:
        db().execute("UPDATE kullanicilar SET ad_soyad = ?, eposta = ?, telefon = ? WHERE kullanici_id = ?",
                     (ad, eposta, tel, k["kullanici_id"]))
        if yeni_hash:
            db().execute("UPDATE kullanicilar SET parola_hash = ? WHERE kullanici_id = ?", (yeni_hash, k["kullanici_id"]))
            # parola değişince bu oturum dışındaki tüm oturumlar kapatılır
            db().execute("UPDATE oturumlar SET iptal_tarihi=? WHERE kullanici_id=? AND oturum_id != ? AND iptal_tarihi IS NULL",
                         (zaman.iso(zaman.simdi()), k["kullanici_id"], k["oturum_id"]))
    except IntegrityError:
        raise IsKurali("Bu telefon numarası veya e-posta başka bir hesapta kullanımda.", 409)
    denetim("kullanici.profil_guncelle", "kullanici", k["kullanici_id"], "parola değişti" if yeni_hash else None)
    g.pop("kullanici", None)
    return jsonify(mesaj="Profiliniz güncellendi.", kullanici=kullanici_json(mevcut_kullanici()))


# ---------------------------------------------------------------- şifre sıfırlama (FR-13)
def _serializer():
    return URLSafeTimedSerializer(ayarlar.gizli_anahtar(), salt="parola-sifirla")


def _eposta_yaz(alici, konu, metin):
    """ŞİMDİLİK SAHTE: e-postayı veri/giden_postalar.log dosyasına yazar. Gerçek SMTP/servis buraya bağlanır."""
    os.makedirs(ayarlar.VERI_DIZINI, exist_ok=True)
    with open(os.path.join(ayarlar.VERI_DIZINI, "giden_postalar.log"), "a", encoding="utf-8") as f:
        f.write(f"[{zaman.iso(zaman.simdi())}] Kime: {alici} | Konu: {konu}\n{metin}\n---\n")


@bp.post("/auth/password-reset")
@sinirli(5)
def sifre_sifirla_iste():
    eposta = (govde().get("eposta") or "").strip().lower()
    if not eposta_gecerli(eposta):
        raise IsKurali("Geçerli bir e-posta adresi girin.", 400)
    k = db().execute("SELECT kullanici_id, parola_hash FROM kullanicilar WHERE eposta = ? AND aktif_mi = TRUE",
                     (eposta,)).fetchone()
    if k:
        # Belirteç parolanın özetinin bir parçasını içerir: parola değişince eski bağlantı OTOMATİK geçersiz olur (tek kullanımlık).
        token = _serializer().dumps({"k": k["kullanici_id"], "h": k["parola_hash"][-12:]})
        _eposta_yaz(eposta, "Nova Beauty parola sıfırlama",
                    f"Parolanızı sıfırlamak için bağlantı (1 saat geçerli): {request.host_url}sifre-sifirla?token={token}")
    # Hesap var mı yok mu belli etmeyen aynı yanıt (hesap sızdırmayı önler)
    return jsonify(mesaj="Bu e-posta adresiyle kayıtlı bir hesap varsa sıfırlama bağlantısı gönderildi."), 202


@bp.post("/auth/password-reset/confirm")
@sinirli(10)
def sifre_sifirla():
    v = govde()
    yeni = v.get("yeni_parola") or ""
    if len(yeni) < 8 or len(yeni) > 128:
        raise IsKurali("Parola en az 8 karakter olmalıdır.")
    try:
        veri = _serializer().loads(v.get("token") or "", max_age=3600)
    except (BadSignature, SignatureExpired):
        raise IsKurali("Sıfırlama bağlantısı geçersiz veya süresi dolmuş.", 400)
    k = db().execute("SELECT parola_hash FROM kullanicilar WHERE kullanici_id = ? AND aktif_mi = TRUE", (veri["k"],)).fetchone()
    if not k or k["parola_hash"][-12:] != veri["h"]:
        raise IsKurali("Sıfırlama bağlantısı geçersiz veya daha önce kullanılmış.", 400)
    db().execute("UPDATE kullanicilar SET parola_hash = ? WHERE kullanici_id = ?", (parola_hashle(yeni), veri["k"]))
    db().execute("UPDATE oturumlar SET iptal_tarihi=? WHERE kullanici_id=? AND iptal_tarihi IS NULL",
                 (zaman.iso(zaman.simdi()), veri["k"]))
    denetim("kullanici.parola_sifirla", "kullanici", veri["k"], kullanici_id=veri["k"])
    return jsonify(mesaj="Parolanız güncellendi. Şimdi giriş yapabilirsiniz.")
