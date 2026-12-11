"""Parola özetleme, doğrulama, oturum ve rol kontrolü, hız sınırı."""
import re
import time
from collections import defaultdict, deque
from functools import wraps
from threading import Lock

from flask import g, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from . import ayarlar
from .db import db

# ---------------------------------------------------------------- parola
# NFR-02: Argon2id veya bcrypt (cost >= 12). Hangisi kuruluysa o kullanılır.
# İkisi de yoksa (örn. paket kurulamayan ortam) scrypt'e düşer: scrypt de
# bellek-yoğun, güvenli bir algoritmadır ama raporda adı geçmez. Canlıya almadan
# önce `pip install bcrypt` yap; sonraki her yeni parola otomatik bcrypt olur.


def parola_hashle(parola):
    try:
        import bcrypt
        return bcrypt.hashpw(parola.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode()
    except ImportError:
        pass
    try:
        from argon2 import PasswordHasher
        return PasswordHasher().hash(parola)
    except ImportError:
        pass
    return generate_password_hash(parola, method="scrypt")


def parola_dogrula(parola, hash_):
    try:
        if hash_.startswith("$2"):
            import bcrypt
            return bcrypt.checkpw(parola.encode("utf-8"), hash_.encode())
        if hash_.startswith("$argon2"):
            from argon2 import PasswordHasher
            return PasswordHasher().verify(hash_, parola)
        return check_password_hash(hash_, parola)
    except Exception:
        return False


def hash_algoritmasi():
    h = parola_hashle("x")
    return "bcrypt" if h.startswith("$2") else "argon2id" if h.startswith("$argon2") else "scrypt"


_SAHTE_HASH = generate_password_hash("sahte-parola", method="scrypt")

# ---------------------------------------------------------------- doğrulayıcılar
_EPOSTA = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")


def eposta_gecerli(e):
    return bool(e) and len(e) <= 120 and bool(_EPOSTA.match(e))


def telefon_normalle(t):
    """'0532 410 22 11', '+90 532 410 22 11', '5324102211' -> '05324102211'. Geçersizse None."""
    if not t:
        return None
    rakam = re.sub(r"\D", "", str(t))
    if rakam.startswith("90") and len(rakam) == 12:
        rakam = "0" + rakam[2:]
    elif len(rakam) == 10 and rakam.startswith("5"):
        rakam = "0" + rakam
    return rakam if re.fullmatch(r"05\d{9}", rakam) else None


# ---------------------------------------------------------------- hız sınırı (R-07)
_istekler = defaultdict(deque)
_kilit = Lock()


def hiz_siniri(anahtar, limit, pencere_sn=60):
    """Aynı anahtar (IP + uç nokta) pencere içinde limiti aşarsa True döner."""
    if not ayarlar.HIZ_SINIRI_ACIK:
        return False
    simdi = time.time()
    with _kilit:
        kuyruk = _istekler[anahtar]
        while kuyruk and simdi - kuyruk[0] > pencere_sn:
            kuyruk.popleft()
        if len(kuyruk) >= limit:
            return True
        kuyruk.append(simdi)
        return False


def sinirli(limit, pencere_sn=60):
    def dekor(f):
        @wraps(f)
        def sarmal(*a, **k):
            if hiz_siniri(f"{request.remote_addr}:{request.endpoint}", limit, pencere_sn):
                return jsonify(hata="Çok fazla deneme yaptınız. Lütfen biraz sonra tekrar deneyin."), 429
            return f(*a, **k)
        return sarmal
    return dekor


# ---------------------------------------------------------------- oturum ve rol
def oturum_ac(kullanici_id):
    session.clear()
    session["kid"] = kullanici_id
    session["son"] = time.time()


def mevcut_kullanici(guncelle=True):
    """Oturumdaki kullanıcıyı döner; yoksa / süresi dolduysa None (NFR-02: 30 dk)."""
    kid = session.get("kid")
    if not kid:
        return None
    if time.time() - session.get("son", 0) > ayarlar.OTURUM_SURESI_DK * 60:
        session.clear()
        return None
    satir = db().execute(
        """SELECT k.kullanici_id, k.ad_soyad, k.eposta, k.telefon, k.aktif_mi, r.rol_adi AS rol
           FROM kullanicilar k JOIN roller r ON r.rol_id = k.rol_id WHERE k.kullanici_id = ?""",
        (kid,)).fetchone()
    if not satir or not satir["aktif_mi"]:
        session.clear()
        return None
    if guncelle:
        session["son"] = time.time()
    return dict(satir)


def giris_gerekli(f):
    @wraps(f)
    def sarmal(*a, **k):
        kul = mevcut_kullanici()
        if not kul:
            return jsonify(hata="Bu işlem için oturum açmalısınız.", oturum_gerekli=True), 401
        g.kullanici = kul
        return f(*a, **k)
    return sarmal


def rol_gerekli(*roller):
    """Yetkisiz rol -> 403, oturumsuz -> 401 (NFR-02 doğrulama yöntemi)."""
    def dekor(f):
        @wraps(f)
        @giris_gerekli
        def sarmal(*a, **k):
            if g.kullanici["rol"] not in roller:
                return jsonify(hata="Bu işlem için yetkiniz yok."), 403
            return f(*a, **k)
        return sarmal
    return dekor
