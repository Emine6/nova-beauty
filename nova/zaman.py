"""Zaman yardımcıları. Tüm tarihler Türkiye saatiyle, saat dilimsiz (naive) tutulur."""
from datetime import datetime, date

from . import ayarlar


def simdi():
    return datetime.now(ayarlar.TZ).replace(tzinfo=None, microsecond=0)


def bugun():
    return simdi().date()


def iso(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def ayristir_iso(metin):
    """'2026-12-03 14:05:00' -> datetime"""
    return datetime.strptime(str(metin)[:19], "%Y-%m-%d %H:%M:%S")


def ayristir_tarih(metin):
    return datetime.strptime(metin, "%Y-%m-%d").date()


def ayristir_zaman(tarih, saat):
    """'2026-12-03', '11:00' -> datetime"""
    return datetime.strptime(f"{tarih} {saat}", "%Y-%m-%d %H:%M")


def tarih_tr(tarih):
    d = tarih if isinstance(tarih, date) else ayristir_tarih(tarih)
    return d.strftime("%d.%m.%Y")


def dk(saat):
    """'09:30' -> 570"""
    s, d = saat.split(":")
    return int(s) * 60 + int(d)


def saat_str(dakika):
    """570 -> '09:30'"""
    return f"{dakika // 60:02d}:{dakika % 60:02d}"
