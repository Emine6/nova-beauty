'use strict';
/* =====================================================================
   ana.js — uygulamanın başlangıç noktası: üst menü, alt bilgi, WhatsApp/Ara düğmeleri,
   "Randevu Al" tıklamaları ve ilk sayfanın çizilmesi.
   ===================================================================== */

/* ---- randevu akışını başlat. Ziyaretçi önce giriş yapar (FR-10: randevu için üyelik şart). */
NB.randevuBaslat = (on = {}) => {
  if (NB.kullanici && NB.kullanici.rol !== 'musteri') {
    NB.toast('Personel hesabıyla randevu alınamaz. Telefonla gelen randevuları Yönetim Paneli’nden ekleyebilirsiniz.', 'bilgi');
    return;
  }
  NB.rvSifirla(on);
  if (!NB.kullanici) return NB.girisModal('/randevu', 'giris', 'Randevu almak için lütfen giriş yapın veya hızlıca üye olun.');
  NB.git('/randevu');
};

/* ---- üst menü */
NB.ustCiz = () => {
  const k = NB.kullanici, yol = location.pathname;
  const menu = [['/', 'Ana Sayfa'], ['/hizmetler', 'Hizmetler'], ['/kadromuz', 'Kadromuz'], ['/kampanyalar', 'Kampanyalar'], ['/galeri', 'Galeri'], ['/iletisim', 'İletişim']];
  const aktif = (y) => (y === '/' ? yol === '/' : yol.startsWith(y));
  const kats = (NB.ayar && NB.ayar.kategoriler) || [];
  const hesap = !k ? `<button type="button" class="dugme ikincil kucuk" id="btn-giris">Giriş Yap</button><button type="button" class="dugme birincil kucuk" id="btn-kayit">Üye Ol</button>`
    : `<span class="kullanici-ad">${NB.ikon('user', 16)} ${NB.esc(k.ad_soyad)}</span>
       ${k.rol === 'musteri' ? '<a class="dugme ikincil kucuk" href="/randevularim" data-link>Randevularım</a>' : ''}
       ${k.rol === 'uzman' ? '<a class="dugme ikincil kucuk" href="/uzman-paneli" data-link>Seans Programım</a>' : ''}
       ${k.rol === 'admin' ? '<a class="dugme ikincil kucuk" href="/yonetim" data-link>Yönetim Paneli</a>' : ''}
       <button type="button" class="dugme ikincil kucuk" id="btn-cikis">Çıkış</button>`;
  NB.$('#ust').innerHTML = `<div class="kap ust-ic">
    <a class="logo" href="/" data-link aria-label="Nova Beauty ana sayfa"><span class="logo-isaret">N</span><span class="logo-yazi">Nova <em>Beauty</em></span></a>
    <button type="button" class="hamburger" id="hamburger" aria-label="Menüyü aç" aria-expanded="false" aria-controls="ana-menu">${NB.ikon('menu', 24)}</button>
    <nav class="ana-menu" id="ana-menu" aria-label="Ana menü">
      <ul>${menu.map(([y, e]) => `<li${y === '/hizmetler' ? ' class="alt-menulu"' : ''}><a href="${y}" data-link ${aktif(y) ? 'aria-current="page"' : ''}>${e}</a>
        ${y === '/hizmetler' && kats.length ? `<ul class="acilir" aria-label="Hizmet kategorileri">${kats.map((c) => `<li><a href="/hizmetler?kategori=${encodeURIComponent(c)}" data-link>${NB.esc(c)}</a></li>`).join('')}</ul>` : ''}</li>`).join('')}</ul>
      <div class="hesap">${hesap}</div></nav></div>`;
  const hb = NB.$('#hamburger'), mn = NB.$('#ana-menu');
  hb.onclick = () => { const a = mn.classList.toggle('acik'); hb.setAttribute('aria-expanded', a); hb.setAttribute('aria-label', a ? 'Menüyü kapat' : 'Menüyü aç'); };
  mn.addEventListener('click', (e) => { if (e.target.closest('a[data-link]')) { mn.classList.remove('acik'); hb.setAttribute('aria-expanded', 'false'); } });
  const g = NB.$('#btn-giris'), u = NB.$('#btn-kayit'), c = NB.$('#btn-cikis');
  if (g) g.onclick = () => NB.girisModal();
  if (u) u.onclick = () => NB.girisModal(null, 'kayit');
  if (c) c.onclick = async () => {
    try { await NB.api('/auth/cikis', { metot: 'POST' }); } catch (_) { /* oturum zaten bitmiş olabilir */ }
    NB.kullanici = null; NB.rv = null; NB.ustCiz(); NB.toast('Çıkış yapıldı.', 'bilgi');
    if (['/randevularim', '/randevu', '/yonetim', '/uzman-paneli'].includes(location.pathname)) NB.git('/');
  };
  // personel için sabit "Randevu Al" çubuğu gerekmez
  const cubuk = NB.$('#hizli-cubuk');
  if (cubuk) cubuk.hidden = !!(k && k.rol !== 'musteri');
};

