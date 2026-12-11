"""Veritabanı bağlantısı ve işlem (transaction) yardımcısı.

İki veritabanı desteklenir ve kodun geri kalanı farkı görmez:
  * PostgreSQL (DB_CONNECTION=pgsql)  -> grubun seçimi (ADR-002), canlı ortam için
  * SQLite     (varsayılan)           -> kurulum gerektirmeyen tek dosyalık yedek mod

Uygulama kodu her iki modda da aynı yöntemleri kullanır: con.execute(sql, params) -> .fetchone/.fetchall/.lastrowid
Sorgular '?' yer tutucusuyla yazılır; PostgreSQL için aşağıdaki _cevir() bunları çevirir.
"""
import os
import re
import sqlite3
from contextlib import contextmanager

from flask import g

from . import ayarlar

PG_MODU = ayarlar.DB_TUR == "pgsql"

if PG_MODU:
    import psycopg2
    import psycopg2.extensions as _ext
    import psycopg2.extras as _extras
    IntegrityError = (sqlite3.IntegrityError, psycopg2.IntegrityError)
else:
    IntegrityError = (sqlite3.IntegrityError,)


# ======================================================================= PostgreSQL uyarlayıcısı
if PG_MODU:
    # Okunan değerleri SQLite'taki biçime getir (kodun geri kalanı metin olarak tarih/saat bekler).
    _ext.register_type(_ext.new_type(_ext.DECIMAL.values, "NUM2FLOAT", lambda v, c: None if v is None else float(v)))
    _ext.register_type(_ext.new_type((1082,), "DATE2STR", lambda v, c: v))
    _ext.register_type(_ext.new_type((1083,), "TIME2STR", lambda v, c: None if v is None else v[:5]))        # time -> 'HH:MM'
    _ext.register_type(_ext.new_type((1114,), "TS2STR", lambda v, c: None if v is None else v[:19]))         # timestamp -> 'YYYY-MM-DD HH:MM:SS'

    _PK = {"kullanicilar": "kullanici_id", "uzmanlar": "uzman_id", "kategoriler": "kategori_id", "hizmetler": "hizmet_id",
           "hizmet_sss": "sss_id", "uzman_vardiyalari": "vardiya_id", "uzman_molalari": "mola_id",
           "uzman_izinleri": "izin_id", "kampanyalar": "kampanya_id", "randevular": "randevu_id",
           "galeri_gorselleri": "gorsel_id", "bildirim_kuyrugu": "bildirim_id", "oturumlar": "oturum_id",
           "denetim_kayitlari": "denetim_id", "iletisim_mesajlari": "mesaj_id"}
    _BAYRAK = re.compile(r"\b((?:\w+\.)?(?:aktif_mi|one_cikan_mi|musteri_yayin_onayi))\s*=\s*([01])\b")
    _INSERT = re.compile(r"^\s*INSERT\s+INTO\s+(\w+)", re.I)
    _KILIT_ANAHTARI = 727001      # randevu yazma işlemlerini sıraya sokan advisory kilit numarası

    def _cevir(sql, parametreli):
        """SQLite biçimli sorguyu PostgreSQL'e çevirir."""
        if parametreli:
            sql = sql.replace("%", "%%").replace("?", "%s")
        sql = re.sub(r"GROUP_CONCAT\(", "STRING_AGG(", sql, flags=re.I)
        sql = _BAYRAK.sub(lambda m: f"{m.group(1)} = {'TRUE' if m.group(2) == '1' else 'FALSE'}", sql)
        pk = None
        m = _INSERT.match(sql)
        if m and "RETURNING" not in sql.upper() and m.group(1).lower() in _PK:
            pk = _PK[m.group(1).lower()]
            sql = sql.rstrip().rstrip(";") + f" RETURNING {pk}"
        return sql, pk

    class _Imlec:
        """sqlite3 imlecinin kullandığımız bölümünü taklit eder."""

        def __init__(self, imlec, pk):
            self._c, self.lastrowid = imlec, None
            if pk:
                satir = imlec.fetchone()
                self.lastrowid = satir[0] if satir else None

        rowcount = property(lambda self: self._c.rowcount)

        def fetchone(self):
            return self._c.fetchone() if self._c.description else None

        def fetchall(self):
            return self._c.fetchall() if self._c.description else []

        def __iter__(self):
            return iter(self.fetchall())

    # PostgreSQL varsayılan olarak en çok 100 bağlantı kabul eder; aynı anda çok fazla istek gelirse
    # fazlası hata almak yerine sırada bekler (bağlantı havuzu mantığı).
    _HAVUZ = __import__("threading").BoundedSemaphore(int(os.environ.get("NOVA_PG_MAX_BAGLANTI", "40")))

    class PgBaglanti:
        def __init__(self, con):
            self._con = con
            self._acik = True
            con.autocommit = True        # BEGIN/COMMIT'i islem() elle yönetir (SQLite isolation_level=None gibi)

        def execute(self, sql, params=None):
            sql, pk = _cevir(sql, bool(params))
            c = self._con.cursor(cursor_factory=_extras.DictCursor)
            c.execute(sql, tuple(params) if params else None)
            return _Imlec(c, pk)

        def executescript(self, metin):
            c = self._con.cursor()
            c.execute(metin)

        def close(self):
            if self._acik:
                self._acik = False
                self._con.close()
                _HAVUZ.release()


def baglan(yol=None):
    """Yeni bir bağlantı açar."""
    if PG_MODU:
        if not _HAVUZ.acquire(timeout=30):
            raise RuntimeError("Veritabanı bağlantı havuzu dolu.")
        try:
            con = psycopg2.connect(connect_timeout=10, **ayarlar.PG)
            con.set_client_encoding("UTF8")
        except BaseException:
            _HAVUZ.release()
            raise
        return PgBaglanti(con)
    yol = yol or ayarlar.DB_YOLU
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    con = sqlite3.connect(yol, timeout=30, isolation_level=None, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA busy_timeout=30000")
    con.execute("PRAGMA journal_mode=WAL")
    return con


def sema_kur(con):
    from .sema import ddl
    con.executescript(ddl("pgsql" if PG_MODU else "sqlite"))


def db():
    """Her HTTP isteği için tek bağlantı (istek bitince kapanır)."""
    if "db" not in g:
        g.db = baglan()
    return g.db


def kapat(_hata=None):
    con = g.pop("db", None)
    if con is not None:
        con.close()


@contextmanager
def islem(con):
    """Atomik işlem kilidi (NFR-03, R-01 çifte rezervasyon engeli).

    SQLite : BEGIN IMMEDIATE -> işlem başlar başlamaz YAZMA KİLİDİ alınır.
    PostgreSQL: BEGIN + pg_advisory_xact_lock -> aynı anda gelen ikinci istek birincisi bitene kadar bekler;
                sırası gelince birincinin kaydını görür ve çakışmayı fark eder.
    Her iki modda son güvenlik ağı: randevular tablosundaki kısmi UNIQUE indeks (ux_randevu_slot).
    """
    if PG_MODU:
        con.execute("BEGIN")
        con.execute("SELECT pg_advisory_xact_lock(%d)" % _KILIT_ANAHTARI)
    else:
        con.execute("BEGIN IMMEDIATE")
    try:
        yield con
    except BaseException:
        con.execute("ROLLBACK")
        raise
    else:
        con.execute("COMMIT")
