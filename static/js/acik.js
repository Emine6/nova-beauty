'use strict';
/* =====================================================================
   acik.js — giriş gerektirmeyen sayfalar (FR-01 … FR-09):
   anasayfa, hizmet kataloğu + detay penceresi, kadro, kampanyalar, galeri, iletişim
   ===================================================================== */

NB.katKisa = (k) => ({
  'Lazer Epilasyon ve Tüy Alma': 'Lazer Epilasyon', 'Medikal ve Profesyonel Cilt Bakımı': 'Cilt Bakımı',
  'Bölgesel İncelme ve Vücut Şekillendirme': 'Bölgesel İncelme', 'Kalıcı Makyaj ve Kaş-Kirpik Tasarımı': 'Kaş & Kirpik',
  'El-Ayak ve Tırnak Stüdyosu': 'El & Tırnak', 'Özel Konsept ve Gelin Paketleri': 'Özel Paketler',
}[k] || k);

NB.hizmetleriYukle = async () => (NB.hizmetler = await NB.api('/hizmetler'));
NB.kategoriListesi = () => {
  const var_ = [...new Set(NB.hizmetler.map((h) => h.kategori_adi))];
  return [...NB.ayar.kategoriler.filter((k) => var_.includes(k)), ...var_.filter((k) => !NB.ayar.kategoriler.includes(k))];
};
NB.bas = (ad) => ad.split(' ').map((p) => p[0]).slice(0, 2).join('').toLocaleUpperCase('tr');

/* ---- hizmet kartı (anasayfa, katalog) */
NB.hizmetKart = (h, detayMetni = 'Detay & SSS') => {
  const i = NB.katIndeks(h.kategori_adi);
  return `<article class="kart hizmet-kart">
    <div class="kart-gorsel kat-${i}" role="img" aria-label="${NB.esc(NB.katKisa(h.kategori_adi))} kategorisi">${NB.ikon(NB.katIkon[i], 46)}
      <span class="kat-etiket">${NB.esc(NB.katKisa(h.kategori_adi))}</span><span class="fiyat-etiket">${NB.tl(h.guncel_fiyat)}</span></div>
    <div class="kart-ic"><p class="meta">${NB.ikon('clock', 15)} ${h.guncel_sure_dk} Dakika</p>
      <h3>${NB.esc(h.hizmet_adi)}</h3><p class="aciklama">${NB.esc(h.aciklama)}</p>
      ${h.cihaz_bilgisi ? `<p class="teknoloji"><strong>Teknoloji:</strong> ${NB.esc(h.cihaz_bilgisi)}</p>` : ''}
      <div class="kart-eylem"><a class="dugme ikincil" href="/hizmetler/${h.hizmet_id}-${NB.esc(h.slug)}" data-link>${NB.esc(detayMetni)}</a>
        <button type="button" class="dugme birincil" data-randevu-hizmet="${h.hizmet_id}">Randevu Al</button></div></div></article>`;
};

/* ---- öncesi/sonrası karşılaştırma çubuğu (FR-05). Çubuk native <input type=range>: klavyeyle de kullanılır */
NB.karsilastir = (g) => `<figure class="karsilastir" style="--p:50%">
  <img class="k-once" src="${NB.esc(g.oncesi_uri)}" alt="Öncesi: ${NB.esc(g.kategori_adi)} uygulaması" loading="lazy" data-yedek>
  <img class="k-sonra" src="${NB.esc(g.sonrasi_uri)}" alt="Sonrası: ${NB.esc(g.kategori_adi)} uygulaması" loading="lazy" data-yedek>
  <span class="k-etiket o">Öncesi</span><span class="k-etiket s">Sonrası</span><span class="k-cizgi" aria-hidden="true"></span>
  <input class="k-kaydirici" type="range" min="0" max="100" value="50" aria-label="Öncesi ve sonrası görselini karşılaştırmak için kaydırın">
  <figcaption>${NB.esc(g.kategori_adi)}</figcaption></figure>`;
