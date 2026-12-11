"""API için ortak yardımcılar: gövde okuma, sayfalama, bayrak/sayı doğrulama."""
from flask import request

from .hatalar import IsKurali


def govde():
    return request.get_json(silent=True) or {}


def sayfalama(varsayilan=50, azami=200):
    """?page=1&pageSize=50 -> (sayfa, sayfa_boyutu, offset). Geçersiz değer 422."""
    try:
        sayfa = int(request.args.get("page") or 1)
        boyut = int(request.args.get("pageSize") or varsayilan)
    except ValueError:
        raise IsKurali("page ve pageSize sayı olmalıdır.")
    if sayfa < 1 or boyut < 1:
        raise IsKurali("page ve pageSize en az 1 olmalıdır.")
    boyut = min(boyut, azami)
    return sayfa, boyut, (sayfa - 1) * boyut


def sayfa_cevabi(items, sayfa, boyut, toplam):
    return {"items": items, "page": sayfa, "pageSize": boyut, "total": toplam}


def bayrak(v):
    return v in (True, 1, "1", "true")          # bool: SQLite'ta 1/0, PostgreSQL'de true/false olarak saklanır


def para(v, alan="Fiyat"):
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise IsKurali(f"{alan} sayısal olmalıdır.")
    if x < 0:                                   # US-12: negatif fiyat reddedilir
        raise IsKurali(f"{alan} negatif olamaz.")
    return round(x, 2)


def tam(v, alan, min_=1):
    try:
        x = int(v)
    except (TypeError, ValueError):
        raise IsKurali(f"{alan} tam sayı olmalıdır.")
    if x < min_:
        raise IsKurali(f"{alan} en az {min_} olmalıdır.")
    return x


def idler(metin):
    try:
        return [int(x) for x in (metin or "").split(",") if x]
    except ValueError:
        raise IsKurali("Geçersiz hizmet listesi (serviceIds).")
