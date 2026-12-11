"""Veritabanı şeması — TEK KAYNAK. PostgreSQL ve SQLite DDL'i buradan üretilir.

Tablolar Ödev 3 (Tasarım Raporu) Bölüm 4'teki mantıksal şemayı izler:
roller, kullanicilar, uzmanlar, kategoriler, hizmetler, uzman_hizmetleri, uzman_vardiyalari, uzman_molalari,
uzman_izinleri, randevular, randevu_hizmetleri, kampanyalar, galeri_gorselleri, bildirim_kuyrugu, oturumlar.
"EK:" ile işaretli alan/tablolar gereksinim raporunun (FR) istediği ama tasarım tablosunda adı geçmeyen küçük eklemelerdir;
denetim_kayitlari ise Bölüm 7.3 "kritik işlemler için denetim kaydı" gereğidir.

PostgreSQL'e dosya olarak vermek için:   python -m nova.sema > veritabani_postgresql/01_sema.sql
"""

SABLON = """
CREATE TABLE IF NOT EXISTS roller (
    rol_id    INTEGER PRIMARY KEY,
    rol_adi   VARCHAR(20) NOT NULL UNIQUE,              -- uye | uzman | on_buro | yonetici
    aciklama  TEXT
);
INSERT INTO roller (rol_id, rol_adi, aciklama) VALUES
    (1, 'uye',      'Kayıtlı müşteri (üye): kendi randevularını oluşturur ve yönetir'),
    (2, 'uzman',    'Uzman estetisyen: yalnızca kendisine atanmış seansları salt okunur görür'),
    (3, 'on_buro',  'Ön büro: takvim, randevu durumu, manuel randevu, vardiya/izin ve bildirim işlemleri'),
    (4, 'yonetici', 'Salon yöneticisi: tam yetki (hizmet, fiyat, kampanya, galeri, uzman, üye analizi)')
ON CONFLICT (rol_id) DO NOTHING;

CREATE TABLE IF NOT EXISTS kullanicilar (
    kullanici_id         {PK},
    rol_id               INTEGER NOT NULL REFERENCES roller(rol_id),
    ad_soyad             VARCHAR(120) NOT NULL,
    telefon              VARCHAR(20)  NOT NULL UNIQUE,
    eposta               VARCHAR(160) NOT NULL UNIQUE,
    parola_hash          TEXT NOT NULL,                   -- asla açık metin değil (NFR-02)
    kvkk_onay_tarihi     {TS},                            -- FR-15: açık rıza zaman damgası
    aktif_mi             {BOOL} NOT NULL DEFAULT {TRUE},
    son_etkinlik_zamani  {TS},
    olusturma_tarihi     {TS} NOT NULL DEFAULT {NOW}
);

CREATE TABLE IF NOT EXISTS uzmanlar (
    uzman_id          {PK},
    kullanici_id      INTEGER NOT NULL UNIQUE REFERENCES kullanicilar(kullanici_id),   -- kullanıcı 1:0..1 uzman profili
    unvan             VARCHAR(120) NOT NULL,
    deneyim_yili      INTEGER NOT NULL DEFAULT 0 CHECK (deneyim_yili >= 0),
    uzmanlik_alanlari TEXT,
    biyografi         TEXT,                                 -- EK: FR-06
    fotograf_url      TEXT,                                 -- EK: FR-06
    sertifikalar      TEXT,                                 -- EK: FR-06 "mesleki sertifikalar"
    aktif_mi          {BOOL} NOT NULL DEFAULT {TRUE}
);

CREATE TABLE IF NOT EXISTS kategoriler (
    kategori_id    {PK},
    kategori_adi   VARCHAR(80) NOT NULL UNIQUE,
    kisa_ad        VARCHAR(40),                             -- EK: galeri süzgeci etiketi (örn. "Cilt Bakımı")
    aktif_mi       {BOOL} NOT NULL DEFAULT {TRUE}
);

CREATE TABLE IF NOT EXISTS hizmetler (
    hizmet_id        {PK},
    kategori_id      INTEGER NOT NULL REFERENCES kategoriler(kategori_id),
    hizmet_adi       VARCHAR(120) NOT NULL,
    aciklama         TEXT,
    sure_dk          INTEGER NOT NULL CHECK (sure_dk > 0),
    fiyat            {MONEY} NOT NULL CHECK (fiyat >= 0),
    one_cikan_mi     {BOOL} NOT NULL DEFAULT {FALSE},
    aktif_mi         {BOOL} NOT NULL DEFAULT {TRUE},        -- fiziksel silme yok, pasifleştirme
    cihaz_bilgisi    VARCHAR(200),                          -- EK: FR-02
    onerilen_seans   INTEGER NOT NULL DEFAULT 1 CHECK (onerilen_seans >= 1),   -- EK: FR-02
    islem_oncesi_sonrasi TEXT                               -- EK: FR-02 "işlem öncesi ve sonrası kurallar"
);

CREATE TABLE IF NOT EXISTS hizmet_sss (                     -- EK: FR-02 "işleme özel SSS"
    sss_id     {PK},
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

CREATE TABLE IF NOT EXISTS uzman_vardiyalari (              -- haftalık çalışma aralığı (kayıt yoksa o gün çalışmıyor)
    vardiya_id       {PK},
    uzman_id         INTEGER NOT NULL REFERENCES uzmanlar(uzman_id),
    gun              INTEGER NOT NULL CHECK (gun BETWEEN 1 AND 7),     -- 1=Pazartesi ... 7=Pazar
    baslangic_saati  {TIME} NOT NULL,
    bitis_saati      {TIME} NOT NULL,
    CHECK (bitis_saati > baslangic_saati),
    UNIQUE (uzman_id, gun)
);

CREATE TABLE IF NOT EXISTS uzman_molalari (                 -- vardiya içinde kapalı zaman blokları (örn. öğle molası)
    mola_id          {PK},
    uzman_id         INTEGER NOT NULL REFERENCES uzmanlar(uzman_id),
    gun              INTEGER NOT NULL CHECK (gun BETWEEN 1 AND 7),
    baslangic_saati  {TIME} NOT NULL,
    bitis_saati      {TIME} NOT NULL,
    CHECK (bitis_saati > baslangic_saati)
);

CREATE TABLE IF NOT EXISTS uzman_izinleri (                 -- tarih aralığındaki tüm zamanlar müsaitlikten çıkar
    izin_id          {PK},
    uzman_id         INTEGER NOT NULL REFERENCES uzmanlar(uzman_id),
    baslangic_tarihi {DATE} NOT NULL,
    bitis_tarihi     {DATE} NOT NULL,
    aciklama         TEXT,
    CHECK (bitis_tarihi >= baslangic_tarihi)
);

CREATE TABLE IF NOT EXISTS kampanyalar (
    kampanya_id        {PK},
    kampanya_adi       VARCHAR(120) NOT NULL,
    indirim_orani      {MONEY} CHECK (indirim_orani IS NULL OR (indirim_orani >= 0 AND indirim_orani <= 100)),
    baslangic_tarihi   {DATE} NOT NULL,
    bitis_tarihi       {DATE} NOT NULL,
    aktif_mi           {BOOL} NOT NULL DEFAULT {TRUE},
    icerik_aciklamasi  TEXT,                                -- EK: FR-04 "paket içeriği"
    paket_fiyati       {MONEY},                             -- EK: FR-04 "paket tutarı"
    CHECK (bitis_tarihi >= baslangic_tarihi)
);

CREATE TABLE IF NOT EXISTS randevular (
    randevu_id         {PK},
    referans_kodu      VARCHAR(20) NOT NULL UNIQUE,         -- NB-2026-8492
    musteri_id         INTEGER NOT NULL REFERENCES kullanicilar(kullanici_id),
    uzman_id           INTEGER NOT NULL REFERENCES uzmanlar(uzman_id),
    randevu_tarihi     {DATE} NOT NULL,
    baslangic_saati    {TIME} NOT NULL,
    bitis_saati        {TIME} NOT NULL,
    durum              VARCHAR(24) NOT NULL DEFAULT 'Onaylandi'
        CHECK (durum IN ('Onaylandi','HatirlatmaGonderildi','Islemde','Tamamlandi','IptalEdildi','Gelmedi')),
    musteri_notu       TEXT,
    uygulanan_fiyat    {MONEY} NOT NULL,                    -- işlem anı TOPLAM tutar (FR-20)
    uygulanan_sure_dk  INTEGER NOT NULL,                    -- işlem anı TOPLAM süre
    olusturma_tarihi   {TS} NOT NULL DEFAULT {NOW},
    kampanya_id        INTEGER REFERENCES kampanyalar(kampanya_id),                   -- EK
    kaynak             VARCHAR(10) NOT NULL DEFAULT 'web' CHECK (kaynak IN ('web','manuel')),   -- EK: Bölüm 3.1
    CHECK (bitis_saati > baslangic_saati)
);
-- Çifte rezervasyon: aynı uzman + gün + başlangıç, aktif iki kayıt olamaz. İptal/Gelmedi kayıtları saati kilitlemez.
-- (Aralık çakışmasını transaction içindeki kontrol + işlem kilidi yakalar; bu indeks son güvenlik ağıdır.)
CREATE UNIQUE INDEX IF NOT EXISTS ux_randevu_slot
    ON randevular (uzman_id, randevu_tarihi, baslangic_saati)
    WHERE durum NOT IN ('IptalEdildi', 'Gelmedi');
CREATE INDEX IF NOT EXISTS ix_randevu_uzman_gun ON randevular (uzman_id, randevu_tarihi);
CREATE INDEX IF NOT EXISTS ix_randevu_musteri   ON randevular (musteri_id);

CREATE TABLE IF NOT EXISTS randevu_hizmetleri (             -- çoklu hizmet + işlem anı fiyat/süre kopyası
    randevu_id         INTEGER NOT NULL REFERENCES randevular(randevu_id),
    hizmet_id          INTEGER NOT NULL REFERENCES hizmetler(hizmet_id),
    uygulanan_fiyat    {MONEY} NOT NULL,
    uygulanan_sure_dk  INTEGER NOT NULL,
    PRIMARY KEY (randevu_id, hizmet_id)
);

CREATE TABLE IF NOT EXISTS galeri_gorselleri (
    gorsel_id            {PK},
    kategori_id          INTEGER NOT NULL REFERENCES kategoriler(kategori_id),
    once_resim           TEXT NOT NULL,
    sonra_resim          TEXT NOT NULL,
    musteri_yayin_onayi  {BOOL} NOT NULL DEFAULT {FALSE},   -- FR-21: yazılı yayın onayı; false ise yayınlanamaz
    aktif_mi             {BOOL} NOT NULL DEFAULT {TRUE}
);

CREATE TABLE IF NOT EXISTS bildirim_kuyrugu (
    bildirim_id            {PK},
    randevu_id             INTEGER NOT NULL REFERENCES randevular(randevu_id),
    kanal                  VARCHAR(12) NOT NULL DEFAULT 'SMS',            -- SMS | WhatsApp
    mesaj                  TEXT NOT NULL,
    durum                  VARCHAR(12) NOT NULL DEFAULT 'Bekliyor'
        CHECK (durum IN ('Bekliyor','Gonderildi','Basarisiz')),
    deneme_sayisi          INTEGER NOT NULL DEFAULT 0,                    -- en fazla 3
    sonraki_deneme_zamani  {TS},                                          -- NULL = hemen; hata sonrası +5 dk
    son_hata               TEXT,
    olusturma_tarihi       {TS} NOT NULL DEFAULT {NOW},
    gonderim_tarihi        {TS},
    bildirim_turu          VARCHAR(20) NOT NULL DEFAULT 'Onay',           -- EK: Onay | Hatirlatma_24sa | Iptal
    alici_telefon          VARCHAR(20) NOT NULL                           -- EK
);
CREATE INDEX IF NOT EXISTS ix_bildirim_durum ON bildirim_kuyrugu (durum);

CREATE TABLE IF NOT EXISTS oturumlar (                      -- ADR-003: sunucu tarafı oturum + refresh token
    oturum_id            {PK},
    kullanici_id         INTEGER NOT NULL REFERENCES kullanicilar(kullanici_id),
    refresh_token_hash   VARCHAR(64) NOT NULL UNIQUE,                     -- token'ın kendisi değil SHA-256 özeti
    son_etkinlik_zamani  {TS} NOT NULL,                                   -- 30 dk hareketsizlik kontrolü
    sona_erme_zamani     {TS} NOT NULL,
    iptal_tarihi         {TS},
    olusturma_tarihi     {TS} NOT NULL DEFAULT {NOW}
);
CREATE INDEX IF NOT EXISTS ix_oturum_kullanici ON oturumlar (kullanici_id);

CREATE TABLE IF NOT EXISTS denetim_kayitlari (              -- Bölüm 7.3: kim, ne zaman, hangi kaynağı etkiledi
    denetim_id        {PK},
    kullanici_id      INTEGER REFERENCES kullanicilar(kullanici_id),
    islem             VARCHAR(60) NOT NULL,
    kaynak_turu       VARCHAR(40),
    kaynak_id         INTEGER,
    ayrinti           TEXT,                                               -- parola/token/sağlık notu ASLA yazılmaz
    ip                VARCHAR(45),
    olusturma_tarihi  {TS} NOT NULL DEFAULT {NOW}
);

CREATE TABLE IF NOT EXISTS iletisim_mesajlari (             -- EK: FR-15 iletişim formu
    mesaj_id          {PK},
    ad_soyad          VARCHAR(120) NOT NULL,
    telefon           VARCHAR(20) NOT NULL,
    mesaj             TEXT NOT NULL,
    kvkk_onay_tarihi  {TS} NOT NULL,
    olusturma_tarihi  {TS} NOT NULL DEFAULT {NOW}
);
"""