document.addEventListener('input', (e) => {
  if (e.target.classList.contains('k-kaydirici')) e.target.closest('.karsilastir').style.setProperty('--p', e.target.value + '%');
});
/* görsel yüklenemezse bozuk simge yerine yer tutucu göster (US-14 olumsuz durum) */
const YER_TUTUCU = 'data:image/svg+xml;utf8,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 450"><rect width="600" height="450" fill="#f3dde1"/><text x="300" y="230" text-anchor="middle" font-family="Arial" font-size="22" fill="#8a3b4e">Görsel yüklenemedi</text></svg>');
document.addEventListener('error', (e) => {
  if (e.target.tagName === 'IMG' && e.target.hasAttribute('data-yedek') && e.target.src !== YER_TUTUCU) e.target.src = YER_TUTUCU;
}, true);

/* ---- KVKK metni (taslak: salonun hukuk danışmanı kendi metniyle değiştirmeli — rapor P11) */
NB.kvkkMetniAc = () => NB.modal.ac(`<div class="metin-kutu">
  <p class="uyari-kutu"><strong>Taslak metin.</strong> Bu metin örnektir; yayına almadan önce işletmenin hukuk danışmanınca hazırlanan resmi KVKK Aydınlatma Metni ile değiştirilmelidir.</p>
  <h3>Veri Sorumlusu</h3><p>${NB.esc(NB.ayar.salon.ad)}, ${NB.esc(NB.ayar.salon.adres)}.</p>
  <h3>İşlenen Kişisel Veriler ve Amaç</h3><p>Ad soyad, telefon, e-posta ve parola özeti; üyelik oluşturmak ve randevu hizmetini yürütmek, randevu onay/hatırlatma/iptal mesajlarını iletmek amacıyla işlenir. Randevu sırasında isteğe bağlı olarak yazdığınız cilt/alerji notları yalnızca hizmetin güvenli sunulması için ilgili uzmanla paylaşılır.</p>
  <h3>Saklama Süresi</h3><p>Hesabınızda 12 ay işlem yapılmazsa kişisel verileriniz otomatik olarak anonimleştirilir.</p>
  <h3>Haklarınız</h3><p>KVKK madde 11 kapsamındaki haklarınız için ${NB.esc(NB.ayar.salon.eposta)} adresine veya salonumuza başvurabilirsiniz.</p></div>`, { baslik: 'KVKK Aydınlatma Metni' });
document.addEventListener('click', (e) => { if (e.target.closest('[data-kvkk]')) { e.preventDefault(); NB.kvkkMetniAc(); } });

/* ---- Hizmet detay penceresi (FR-02 + FR-25 yasal uyarı) */
NB.hizmetDetayAc = async (id, listeYolu = '/hizmetler') => {
  let h;
  try { h = await NB.api(`/hizmetler/${id}`); } catch (e) { NB.toast(e.message, 'hata'); return; }
  const ld = document.createElement('script');       // Google için yapılandırılmış veri (Service)
  ld.type = 'application/ld+json'; ld.id = 'ld-hizmet';
  ld.textContent = JSON.stringify({ '@context': 'https://schema.org', '@type': 'Service', name: h.hizmet_adi, description: h.aciklama,
    provider: { '@type': 'BeautySalon', name: NB.ayar.salon.ad }, offers: { '@type': 'Offer', price: h.guncel_fiyat, priceCurrency: 'TRY' } });
  document.head.appendChild(ld);
  NB.modal.ac(`<div class="detay-ust"><span class="rozet">${NB.esc(NB.katKisa(h.kategori_adi))}</span>
      <div class="detay-fiyat">${NB.tl(h.guncel_fiyat)}<small>${h.guncel_sure_dk} dk • önerilen seans: ${h.onerilen_seans}</small></div></div>
    <p>${NB.esc(h.aciklama)}</p>
    <div class="bilgi-ikili"><div class="bilgi-kutu"><strong>Kullanılan Teknoloji</strong><span>${NB.esc(h.cihaz_bilgisi || 'Belirtilmemiş')}</span></div>
      <div class="bilgi-kutu"><strong>İşlem Öncesi / Sonrası</strong><span>${NB.esc(h.islem_oncesi_sonrasi || 'Randevu sırasında uzmanımız bilgilendirecektir.')}</span></div></div>
    ${h.sss.length ? `<h3 class="mini-baslik">Sıkça Sorulan Sorular</h3>${h.sss.map((s) => `<details class="sss"><summary>${NB.esc(s.soru)}</summary><p>${NB.esc(s.cevap)}</p></details>`).join('')}` : ''}
    ${NB.yasalUyari()}
    <button type="button" class="dugme birincil tam" data-randevu-hizmet="${h.hizmet_id}">Bu Hizmet İçin Hemen Randevu Al →</button>`,
  { baslik: h.hizmet_adi, genis: true, onKapat: () => { NB.$('#ld-hizmet')?.remove(); history.replaceState(null, '', listeYolu); NB.baslikAyarla('Hizmetlerimiz'); } });
  NB.baslikAyarla(h.hizmet_adi, h.aciklama);
};

