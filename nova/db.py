"""Veritabanı bağlantısı ve işlem (transaction) yardımcısı."""
import os
import sqlite3
from contextlib import contextmanager

from flask import g

from . import ayarlar

SEMA_YOLU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")


def baglan(yol=None):
    """Yeni bir bağlantı açar.

    isolation_level=None -> işlemleri (BEGIN/COMMIT) biz elle yönetiriz.
    busy_timeout -> aynı anda gelen yazma istekleri sırada bekler (çifte rezervasyon koruması).
    """
    yol = yol or ayarlar.DB_YOLU
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    con = sqlite3.connect(yol, timeout=30, isolation_level=None, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA busy_timeout=30000")
    con.execute("PRAGMA journal_mode=WAL")
    return con


def sema_kur(con):
    with open(SEMA_YOLU, encoding="utf-8") as f:
        con.executescript(f.read())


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
    """Atomik işlem kilidi (NFR-03).

    BEGIN IMMEDIATE: işlem başlar başlamaz veritabanına YAZMA KİLİDİ alınır.
    Aynı anda gelen ikinci istek, birincisi bitene kadar burada bekler; sıra ona
    geldiğinde birincinin kaydını görür ve çakışmayı fark eder.
    """
    con.execute("BEGIN IMMEDIATE")
    try:
        yield con
    except BaseException:
        con.execute("ROLLBACK")
        raise
    else:
        con.execute("COMMIT")