TURLER = {
    "sqlite": dict(PK="INTEGER PRIMARY KEY AUTOINCREMENT", BOOL="INTEGER", TRUE="1", FALSE="0", TS="TEXT", DATE="TEXT",
                   TIME="TEXT", MONEY="REAL", NOW="(datetime('now', '+3 hours'))"),
    "pgsql": dict(PK="INTEGER GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY", BOOL="BOOLEAN", TRUE="TRUE", FALSE="FALSE",
                  TS="TIMESTAMP", DATE="DATE", TIME="TIME", MONEY="NUMERIC(10,2)",
                  NOW="(now() AT TIME ZONE 'Europe/Istanbul')"),
}


def ddl(tur):
    s = SABLON
    for k, v in TURLER[tur].items():
        s = s.replace("{" + k + "}", v)
    return s


if __name__ == "__main__":
    import sys
    tur = sys.argv[1] if len(sys.argv) > 1 else "pgsql"
    print("-- Nova Beauty — PostgreSQL şeması (Ödev 3 Bölüm 4). nova/sema.py'den üretilmiştir.")
    print("-- pgAdmin: nova_beauty_db veri tabanında Query Tool > bu dosyayı aç > Execute (F5). Tekrar çalıştırılabilir.\n")
    print(ddl(tur))
