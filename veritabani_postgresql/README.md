# Nova Beauty — PostgreSQL veri tabanı

**Ödev 3 (Tasarım Raporu) Bölüm 4** şemasının PostgreSQL karşılığı: 18 tablo (raporun 13 tablosu + `hizmet_sss`, `randevu_hizmetleri`, `iletisim_mesajlari`, `denetim_kayitlari`, `oturumlar`).
Dosyalar sırayla çalıştırılır:

| Dosya | Ne yapar |
|---|---|
| `01_sema.sql` | Tabloları, ilişkileri (yabancı anahtar), kısıtları ve çift rezervasyon engelini kurar. Tekrar çalıştırılabilir. |
| `02_ornek_veri.sql` | Demo veriyi yükler (28 hizmet, 6 kategori, 3 uzman, üyeler/personel, kampanya, randevu…) |
| `03_ornek_sorgular.sql` | Sunumda gösterebileceğin örnek sorgular |

> Site `.env` dosyasında `DB_CONNECTION=pgsql` ise tabloları kendisi de kurar (`python -m nova.seed --sifirla`). Bu SQL dosyaları, veri tabanını **elle / pgAdmin ile** kurmak ve hocaya göstermek içindir. İkisini birden yapmana gerek yok.

## pgAdmin ile kurulum
1. pgAdmin'i aç, **Servers > PostgreSQL** sunucusuna bağlan (kurulumda belirlediğin `postgres` parolası).
2. **Databases**'e sağ tıkla > **Create > Database...** > adı `nova_beauty_db` > **Save**.
3. `nova_beauty_db`'ye sağ tıkla > **Query Tool**.
4. **Open File** simgesiyle `01_sema.sql`'i aç, **F5** ile çalıştır ("Query returned successfully").
5. Aynı şekilde `02_ornek_veri.sql`'i çalıştır.
6. Kontrol: `SELECT COUNT(*) FROM hizmetler;` → **28**.
7. Tabloları görmek için `nova_beauty_db > Schemas > public > Tables` > sağ tık > Refresh.

## ER diyagramı (hoca isterse)
`nova_beauty_db` > sağ tık > **ERD For Database**. pgAdmin tabloları ve ilişkileri çizer.

## Önemli tasarım noktaları (rapordaki karşılıkları)
- **Roller:** `roller` tablosu: `uye`, `uzman`, `on_buro`, `yonetici` (Ödev 3 Bölüm 7.2 yetki matrisi).
- **Çift rezervasyon engeli (R-01, TC-01):** `ux_randevu_slot` kısmi benzersiz indeksi + uygulamadaki kilit; aynı uzmanın aynı gün aynı saatine ikinci aktif randevuyu veri tabanı seviyesinde reddeder. İptal/gelmedi kayıtları saati kilitlemez.
- **Fiyat anlık görüntüsü (TC-07):** `randevular.uygulanan_fiyat`, `uygulanan_sure_dk` ve `randevu_hizmetleri` randevu anındaki değeri saklar.
- **Vardiya / mola / izin (TC-05):** `uzman_vardiyalari` (gün bazlı), `uzman_molalari` (vardiya içi haftalık mola), `uzman_izinleri` (tarih aralığı; o günler tümüyle kapanır).
- **Oturumlar (ADR-003):** `oturumlar` tablosunda yenileme token'ının yalnızca **SHA-256 özeti**, `son_etkinlik_zamani` ve iptal tarihi tutulur (30 dk hareketsizlikte oturum biter).
- **Bildirim kuyruğu (FR-24, TC-06):** `bildirim_kuyrugu`: `durum`, `deneme_sayisi` (en çok 3), `sonraki_deneme_zamani` (+5 dk), `son_hata`.
- **Denetim kaydı (Bölüm 7.3):** `denetim_kayitlari` kritik işlemleri (parola/token yazmadan) saklar.
- **Silme yerine pasifleştirme:** `aktif_mi` alanları. **KVKK:** `kullanicilar.kvkk_onay_tarihi`; galeride `musteri_yayin_onayi`.
