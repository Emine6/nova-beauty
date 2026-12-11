-- Nova Beauty — örnek sorgular (pgAdmin Query Tool'da tek tek seçip F5 ile çalıştırın). Tablo/alan adları Ödev 3 Bölüm 4'e göredir.

-- 1) Aktif hizmetler, kategoriye göre (FR-01)
SELECT c.kategori_adi, h.hizmet_adi, h.sure_dk, h.fiyat
FROM hizmetler h JOIN kategoriler c ON c.kategori_id = h.kategori_id
WHERE h.aktif_mi ORDER BY c.kategori_adi, h.hizmet_adi;

-- 2) Bir günün randevuları: danışan, hizmet(ler), uzman, saat, durum (FR-17)
SELECT r.referans_kodu, k.ad_soyad AS danisan,
       STRING_AGG(h.hizmet_adi, ' + ' ORDER BY h.hizmet_adi) AS hizmetler,
       uk.ad_soyad AS uzman, r.randevu_tarihi, r.baslangic_saati, r.bitis_saati, r.durum
FROM randevular r
JOIN kullanicilar k       ON k.kullanici_id = r.musteri_id
JOIN randevu_hizmetleri rh ON rh.randevu_id = r.randevu_id
JOIN hizmetler h          ON h.hizmet_id = rh.hizmet_id
JOIN uzmanlar u           ON u.uzman_id = r.uzman_id
JOIN kullanicilar uk      ON uk.kullanici_id = u.kullanici_id
GROUP BY r.randevu_id, r.referans_kodu, k.ad_soyad, uk.ad_soyad
ORDER BY r.randevu_tarihi, r.baslangic_saati;

-- 3) En çok talep gören hizmetler (iptal/gelmedi hariç) — üye analizi (US-15)
SELECT h.hizmet_adi, COUNT(*) AS randevu_sayisi, COUNT(DISTINCT r.musteri_id) AS uye_sayisi
FROM randevu_hizmetleri rh
JOIN randevular r ON r.randevu_id = rh.randevu_id
JOIN hizmetler h  ON h.hizmet_id = rh.hizmet_id
WHERE r.durum NOT IN ('IptalEdildi','Gelmedi')
GROUP BY h.hizmet_adi ORDER BY randevu_sayisi DESC;

-- 4) Uzman başına hizmet sayısı
SELECT uk.ad_soyad AS uzman, COUNT(*) AS hizmet_sayisi
FROM uzman_hizmetleri uh
JOIN uzmanlar u ON u.uzman_id = uh.uzman_id
JOIN kullanicilar uk ON uk.kullanici_id = u.kullanici_id
GROUP BY uk.ad_soyad;

-- 5) "Gelmedi" sayısı 2 ve üzeri olan üyeler (FR-17 / R-05 takibi)
SELECT k.ad_soyad, k.telefon, COUNT(*) AS gelmedi_sayisi
FROM randevular r JOIN kullanicilar k ON k.kullanici_id = r.musteri_id
WHERE r.durum = 'Gelmedi' GROUP BY k.ad_soyad, k.telefon HAVING COUNT(*) >= 2;

-- 6) Uzmanların haftalık vardiya, mola ve gelecek izinleri (FR-19)
SELECT uk.ad_soyad AS uzman, v.gun, v.baslangic_saati AS vardiya_bas, v.bitis_saati AS vardiya_bit,
       m.baslangic_saati AS mola_bas, m.bitis_saati AS mola_bit
FROM uzman_vardiyalari v
JOIN uzmanlar u ON u.uzman_id = v.uzman_id JOIN kullanicilar uk ON uk.kullanici_id = u.kullanici_id
LEFT JOIN uzman_molalari m ON m.uzman_id = v.uzman_id AND m.gun = v.gun
ORDER BY uk.ad_soyad, v.gun;

-- 7) Gönderilemeyen bildirimler (FR-24 — yönetim paneli uyarısı)
SELECT bildirim_id, randevu_id, kanal, durum, deneme_sayisi, son_hata, sonraki_deneme_zamani
FROM bildirim_kuyrugu WHERE durum = 'Basarisiz' ORDER BY bildirim_id DESC;

-- 8) Çift rezervasyon engeli (R-01) denemesi: aynı uzman, aynı gün, aynı saate ikinci aktif randevu EKLENEMEZ.
--    Aşağıdaki sorgu "duplicate key value violates unique constraint ux_randevu_slot" hatası verir (beklenen davranış).
INSERT INTO randevular (referans_kodu, musteri_id, uzman_id, randevu_tarihi, baslangic_saati, bitis_saati, uygulanan_fiyat, uygulanan_sure_dk)
SELECT 'NB-TEST-0001', musteri_id, uzman_id, randevu_tarihi, baslangic_saati, bitis_saati, 1, 1
FROM randevular WHERE durum = 'Onaylandi' LIMIT 1;

-- 9) Rol dağılımı
SELECT ro.rol_adi, COUNT(*) AS kullanici_sayisi FROM kullanicilar k JOIN roller ro ON ro.rol_id = k.rol_id GROUP BY ro.rol_adi ORDER BY ro.rol_adi;
