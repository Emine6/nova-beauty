"""Üyelik ve oturum uçları (FR-13, FR-15, NFR-02, NFR-09)."""
import os
import sqlite3

from flask import Blueprint, jsonify, request, session
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from . import ayarlar, guvenlik, zaman
from .db import db
from .guvenlik import (eposta_gecerli, giris_gerekli, hash_algoritmasi, mevcut_kullanici, oturum_ac,
                       parola_dogrula, parola_hashle, sinirli, telefon_normalle)
from .hatalar import IsKurali

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def kullanici_json(k):
    return {"kullanici_id": k["kullanici_id"], "ad_soyad": k["ad_soyad"], "eposta": k["eposta"],
            "telefon": k["telefon"], "rol": k["rol"]}


@bp.post("/kayit")
@sinirli(10)
def kayit():
    v = request.get_json(silent=True) or {}
    # 1) KVKK: onay yoksa hesap HİÇ oluşturulmaz (NFR-09: HTTP 422). İstemci kutuyu atlasa bile burada durur.
    if v.get("kvkk_onay") is not True:
        raise IsKurali("Devam etmek için KVKK Aydınlatma Metnini onaylamalısınız.")
    ad = (v.get("ad_soyad") or "").strip()
    eposta = (v.get("eposta") or "").strip().lower()
    tel = telefon_normalle(v.get("telefon"))
    parola = v.get("parola") or ""
    if len(ad) < 2 or len(ad) > 80:
        raise IsKurali("Lütfen ad ve soyadınızı girin.")
    if not eposta_gecerli(eposta):
        raise IsKurali("Geçerli bir e-posta adresi girin.")
    if not tel:
        raise IsKurali("Geçerli bir cep telefonu numarası girin (örn. 05XX XXX XX XX).")
    if len(parola) < 8 or len(parola) > 128:
        raise IsKurali("Parola en az 8 karakter olmalıdır.")
    try:
        db().execute(
            "INSERT INTO kullanicilar (rol_id, ad_soyad, eposta, telefon, parola_hash, kvkk_onay_tarihi, olusturma_tarihi) "
            "VALUES (1,?,?,?,?,?,?)",
            (ad, eposta, tel, parola_hashle(parola), zaman.iso(zaman.simdi()), zaman.iso(zaman.simdi())))
    except sqlite3.IntegrityError:
        raise IsKurali("Bu telefon numarası veya e-posta zaten kullanımda.", 409)
    return jsonify(mesaj="Kaydınız başarıyla oluşturuldu. Şimdi giriş yapabilirsiniz."), 201


@bp.post("/giris")
@sinirli(10)
def giris():
    v = request.get_json(silent=True) or {}
    kimlik = (v.get("kimlik") or "").strip()
    parola = v.get("parola") or ""
    tel = telefon_normalle(kimlik)
    k = db().execute("SELECT * FROM kullanicilar WHERE eposta = ? OR (? IS NOT NULL AND telefon = ?)",
                     (kimlik.lower(), tel, tel)).fetchone()
    # Kullanıcı yoksa da sahte bir doğrulama yaparız: yanıt süresinden "bu e-posta kayıtlı mı" anlaşılmasın.
    dogru = parola_dogrula(parola, k["parola_hash"] if k else guvenlik._SAHTE_HASH)
    if not k or not dogru or not k["aktif_mi"]:
        raise IsKurali("E-posta/telefon numarası veya parola hatalı.", 401)
    oturum_ac(k["kullanici_id"])
    return jsonify(kullanici=kullanici_json(mevcut_kullanici()))


@bp.post("/cikis")
def cikis():
    session.clear()
    return jsonify(mesaj="Çıkış yapıldı.")


@bp.get("/ben")
def ben():
    k = mevcut_kullanici()
    return jsonify(kullanici=kullanici_json(k) if k else None)


# ---------------------------------------------------------------- şifre sıfırlama (FR-13)
def _serializer():
    return URLSafeTimedSerializer(ayarlar.gizli_anahtar(), salt="parola-sifirla")


def _eposta_yaz(alici, konu, metin):
    """ŞİMDİLİK SAHTE: e-postayı veri/giden_postalar.log dosyasına yazar. Gerçek SMTP/servis buraya bağlanır."""
    os.makedirs(ayarlar.VERI_DIZINI, exist_ok=True)
    with open(os.path.join(ayarlar.VERI_DIZINI, "giden_postalar.log"), "a", encoding="utf-8") as f:
        f.write(f"[{zaman.iso(zaman.simdi())}] Kime: {alici} | Konu: {konu}\n{metin}\n---\n")


@bp.post("/sifre-sifirla-iste")
@sinirli(5)
def sifre_sifirla_iste():
    eposta = ((request.get_json(silent=True) or {}).get("eposta") or "").strip().lower()
    k = db().execute("SELECT kullanici_id, parola_hash FROM kullanicilar WHERE eposta = ? AND aktif_mi = 1",
                     (eposta,)).fetchone()
    if k:
        # Belirteç parolanın özetinin bir parçasını içerir: parola değişince eski bağlantı OTOMATİK geçersiz olur.
        token = _serializer().dumps({"k": k["kullanici_id"], "h": k["parola_hash"][-12:]})
        _eposta_yaz(eposta, "Nova Beauty parola sıfırlama",
                    f"Parolanızı sıfırlamak için bağlantı (1 saat geçerli): {request.host_url}sifre-sifirla?token={token}")
    # Hesap var mı yok mu belli etmeyen aynı yanıt (hesap sızdırmayı önler)
    return jsonify(mesaj="Bu e-posta adresiyle kayıtlı bir hesap varsa sıfırlama bağlantısı gönderildi.")


@bp.post("/sifre-sifirla")
@sinirli(10)
def sifre_sifirla():
    v = request.get_json(silent=True) or {}
    yeni = v.get("yeni_parola") or ""
    if len(yeni) < 8 or len(yeni) > 128:
        raise IsKurali("Parola en az 8 karakter olmalıdır.")
    try:
        veri = _serializer().loads(v.get("token") or "", max_age=3600)
    except (BadSignature, SignatureExpired):
        raise IsKurali("Sıfırlama bağlantısı geçersiz veya süresi dolmuş.", 400)
    k = db().execute("SELECT parola_hash FROM kullanicilar WHERE kullanici_id = ? AND aktif_mi = 1", (veri["k"],)).fetchone()
    if not k or k["parola_hash"][-12:] != veri["h"]:
        raise IsKurali("Sıfırlama bağlantısı geçersiz veya daha önce kullanılmış.", 400)
    db().execute("UPDATE kullanicilar SET parola_hash = ? WHERE kullanici_id = ?", (parola_hashle(yeni), veri["k"]))
    return jsonify(mesaj="Parolanız güncellendi. Şimdi giriş yapabilirsiniz.")