/* ================================================================ ANASAYFA */
NB.sayfalar.anasayfa = async () => {
  const [, kampanyalar, galeri, sosyal] = await Promise.all([
    NB.hizmetleriYukle(), NB.api('/kampanyalar'), NB.api('/galeri'), NB.api('/sosyal')]);
  const one = NB.hizmetler.filter((h) => h.one_cikan_mi).slice(0, 6);
  const kat = NB.kategoriListesi().length;
  const yorumBlok = sosyal.yorumlar.length ? `<section class="bolum"><div class="kap"><div class="sosyal-kanit kart">
      <div class="puan">${sosyal.puan ? `<strong>${NB.esc(sosyal.puan)}</strong> <span class="yildiz">★</span>` : ''}<small>Google İşletme yorumları${sosyal.yorum_sayisi ? ` (${NB.esc(sosyal.yorum_sayisi)})` : ''}</small></div>
      <blockquote><p>“${NB.esc(sosyal.yorumlar[0].metin)}”</p><footer>— ${NB.esc(sosyal.yorumlar[0].yazar)}, <span class="yildiz">${'★'.repeat(Math.round(sosyal.yorumlar[0].puan))}</span></footer></blockquote>
      <button type="button" class="dugme ikincil" id="tum-yorumlar">Tüm Yorumlar</button></div></div></section>` : '';
  const igBlok = sosyal.instagram.length ? `<section class="bolum"><div class="kap"><h2 class="bolum-baslik">Instagram'da Biz</h2>
      <div class="ig-izgara">${sosyal.instagram.slice(0, 6).map((p) => `<a href="${NB.esc(p.baglanti || sosyal.instagram_profil || '#')}" target="_blank" rel="noopener noreferrer"><img src="${NB.esc(p.gorsel_url)}" alt="${NB.esc(p.aciklama || 'Nova Beauty Instagram gönderisi')}" loading="lazy" data-yedek></a>`).join('')}</div>
      ${sosyal.instagram_profil ? `<p class="merkez"><a class="dugme ikincil" href="${NB.esc(sosyal.instagram_profil)}" target="_blank" rel="noopener noreferrer">Instagram'da Takip Et</a></p>` : ''}</div></section>` : '';
  const html = `
  <section class="hero"><div class="kap hero-ic"><div class="hero-metin">
    <span class="rozet vurgulu">${NB.ikon('clock', 15)} 7/24 Çevrimiçi Randevu</span>
    <h1>Güzellikte <em>Yeni Bir</em> Dönem</h1>
    <p>Uzman kadromuzla cildinize ve vücudunuza özel bakım. Hizmeti, uzmanı ve saati kendiniz seçin; randevunuz anında onaylansın.</p>
    <div class="hero-dugme"><button type="button" class="dugme birincil buyuk" data-randevu>Çevrimiçi Randevu Al ${NB.ikon('arrow', 18)}</button>
      <a class="dugme ikincil buyuk" href="/hizmetler" data-link>Hizmetleri Keşfet</a></div>
    <dl class="istatistik"><div><dd>${kat}</dd><dt>Hizmet Kategorisi</dt></div><div><dd>${NB.hizmetler.length}</dd><dt>Alt İşlem</dt></div><div><dd>4 adım</dd><dt>Online Randevu</dt></div></dl></div>
    <div class="hero-gorsel" aria-hidden="true"><div class="hero-kart">${NB.ikon('sparkle', 64)}</div>
      <div class="hero-rozet"><strong>Anında Takvim Senkronizasyonu</strong><span>Randevunuz anında onaylanır</span></div></div></div></section>

  <section class="bolum"><div class="kap"><div class="bolum-ust"><div><span class="ust-etiket">Öne Çıkan Uygulamalar</span><h2 class="bolum-baslik">Popüler Hizmetlerimiz</h2></div>
    <a class="baglanti" href="/hizmetler" data-link>Tüm Hizmetleri Gör ${NB.ikon('arrow', 16)}</a></div>
    <div class="izgara dort">${one.map((h) => NB.hizmetKart(h, 'Detayları İncele')).join('')}</div></div></section>

  ${kampanyalar.length ? `<section class="bolum firsat"><div class="kap"><div class="firsat-serit"><div><span class="ust-etiket">Fırsatlar</span><h2>${NB.esc(kampanyalar[0].baslik)}</h2>
    <p>${NB.esc(kampanyalar[0].icerik_aciklamasi || '')}</p></div><a class="dugme birincil" href="/kampanyalar" data-link>Fırsatları Keşfet</a></div></div></section>` : ''}

  ${galeri.length ? `<section class="bolum"><div class="kap"><div class="bolum-ust"><div><span class="ust-etiket">Öncesi / Sonrası</span><h2 class="bolum-baslik">Uygulama Galerisi</h2></div>
    <a class="baglanti" href="/galeri" data-link>Galeriyi Gör ${NB.ikon('arrow', 16)}</a></div>
    <div class="izgara uc">${galeri.slice(0, 3).map(NB.karsilastir).join('')}</div>${NB.yasalUyari()}</div></section>` : ''}

  <section class="bolum"><div class="kap ekip-serit kart"><div><span class="ust-etiket">Uzman Kadro</span><h2>Sertifikalı Uzmanlarımızla Tanışın</h2>
    <p>Hizmetinize uygun uzmanı seçin veya sistem sizin için en uygun uzmanı atasın.</p></div><a class="dugme ikincil" href="/kadromuz" data-link>Ekibimizi Tanıyın</a></div></section>
  ${yorumBlok}${igBlok}`;
  return { baslik: '', aciklama: 'Nova Beauty Güzellik & Estetik Merkezi: hizmetleri, fiyatları ve uzman kadroyu inceleyin, 7/24 online randevu alın.', html,
    baglan: () => { NB.$('#tum-yorumlar')?.addEventListener('click', () => NB.modal.ac(`<ul class="yorum-liste">${sosyal.yorumlar.map((y) => `<li><div><strong>${NB.esc(y.yazar)}</strong> <span class="yildiz">${'★'.repeat(Math.round(y.puan))}</span> <small>${NB.esc(y.tarih || '')}</small></div><p>${NB.esc(y.metin)}</p></li>`).join('')}</ul>`, { baslik: 'Tüm Yorumlar', genis: true })); } };
};