/* ---- alt bilgi, yüzen WhatsApp, mobil hızlı çubuk */
NB.altCiz = () => {
  const s = NB.ayar.salon;
  NB.$('#alt').innerHTML = `<div class="kap alt-ic"><div><strong class="alt-logo">${NB.esc(s.kisa_ad)}</strong><p>${NB.esc(s.ad)}</p>${NB.yasalUyari()}</div>
    <div><h2 class="alt-baslik">İletişim</h2><address><p>${NB.ikon('pin', 16)} ${NB.esc(s.adres)}</p><p>${NB.ikon('phone', 16)} <a href="tel:${NB.esc(s.telefon_link)}">${NB.esc(s.telefon)}</a></p>
      <p>${NB.ikon('clock', 16)} ${NB.esc(s.calisma_saatleri)}</p></address></div>
    <div><h2 class="alt-baslik">Hızlı Erişim</h2><ul class="alt-liste"><li><a href="/hizmetler" data-link>Hizmetlerimiz</a></li><li><a href="/kampanyalar" data-link>Kampanyalar</a></li>
      <li><a href="/galeri" data-link>Öncesi / Sonrası</a></li><li><a href="/iletisim" data-link>İletişim</a></li></ul>
      <p class="yol-tarifi"><a href="${NB.haritaGoogle()}" target="_blank" rel="noopener">Yol Tarifi (Google Haritalar)</a> • <a href="${NB.haritaApple()}" target="_blank" rel="noopener">Apple Haritalar</a></p>
      <p><a href="${NB.waLink()}" target="_blank" rel="noopener">WhatsApp ile yazın</a></p></div></div>
    <p class="alt-telif kap">© ${new Date().getFullYear()} ${NB.esc(s.ad)}. Tüm hakları saklıdır.</p>`;
  NB.$('#wa-yuzen').innerHTML = `<a class="wa-yuzen" href="${NB.waLink()}" target="_blank" rel="noopener" aria-label="WhatsApp ile iletişime geç">${NB.ikon('chat', 26)}</a>`;
  NB.$('#hizli-cubuk').innerHTML = `<button type="button" class="hc-randevu" data-randevu>${NB.ikon('calendar', 20)} Randevu Al</button>
    <a href="${NB.waLink()}" target="_blank" rel="noopener">${NB.ikon('chat', 20)} WhatsApp</a><a href="tel:${NB.esc(s.telefon_link)}">${NB.ikon('phone', 20)} Ara</a>`;
};

/* ---- tek bir tıklama dinleyicisi tüm "Randevu Al" düğmelerini yönetir (sayfa değişse de çalışır) */
document.addEventListener('click', async (e) => {
  const t = e.target.closest('[data-randevu],[data-randevu-hizmet],[data-randevu-uzman],[data-randevu-kampanya]');
  if (!t) return;
  e.preventDefault();
  try {
    if (t.hasAttribute('data-randevu-hizmet')) NB.randevuBaslat({ hizmetler: [Number(t.dataset.randevuHizmet)] });
    else if (t.hasAttribute('data-randevu-uzman')) NB.randevuBaslat({ uzman: Number(t.dataset.randevuUzman) });
    else if (t.hasAttribute('data-randevu-kampanya')) {
      const liste = await NB.api('/kampanyalar');
      const k = liste.find((x) => x.kampanya_id === Number(t.dataset.randevuKampanya));
      if (!k) return NB.toast('Bu kampanya artık geçerli değil.', 'hata');
      NB.randevuBaslat({ kampanya: k });
    } else NB.randevuBaslat();
  } catch (x) { NB.toast(x.message, 'hata'); }
});

/* ---- başlat */
(async function baslat() {
  try {
    const [ayar, ben] = await Promise.all([NB.api('/ayarlar'), NB.api('/auth/ben').catch(() => null)]);
    NB.ayar = ayar; NB.kullanici = ben && ben.kullanici ? ben.kullanici : null;
    await NB.hizmetleriYukle().catch(() => {});
    NB.ustCiz(); NB.altCiz();
    await NB.cizSayfa();
  } catch (x) {
    NB.$('#icerik').innerHTML = `<section class="bolum dar merkez"><h1>Site şu anda açılamıyor</h1><p>${NB.esc(x.message)}</p><button class="dugme birincil" data-yeniden-yukle>Yeniden Dene</button></section>`;
  }
})();
