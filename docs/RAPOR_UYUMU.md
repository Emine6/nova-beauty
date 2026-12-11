# Rapor uyumu ve notlar

## Gereksinim → uygulama
| Gereksinim | Nerede |
|---|---|
| FR-01/02 hizmet kataloğu, detay, SSS, yasal uyarı | `/hizmetler`, `/hizmetler/<id>-<ad>`; `GET /api/services` |
| FR-04 kampanyalar (süresi dolan gizlenir) | `/kampanyalar`; gece işi `isler.kampanyalari_pasife_al` |
| FR-05/25 öncesi-sonrası galeri, KVKK yayın onayı | `/galeri`; `musteri_yayin_onayi` (onaysız görsel API'den çıkmaz) |
| FR-06 kadro | `/kadromuz` |
| FR-10/11/12 çoklu hizmet, uzman, "Fark Etmez", anlık onay | 4 adımlı sihirbaz `/randevu`; `randevu_motoru.py` |
| FR-13/15 üyelik, parola sıfırlama, KVKK | `/api/auth/*`; bcrypt/Argon2id; `kvkk_onay_tarihi` |
| FR-14 iptal/erteleme, 12 saat kuralı | `/randevularim`; `409 CANCELLATION_WINDOW_CLOSED` |
| FR-16–21 uzman paneli, yönetim, vardiya/mola/izin, fiyat, kampanya/galeri | `/uzman-paneli`, `/yonetim` |
| FR-22–24 onay SMS'i, 24 sa hatırlatma, yeniden deneme + uyarı | `bildirim.py`, `isler.py`, `bildirim_kuyrugu` |
| NFR-02 oturum 30 dk, RBAC, hız sınırı, kilit | `guvenlik.py`; `oturumlar.son_etkinlik_zamani` |
| NFR-03 eşzamanlı rezervasyon (TC-01) | benzersiz kısmi indeks + kilit; testte 100 eşzamanlı istek → 1 kayıt |
| NFR-06 RPO/RTO | `betikler/yedekle.py`, `geri_yukle.py`, `DEPLOY.md` |
| Test hedefi ≥ %80 kapsam | SQLite çalıştırmasında %80 (PostgreSQL'e özgü `db.py` dalları ayrıca PostgreSQL turunda sınanır) |

## Raporlardaki tutarsızlıklar / yaptığım yorumlar (ekibe not)
1. **ER diyagramı (PNG) ile Ödev 3 şeması farklı** (örn. PNG'de `uzman_izinleri` saat bazlı, Ödev 3'te tarih aralığı). Karar: **Ödev 3 esas alındı.**
2. **Ödev 3'te hizmet–kategori tablosu `kategoriler`**, ER'de yoktu; eklendi. Ödev 3'te bulunmayan ama gereksinimlerin istediği `hizmet_sss`, `randevu_hizmetleri` (çoklu hizmet), `iletisim_mesajlari`, `denetim_kayitlari` tabloları eklendi.
3. **Rapor "Next.js/React" diyor** — ön yüz bu yüzden yeniden yazıldı. Sunucu taraflı render (SSR) yerine statik dışa aktarım seçildi (tek süreç, kolay yayın); gerekirse Next.js'i ayrı sunucuda çalıştırmak mümkündür.
4. **Yetki matrisi:** Ön büro; takvim, manuel randevu, vardiya/izin ve bildirim uyarılarını yönetir; hizmet/kampanya/galeri/üye analizi ve uzman profili yalnızca yöneticidedir (Bölüm 7.2).
5. **Mola modeli:** Ödev 3'te "uzman_molalari" vardiya içi haftalık bloktur; uygulamada her gün için tek mola girilebilir.
6. **Erişim token'ı 15 dk**, yenileme token'ı 7 gün, 30 dk hareketsizlikte oturum biter (raporda süre rakamı yok; bu değerler `nova/ayarlar.py`'den değiştirilir).
7. **SMS sağlayıcısı** raporda belirtilmemiş; simülasyon vardır (`NOVA_SMS_FAIL=1` ile TC-06 hata senaryosu denenir).