/* ================================================================ HİZMET KATALOĞU */
NB.sayfalar.hizmetler = async (detayId, q) => {
  await NB.hizmetleriYukle();
  const sec = q.get('kategori') || '';
  const kats = NB.kategoriListesi();
  const liste = NB.hizmetler.filter((h) => !sec || h.kategori_adi === sec);
  const qs = sec ? `?kategori=${encodeURIComponent(sec)}` : '';
  const html = `<section class="bolum"><div class="kap"><header class="sayfa-ust"><span class="ust-etiket">${NB.hizmetler.length} alt işlem • ${kats.length} kategori</span><h1>Hizmet Kataloğumuz</h1></header>
    <nav class="cipler" aria-label="Hizmet kategorileri"><a class="cip${sec ? '' : ' secili'}" href="/hizmetler" data-link ${sec ? '' : 'aria-current="true"'}>Tümü</a>
      ${kats.map((k) => `<a class="cip${k === sec ? ' secili' : ''}" href="/hizmetler?kategori=${encodeURIComponent(k)}" data-link title="${NB.esc(k)}" ${k === sec ? 'aria-current="true"' : ''}>${NB.esc(NB.katKisa(k))}</a>`).join('')}</nav>
    ${liste.length ? `<div class="izgara uc">${liste.map((h) => NB.hizmetKart(h)).join('')}</div>` : '<p class="bos-mesaj">Bu kategoride henüz aktif işlem bulunmamaktadır.</p>'}
    ${NB.yasalUyari()}</div></section>`;
  return { baslik: sec ? NB.katKisa(sec) : 'Hizmetlerimiz', aciklama: 'Lazer epilasyon, cilt bakımı, bölgesel incelme, kalıcı makyaj, tırnak stüdyosu ve gelin paketleri: süre ve fiyat bilgileriyle tüm hizmetler.', html,
    baglan: () => { if (detayId) NB.hizmetDetayAc(Number(detayId), '/hizmetler' + qs); } };
};

