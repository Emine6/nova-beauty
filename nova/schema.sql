-- Nova Beauty veritabanı şeması
-- Rapor Şekil 4'teki ER diyagramındaki 11 tablo ve alan adları AYNEN korunmuştur.
-- Raporun fonksiyonel gereksinimlerinin istediği ama ER'de karşılığı olmayan küçük
-- eklemeler "EK:" etiketiyle işaretlidir (README'de açıklanıyor).

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS roller (
    rol_id    INTEGER PRIMARY KEY,
    rol_adi   TEXT NOT NULL UNIQUE,          -- musteri | uzman | admin
    aciklama  TEXT
);
INSERT OR IGNORE INTO roller (rol_id, rol_adi, aciklama) VALUES
    (1, 'musteri', 'Kayıtlı müşteri (üye)'),
    (2, 'uzman',   'Uzman estetisyen: yalnızca kendi takvimini salt okunur görür'),
    (3, 'admin',   'Salon yöneticisi / ön büro: tam yetki');

CREATE TABLE IF NOT EXISTS kullanicilar (
    kullanici_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    rol_id            INTEGER NOT NULL REFERENCES roller(rol_id),
    ad_soyad          TEXT NOT NULL,
    eposta            TEXT NOT NULL UNIQUE,
    telefon           TEXT NOT NULL UNIQUE,
    parola_hash       TEXT NOT NULL,         -- asla açık metin değil (NFR-02)
    kvkk_onay_tarihi  TEXT,                  -- FR-15: açık rıza zaman damgası
    aktif_mi          INTEGER NOT NULL DEFAULT 1,
    olusturma_tarihi  TEXT NOT NULL DEFAULT (datetime('now', '+3 hours'))
);

CREATE TABLE IF NOT EXISTS uzmanlar (
    uzman_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id   INTEGER NOT NULL UNIQUE REFERENCES kullanicilar(kullanici_id),  -- 1:1 uzman profili
    unvan          TEXT NOT NULL,
    deneyim_yili   INTEGER NOT NULL DEFAULT 0,
    biyografi      TEXT,
    fotograf_url   TEXT,
    sertifikalar   TEXT,                     -- EK: FR-06 "mesleki sertifikalar"
    aktif_mi       INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS hizmetler (
    hizmet_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    kategori_adi     TEXT NOT NULL,
    hizmet_adi       TEXT NOT NULL,
    aciklama         TEXT,
    cihaz_bilgisi    TEXT,
    onerilen_seans   INTEGER NOT NULL DEFAULT 1,
    guncel_fiyat     REAL NOT NULL CHECK (guncel_fiyat >= 0),
    guncel_sure_dk   INTEGER NOT NULL CHECK (guncel_sure_dk > 0),
    one_cikan_mi     INTEGER NOT NULL DEFAULT 0,
    aktif_mi         INTEGER NOT NULL DEFAULT 1,   -- fiziksel silme yok, mantıksal pasifleştirme
    islem_oncesi_sonrasi TEXT                      -- EK: FR-02 "işlem öncesi/sonrası kurallar"
);

-- EK: FR-02/FR-20 "işleme özel SSS" için
CREATE TABLE IF NOT EXISTS hizmet_sss (
    sss_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    hizmet_id  INTEGER NOT NULL REFERENCES hizmetler(hizmet_id),
    soru       TEXT NOT NULL,
    cevap      TEXT NOT NULL,
    sira       INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS uzman_hizmetleri (
    uzman_id   INTEGER NOT NULL REFERENCES uzmanlar(uzman_id),
    hizmet_id  INTEGER NOT NULL REFERENCES hizmetler(hizmet_id),
    PRIMARY KEY (uzman_id, hizmet_id)
);

CREATE TABLE IF NOT EXISTS uzman_vardiyalari (
    vardiya_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    uzman_id         INTEGER NOT NULL REFERENCES uzmanlar(uzman_id),
    gun_no           INTEGER NOT NULL CHECK (gun_no BETWEEN 1 AND 7),   -- 1=Pzt ... 7=Paz
    baslangic_saati  TEXT NOT NULL,
    bitis_saati      TEXT NOT NULL,
    calisiyor_mu     INTEGER NOT NULL DEFAULT 1,
    UNIQUE (uzman_id, gun_no)
);

CREATE TABLE IF NOT EXISTS uzman_izinleri (        -- öğle molası, yıllık izin, rapor
    izin_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    uzman_id          INTEGER NOT NULL REFERENCES uzmanlar(uzman_id),
    baslangic_zamani  TEXT NOT NULL,                -- 'YYYY-MM-DD HH:MM'
    bitis_zamani      TEXT NOT NULL,
    neden             TEXT
);

CREATE TABLE IF NOT EXISTS kampanyalar (
    kampanya_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    baslik             TEXT NOT NULL,
    icerik_aciklamasi  TEXT,
    indirim_orani      REAL,
    paket_tutari       REAL,
    baslangic_tarihi   TEXT NOT NULL,
    bitis_tarihi       TEXT NOT NULL,
    aktif_mi           INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS randevular (
    randevu_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    referans_kodu     TEXT NOT NULL UNIQUE,                -- NB-2026-8492 (12 hane)
    musteri_id        INTEGER NOT NULL REFERENCES kullanicilar(kullanici_id),
    uzman_id          INTEGER NOT NULL REFERENCES uzmanlar(uzman_id),
    hizmet_id         INTEGER NOT NULL REFERENCES hizmetler(hizmet_id),   -- ilk/ana hizmet
    kampanya_id       INTEGER REFERENCES kampanyalar(kampanya_id),
    randevu_tarihi    TEXT NOT NULL,                       -- YYYY-MM-DD
    baslangic_saati   TEXT NOT NULL,                       -- HH:MM
    bitis_saati       TEXT NOT NULL,
    uygulanan_fiyat   REAL NOT NULL,                       -- işlem anı TOPLAM tutar (FR-20)
    uygulanan_sure_dk INTEGER NOT NULL,                    -- işlem anı TOPLAM süre
    musteri_notu      TEXT,
    durum             TEXT NOT NULL DEFAULT 'Onaylandi'
        CHECK (durum IN ('Onaylandi','HatirlatmaGonderildi','Islemde','Tamamlandi','IptalEdildi','Gelmedi')),
    olusturma_tarihi  TEXT NOT NULL DEFAULT (datetime('now', '+3 hours')),
    kaynak            TEXT NOT NULL DEFAULT 'web' CHECK (kaynak IN ('web','manuel'))  -- EK: Bölüm 3.1 "randevu kaynağı"
);

-- R-01: (uzman_id, randevu_tarihi, baslangic_saati) benzersizlik kısıtı.
-- İptal/gelmedi kayıtları bu saati kilitlememeli, o yüzden kısmi (partial) indeks.
CREATE UNIQUE INDEX IF NOT EXISTS ux_randevu_slot
    ON randevular (uzman_id, randevu_tarihi, baslangic_saati)
    WHERE durum NOT IN ('IptalEdildi', 'Gelmedi');
CREATE INDEX IF NOT EXISTS ix_randevu_uzman_gun ON randevular (uzman_id, randevu_tarihi);
CREATE INDEX IF NOT EXISTS ix_randevu_musteri   ON randevular (musteri_id);

-- EK: FR-10 "tekli veya çoklu hizmet seçimi" -> bir randevuda birden çok hizmet
CREATE TABLE IF NOT EXISTS randevu_hizmetleri (
    randevu_id         INTEGER NOT NULL REFERENCES randevular(randevu_id),
    hizmet_id          INTEGER NOT NULL REFERENCES hizmetler(hizmet_id),
    uygulanan_fiyat    REAL NOT NULL,
    uygulanan_sure_dk  INTEGER NOT NULL,
    PRIMARY KEY (randevu_id, hizmet_id)
);

CREATE TABLE IF NOT EXISTS galeri_gorselleri (
    galeri_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    hizmet_id            INTEGER REFERENCES hizmetler(hizmet_id),
    kategori_adi         TEXT NOT NULL,
    oncesi_uri           TEXT NOT NULL,
    sonrasi_uri          TEXT NOT NULL,
    musteri_yayin_onayi  INTEGER NOT NULL DEFAULT 0,        -- FR-21: yazılı yayın onayı
    aktif_mi             INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS bildirim_kuyrugu (
    bildirim_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    randevu_id         INTEGER NOT NULL REFERENCES randevular(randevu_id),
    bildirim_tipi      TEXT NOT NULL,                       -- Onay | Hatirlatma_24sa | Iptal
    kanal              TEXT NOT NULL DEFAULT 'SMS',         -- SMS | WhatsApp
    alici_telefon      TEXT NOT NULL,
    mesaj_icerigi      TEXT NOT NULL,
    gonderim_durumu    TEXT NOT NULL DEFAULT 'Bekliyor',    -- Bekliyor | Gonderildi | Basarisiz
    deneme_sayisi      INTEGER NOT NULL DEFAULT 0,          -- en fazla 3
    son_deneme_zamani  TEXT
);
CREATE INDEX IF NOT EXISTS ix_bildirim_durum ON bildirim_kuyrugu (gonderim_durumu);

-- EK: FR-15 "iletişim formunda KVKK onayı"
CREATE TABLE IF NOT EXISTS iletisim_mesajlari (
    mesaj_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ad_soyad          TEXT NOT NULL,
    telefon           TEXT NOT NULL,
    mesaj             TEXT NOT NULL,
    kvkk_onay_tarihi  TEXT NOT NULL,
    olusturma_tarihi  TEXT NOT NULL DEFAULT (datetime('now', '+3 hours'))
);