/* ================================================================ KADRO (FR-06) */
NB.sayfalar.kadro = async () => {
  const uzmanlar = await NB.api('/uzmanlar');
  const html = `<section class="bolum"><div class="kap"><header class="sayfa-ust"><span class="ust-etiket">Uzman Kadro</span><h1>Kadromuz</h1></header>
    ${uzmanlar.length ? `<div class="izgara uc">${uzmanlar.map((u, i) => `<article class="kart uzman-kart">
      <div class="kart-gorsel kat-${i % 6}">${u.fotograf_url ? `<img src="${NB.esc(u.fotograf_url)}" alt="${NB.esc(u.ad_soyad)} fotoğrafı" loading="lazy" data-yedek>` : `<span class="avatar" aria-hidden="true">${NB.esc(NB.bas(u.ad_soyad))}</span>`}
        <span class="kat-etiket">${u.deneyim_yili} Yıl Deneyim</span></div>
      <div class="kart-ic"><h3>${NB.esc(u.ad_soyad)}</h3><p class="unvan">${NB.esc(u.unvan)}</p>
        <p class="meta">${NB.ikon('clock', 15)} ${NB.esc(u.vardiya_ozeti)}</p>
        ${u.biyografi ? `<p class="aciklama">${NB.esc(u.biyografi)}</p>` : ''}
        <div class="etiketler">${u.uzmanlik.map((x) => `<span class="etiket">${NB.esc(x)}</span>`).join('')}${u.hizmet_sayisi > 3 ? `<span class="etiket soluk">+${u.hizmet_sayisi - 3}</span>` : ''}</div>
        ${u.sertifikalar ? `<p class="teknoloji"><strong>Sertifikalar:</strong> ${NB.esc(u.sertifikalar)}</p>` : ''}
        <button type="button" class="dugme birincil tam" data-randevu-uzman="${u.uzman_id}">Bu Uzmandan Randevu Al ${NB.ikon('arrow', 16)}</button></div></article>`).join('')}</div>`
      : '<p class="bos-mesaj">Şu anda listelenecek aktif uzman bulunmamaktadır.</p>'}${NB.yasalUyari()}</div></section>`;
  return { baslik: 'Kadromuz', aciklama: 'Nova Beauty sertifikalı uzman estetisyen kadrosu: unvanlar, deneyim ve uzmanlık alanları.', html };
};

/* ================================================================ KAMPANYALAR (FR-04) */
NB.sayfalar.kampanyalar = async () => {
  const liste = await NB.api('/kampanyalar');
  const html = `<section class="bolum"><div class="kap"><header class="sayfa-ust"><span class="ust-etiket">Fırsatlar</span><h1>Kampanyalar ve Paketler</h1></header>
    ${liste.length ? `<div class="izgara uc">${liste.map((k) => `<article class="kart kampanya-kart"><div class="kart-ic">
      <span class="rozet vurgulu">${k.indirim_orani ? `%${NB.esc(k.indirim_orani)} İndirim` : `Paket: ${NB.tl(k.paket_tutari)}`}</span>
      <h3>${NB.esc(k.baslik)}</h3><p class="aciklama">${NB.esc(k.icerik_aciklamasi || '')}</p>
      <p class="meta">${NB.ikon('calendar', 15)} Son geçerlilik: ${NB.tarihTR(k.bitis_tarihi)}</p>
      <button type="button" class="dugme birincil tam" data-randevu-kampanya="${k.kampanya_id}">Kampanyadan Yararlan</button></div></article>`).join('')}</div>`
      : '<p class="bos-mesaj">Şu anda aktif kampanya bulunmamaktadır. Yeni fırsatlar için bizi takip edin.</p>'}</div></section>`;
  return { baslik: 'Kampanyalar', aciklama: 'Nova Beauty güncel kampanya ve paket fırsatları.', html, baglan: () => { NB.kampanyaListesi = liste; } };
};

/* ================================================================ GALERİ (FR-05, FR-25) */
NB.sayfalar.galeri = async (_, q) => {
  const sec = q.get('kategori') || '';
  const liste = await NB.api('/galeri' + (sec ? `?kategori=${encodeURIComponent(sec)}` : ''));
  const html = `<section class="bolum"><div class="kap"><header class="sayfa-ust"><span class="ust-etiket">Öncesi / Sonrası</span><h1>Uygulama Galerisi</h1></header>
    <nav class="cipler" aria-label="Galeri kategorileri"><a class="cip${sec ? '' : ' secili'}" href="/galeri" data-link>Tümü</a>
      ${NB.ayar.galeri_kategorileri.map((k) => `<a class="cip${k === sec ? ' secili' : ''}" href="/galeri?kategori=${encodeURIComponent(k)}" data-link>${NB.esc(k)}</a>`).join('')}</nav>
    ${liste.length ? `<div class="izgara uc">${liste.map(NB.karsilastir).join('')}</div>` : '<p class="bos-mesaj">Bu kategoride henüz yayınlanmış görsel bulunmamaktadır.</p>'}
    ${NB.yasalUyari()}</div></section>`;
  return { baslik: 'Galeri', aciklama: 'Nova Beauty öncesi ve sonrası uygulama galerisi.', html };
};

/* ================================================================ İLETİŞİM (FR-09, FR-15) */
NB.sayfalar.iletisim = async () => {
  const s = NB.ayar.salon;
  const html = `<section class="bolum"><div class="kap"><header class="sayfa-ust"><span class="ust-etiket">Bize Ulaşın</span><h1>İletişim</h1></header>
    <div class="iki-sutun"><div class="kart kart-ic iletisim-bilgi">
      <p>${NB.ikon('pin')} <span>${NB.esc(s.adres)}</span></p><p>${NB.ikon('phone')} <a href="tel:${NB.esc(s.telefon_link)}">${NB.esc(s.telefon)}</a></p>
      <p>${NB.ikon('clock')} <span>${NB.esc(s.calisma_saatleri)}</span></p>
      <div class="hero-dugme"><a class="dugme birincil" href="${NB.haritaGoogle()}" target="_blank" rel="noopener noreferrer">${NB.ikon('pin', 18)} Yol Tarifi Al (Google Haritalar)</a>
        <a class="dugme ikincil" href="${NB.haritaApple()}" target="_blank" rel="noopener noreferrer">Apple Haritalar</a>
        <a class="dugme ikincil" href="${NB.waLink()}" target="_blank" rel="noopener noreferrer">${NB.ikon('chat', 18)} WhatsApp'tan Yazın</a></div></div>
    <form class="kart kart-ic form" id="iletisim-formu" novalidate><h2>Bize Yazın</h2>
      <label>Ad Soyad<input name="ad_soyad" required autocomplete="name" maxlength="80"></label>
      <label>Telefon<input name="telefon" type="tel" required autocomplete="tel" placeholder="05XX XXX XX XX"></label>
      <label>Mesajınız<textarea name="mesaj" rows="4" required maxlength="1000"></textarea></label>
      <label class="onay"><input type="checkbox" name="kvkk_onay"> <span><a href="#" data-kvkk>KVKK Aydınlatma Metni</a>'ni okudum ve açık rıza veriyorum.</span></label>
      <button class="dugme birincil" type="submit">Gönder</button></form></div></div></section>`;
  return { baslik: 'İletişim', aciklama: 'Nova Beauty adres, telefon, çalışma saatleri ve yol tarifi.', html, baglan: (kok) => {
    const f = NB.$('#iletisim-formu', kok);
    f.addEventListener('submit', async (e) => {
      e.preventDefault();
      const v = NB.formVeri(f);
      if (!f.kvkk_onay.checked) return NB.hataGoster(f, 'Devam etmek için KVKK Aydınlatma Metnini onaylamalısınız.');   // istemci kontrolü; sunucu da kontrol eder
      NB.hataGoster(f, '');
      await NB.mesgul(NB.$('button[type=submit]', f), async () => {
        try { const r = await NB.api('/iletisim-formu', { metot: 'POST', govde: { ...v, kvkk_onay: true } }); NB.toast(r.mesaj, 'basari'); f.reset(); }
        catch (h) { NB.hataGoster(f, h.message); }
      });
    });
  } };
};
