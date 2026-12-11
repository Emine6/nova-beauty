'use strict';
/* =====================================================================
   yardimci.js — her sayfanın kullandığı ortak araçlar:
   güvenli HTML (esc), API çağrısı, bildirim (toast), pencere (modal),
   simgeler ve sayfa yönlendirici (router).
   ===================================================================== */
const NB = window.NB = { kullanici: null, ayar: null, hizmetler: [], sayfalar: {}, rv: null, cizSayisi: 0 };

/* ---- KRİTİK GÜVENLİK: Kullanıcıdan gelen her metin ekrana yazılmadan önce esc() ile geçer.
   Aksi halde biri adına <script> yazıp başkalarının ekranında kod çalıştırabilir (XSS). */
NB.esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
NB.$ = (s, k = document) => k.querySelector(s);
NB.$$ = (s, k = document) => [...k.querySelectorAll(s)];

/* ---- biçimlendirme */
NB.tl = (n) => new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY', maximumFractionDigits: n % 1 ? 2 : 0 }).format(n);
NB.gunAdlari = ['Pazar', 'Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi'];
NB.aylar = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık'];
NB.tarihTR = (iso) => { const [y, m, d] = iso.split('-'); return `${d}.${m}.${y}`; };
NB.tarihUzun = (iso) => { const d = new Date(iso + 'T12:00:00'); return `${d.getDate()} ${NB.aylar[d.getMonth()]} ${d.getFullYear()}, ${NB.gunAdlari[d.getDay()]}`; };
NB.isoTarih = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
NB.gunEkle = (iso, n) => { const d = new Date(iso + 'T12:00:00'); d.setDate(d.getDate() + n); return NB.isoTarih(d); };
NB.bugun = () => (NB.ayar && NB.ayar.bugun) || NB.isoTarih(new Date());   // "bugün"ü sunucu söyler (Türkiye saati)
NB.durumEtiket = { Onaylandi: 'Onaylandı', HatirlatmaGonderildi: 'Hatırlatma Gönderildi', Islemde: 'İşlemde', Tamamlandi: 'Tamamlandı', IptalEdildi: 'İptal Edildi', Gelmedi: 'Gelmedi' };
NB.durumRozet = (d) => `<span class="rozet durum-${NB.esc(d)}">${NB.esc(NB.durumEtiket[d] || d)}</span>`;

/* ---- API: tüm sunucu çağrıları buradan geçer.
   X-Nova başlığı sunucudaki CSRF korumasının gerektirdiği özel başlıktır. */
NB.api = async (yol, { metot = 'GET', govde, form } = {}) => {
  const secenek = { method: metot, credentials: 'same-origin', headers: { 'X-Nova': '1' } };
  if (govde !== undefined) { secenek.headers['Content-Type'] = 'application/json'; secenek.body = JSON.stringify(govde); }
  if (form) secenek.body = form;
  let yanit;
  try { yanit = await fetch('/api' + yol, secenek); }
  catch { throw Object.assign(new Error('Sunucuya ulaşılamadı. İnternet bağlantınızı kontrol edin.'), { kod: 0 }); }
  let veri = {};
  try { veri = await yanit.json(); } catch { /* gövde boş olabilir */ }
  if (!yanit.ok) {
    if (yanit.status === 401 && veri.oturum_gerekli && NB.kullanici) { NB.kullanici = null; NB.ustCiz(); }   // oturum süresi doldu
    throw Object.assign(new Error(veri.hata || 'Beklenmeyen bir hata oluştu.'), { kod: yanit.status, veri });
  }
  return veri;
};

/* ---- simgeler (satır içi SVG) */
NB.ikonYollari = {
  x: '<path d="M6 6l12 12M18 6L6 18"/>', check: '<path d="M5 13l4 4L19 7"/>', arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>', chevron: '<path d="M6 9l6 6 6-6"/>',
  phone: '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 005 5L15 13l5 2v4a2 2 0 01-2 2A16 16 0 013 6a2 2 0 012-2z"/>',
  chat: '<path d="M4 5h16v11H9l-5 4z"/>', pin: '<path d="M12 21s-7-6.2-7-11a7 7 0 0114 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>', calendar: '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/>', info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
  sparkle: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>', drop: '<path d="M12 3s6 6.5 6 11a6 6 0 01-12 0c0-4.5 6-11 6-11z"/>',
  wave: '<path d="M3 9c3-4 6-4 9 0s6 4 9 0M3 15c3-4 6-4 9 0s6 4 9 0"/>', eye: '<path d="M2 12s4-6 10-6 10 6 10 6-4 6-10 6S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  hand: '<path d="M8 12V6a1.5 1.5 0 013 0v5V4.5a1.5 1.5 0 013 0V11V6a1.5 1.5 0 013 0v8a7 7 0 01-7 7c-3 0-4.5-1.5-6-4l-2-3a1.5 1.5 0 012.5-1.5z"/>',
  gift: '<rect x="4" y="9" width="16" height="11" rx="1.5"/><path d="M12 9v11M3 9h18M12 9c-3 0-5-4-2-4s2 4 2 4zm0 0c3 0 5-4 2-4s-2 4-2 4z"/>',
  shield: '<path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z"/>', star: '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
};
NB.ikon = (ad, boyut = 20) => `<svg class="ikon" width="${boyut}" height="${boyut}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${NB.ikonYollari[ad] || ''}</svg>`;
NB.katIkon = ['sparkle', 'drop', 'wave', 'eye', 'hand', 'gift'];
NB.katIndeks = (kat) => { const i = ((NB.ayar && NB.ayar.kategoriler) || []).indexOf(kat); return i >= 0 ? i : 5; };

/* ---- bildirim (toast) */
NB.toast = (mesaj, tur = 'bilgi') => {
  const kok = NB.$('#toast-kok');
  const e = document.createElement('div');
  e.className = `toast toast-${tur}`;
  e.textContent = mesaj;
  kok.appendChild(e);
  setTimeout(() => e.remove(), tur === 'hata' ? 7000 : 4500);
};

/* ---- pencere (modal): Esc ile kapanır, odak içeride kalır, kapanınca eski yere döner */
NB.modal = {
  onceki: null, onKapat: null,
  ac(html, { baslik = '', genis = false, onKapat = null } = {}) {
    this.kapat(true);
    this.onceki = document.activeElement;
    this.onKapat = onKapat;
    const kok = NB.$('#modal-kok');
    kok.innerHTML = `<div class="modal-ortu"><div class="modal${genis ? ' genis' : ''}" role="dialog" aria-modal="true" ${baslik ? 'aria-labelledby="modal-baslik"' : ''} tabindex="-1">
      <button type="button" class="modal-kapat" aria-label="Kapat">${NB.ikon('x')}</button>
      ${baslik ? `<h2 id="modal-baslik" class="modal-baslik">${NB.esc(baslik)}</h2>` : ''}<div class="modal-ic">${html}</div></div></div>`;
    document.body.classList.add('modal-acik');
    const pencere = NB.$('.modal', kok);
    pencere.focus();
    kok.onclick = (e) => { if (e.target.classList.contains('modal-ortu') || e.target.closest('.modal-kapat,[data-modal-kapat]')) this.kapat(); };
    return pencere;
  },
  kapat(sessiz = false) {
    const kok = NB.$('#modal-kok');
    if (!kok.innerHTML) return;
    kok.innerHTML = '';
    document.body.classList.remove('modal-acik');
    const cb = this.onKapat; this.onKapat = null;
    if (this.onceki && this.onceki.focus && !sessiz) this.onceki.focus();
    if (cb && !sessiz) cb();
  },
};
document.addEventListener('keydown', (e) => {
  const pencere = NB.$('#modal-kok .modal');
  if (!pencere) return;
  if (e.key === 'Escape') { NB.modal.kapat(); return; }
  if (e.key === 'Tab') {                       // odak tuzağı: Tab pencerenin dışına çıkmasın
    const o = NB.$$('a[href],button:not([disabled]),input:not([disabled]),select,textarea,summary,[tabindex]:not([tabindex="-1"])', pencere);
    if (!o.length) return;
    const ilk = o[0], son = o[o.length - 1];
    if (e.shiftKey && document.activeElement === ilk) { e.preventDefault(); son.focus(); }
    else if (!e.shiftKey && document.activeElement === son) { e.preventDefault(); ilk.focus(); }
  }
});

/* ---- onay penceresi (silme/iptal gibi geri dönüşü zor işlemler için) */
NB.onayla = (baslik, metin, evet = 'Onayla', vazgec = 'Vazgeç') => new Promise((coz) => {
  const p = NB.modal.ac(`<p>${NB.esc(metin)}</p><div class="eylem-satiri"><button class="dugme ikincil" data-modal-kapat>${NB.esc(vazgec)}</button><button class="dugme birincil" id="onay-evet">${NB.esc(evet)}</button></div>`, { baslik });
  let sonuc = false;
  NB.$('#onay-evet', p).onclick = () => { sonuc = true; NB.modal.kapat(true); coz(true); };
  NB.modal.onKapat = () => { if (!sonuc) coz(false); };
});

/* ---- sayfa yönlendirici: adres çubuğu /hizmetler gibi temiz kalır, sayfa yenilenmez */
NB.rotalar = [
  [/^\/$/, 'anasayfa'], [/^\/hizmetler(?:\/(\d+)(?:-[^/]*)?)?$/, 'hizmetler'], [/^\/kadromuz$/, 'kadro'],
  [/^\/kampanyalar$/, 'kampanyalar'], [/^\/galeri$/, 'galeri'], [/^\/iletisim$/, 'iletisim'],
  [/^\/randevu$/, 'randevu'], [/^\/randevularim$/, 'randevularim'], [/^\/uzman-paneli$/, 'uzmanPaneli'],
  [/^\/yonetim$/, 'yonetim'], [/^\/sifre-sifirla$/, 'sifreSifirla'],
];
NB.git = (yol, degistir = false) => {
  if (location.pathname + location.search !== yol) history[degistir ? 'replaceState' : 'pushState'](null, '', yol);
  return NB.cizSayfa();
};
NB.baslikAyarla = (baslik, aciklama) => {
  document.title = baslik ? `${baslik} | Nova Beauty` : 'Nova Beauty Güzellik & Estetik Merkezi | Online Randevu';
  const m = NB.$('meta[name="description"]');
  if (m && aciklama) m.setAttribute('content', aciklama);
};
NB.cizSayfa = async () => {
  const yol = location.pathname.replace(/\/+$/, '') || '/';
  const ana = NB.$('#icerik');
  const bu = ++NB.cizSayisi;
  NB.modal.kapat(true);
  let ad = null, arg = null;
  for (const [re, a] of NB.rotalar) { const m = yol.match(re); if (m) { ad = a; arg = m[1]; break; } }
  ana.innerHTML = '<div class="yukleniyor" role="status"><span class="donen"></span> Yükleniyor…</div>';
  let sayfa;
  try {
    sayfa = ad ? await NB.sayfalar[ad](arg, new URLSearchParams(location.search))
               : { baslik: 'Sayfa bulunamadı', html: '<section class="bolum dar merkez"><h1>Sayfa bulunamadı</h1><p>Aradığınız sayfa mevcut değil.</p><a class="dugme birincil" href="/" data-link>Ana Sayfa</a></section>' };
  } catch (h) {
    sayfa = { baslik: 'Hata', html: `<section class="bolum dar merkez"><h1>Bir sorun oluştu</h1><p>${NB.esc(h.message)}</p><button class="dugme birincil" data-yenile-sayfa>Tekrar Dene</button></section>` };
  }
  if (bu !== NB.cizSayisi) return;                  // kullanıcı bu arada başka sayfaya geçtiyse eskiyi çizme
  ana.innerHTML = sayfa.html;
  NB.baslikAyarla(sayfa.baslik, sayfa.aciklama);
  if (sayfa.baglan) sayfa.baglan(ana);
  window.scrollTo(0, 0);
  NB.ustCiz();
  if (!sayfa.odakYok) ana.focus({ preventScroll: true });
};
document.addEventListener('click', (e) => {
  const a = e.target.closest('a[data-link]');
  if (a && e.button === 0 && !e.metaKey && !e.ctrlKey && !e.shiftKey) { e.preventDefault(); NB.git(a.getAttribute('href')); }
});
window.addEventListener('popstate', () => NB.cizSayfa());
document.addEventListener('click', (e) => { if (e.target.closest('[data-yenile-sayfa]')) NB.cizSayfa(); if (e.target.closest('[data-yeniden-yukle]')) location.reload(); });

/* ---- ortak form yardımcıları */
NB.formVeri = (form) => Object.fromEntries(new FormData(form).entries());
NB.hataGoster = (kok, mesaj) => {
  let k = NB.$('.form-hata', kok);
  if (!k) { k = document.createElement('div'); k.className = 'form-hata'; k.setAttribute('role', 'alert'); kok.prepend(k); }
  k.textContent = mesaj; k.hidden = !mesaj;
  if (mesaj) k.scrollIntoView({ block: 'nearest' });
};
NB.mesgul = async (dugme, is) => {                  // butonu kilitleyip işi yapar (çift tıklamayı önler)
  const eski = dugme.innerHTML; dugme.disabled = true; dugme.setAttribute('aria-busy', 'true');
  try { return await is(); } finally { dugme.disabled = false; dugme.removeAttribute('aria-busy'); dugme.innerHTML = eski; }
};
NB.telefonLink = () => NB.ayar.salon.telefon_link;
NB.waLink = () => `https://wa.me/${NB.ayar.salon.whatsapp}?text=${encodeURIComponent(NB.ayar.whatsapp_mesaji)}`;
NB.haritaGoogle = () => `https://www.google.com/maps/dir/?api=1&destination=${NB.ayar.salon.enlem},${NB.ayar.salon.boylam}`;
NB.haritaApple = () => `https://maps.apple.com/?daddr=${NB.ayar.salon.enlem},${NB.ayar.salon.boylam}`;
NB.yasalUyari = () => `<p class="yasal">${NB.ikon('info', 16)} ${NB.esc(NB.ayar.yasal_uyari)}</p>`;

/* ---- takvim bileşeni: hem randevu sihirbazı hem erteleme penceresi kullanır.
   gunlerGetir(ay) -> {tarih: true/false}, saatlerGetir(tarih) -> [{saat, uzman_id}] */
NB.takvim = (kok, { gunlerGetir, saatlerGetir, secili = null, seciliSaat = null, onSec }) => {
  const bugun = NB.bugun();
  let ay = (secili || bugun).slice(0, 7), gunler = {}, slotlar = null, tarih = secili, saat = seciliSaat;
  const ayGez = (n) => { const d = new Date(ay + '-01T12:00:00'); d.setMonth(d.getMonth() + n); return NB.isoTarih(d).slice(0, 7); };
  const ilkAy = bugun.slice(0, 7), sonAy = ayGez(0) && (() => { const d = new Date(bugun + 'T12:00:00'); d.setMonth(d.getMonth() + 3); return NB.isoTarih(d).slice(0, 7); })();

  async function ciz() {
    const [y, m] = ay.split('-').map(Number);
    const ilk = new Date(y, m - 1, 1), gunSayisi = new Date(y, m, 0).getDate();
    const bosluk = (ilk.getDay() + 6) % 7;            // hafta Pazartesi'den başlar
    let hucre = '';
    for (let i = 0; i < bosluk; i++) hucre += '<span></span>';
    for (let g = 1; g <= gunSayisi; g++) {
      const iso = `${ay}-${String(g).padStart(2, '0')}`;
      const acik = gunler[iso] === true;
      hucre += `<button type="button" class="takvim-gun${iso === tarih ? ' secili' : ''}${iso === bugun ? ' bugun' : ''}" data-tarih="${iso}" ${acik ? '' : 'disabled'} aria-label="${NB.esc(NB.tarihUzun(iso))}${acik ? '' : ' (uygun değil)'}" ${iso === tarih ? 'aria-pressed="true"' : ''}>${g}</button>`;
    }
    kok.innerHTML = `<div class="takvim-ust"><button type="button" class="dugme ikincil kucuk" data-ay="-1" ${ay <= ilkAy ? 'disabled' : ''} aria-label="Önceki ay">‹</button>
      <strong aria-live="polite">${NB.aylar[m - 1]} ${y}</strong><button type="button" class="dugme ikincil kucuk" data-ay="1" ${ay >= sonAy ? 'disabled' : ''} aria-label="Sonraki ay">›</button></div>
      <div class="takvim-baslik" aria-hidden="true">${['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz'].map((x) => `<span>${x}</span>`).join('')}</div>
      <div class="takvim-izgara">${hucre}</div>
      <div class="takvim-ipucu">Pasif günler kapalı, geçmiş veya dolu günlerdir.</div>
      <div class="saatler" id="takvim-saatler" aria-live="polite">${slotlar === null ? (tarih ? '<span class="soluk">Saatler yükleniyor…</span>' : '<span class="soluk">Önce bir gün seçin.</span>') : slotHtml()}</div>`;
  }
  const slotHtml = () => !slotlar.length
    ? '<p class="bos-mesaj">Bu tarih için uygun saat dilimi bulunmamaktadır. Lütfen başka bir gün seçin.</p>'
    : `<div class="saat-izgara" role="group" aria-label="Müsait saatler">${slotlar.map((s) => `<button type="button" class="saat${s.saat === saat ? ' secili' : ''}" data-saat="${s.saat}" data-uzman="${s.uzman_id}" aria-pressed="${s.saat === saat}">${s.saat}</button>`).join('')}</div>
       <div class="lejant"><span><i class="nokta musait"></i> Müsait</span><span><i class="nokta secili"></i> Seçili</span></div>`;

  async function ayYukle() {
    try { gunler = (await gunlerGetir(ay)).gunler; } catch (h) { NB.toast(h.message, 'hata'); gunler = {}; }
    await ciz();
  }
  async function gunSec(t, koru = false) {
    tarih = t; slotlar = null;
    if (!koru) { saat = null; onSec && onSec({ tarih, saat: null }); }
    await ciz();
    try { slotlar = (await saatlerGetir(t)).slotlar; } catch (h) { NB.toast(h.message, 'hata'); slotlar = []; }
    await ciz();
  }
  kok.onclick = async (e) => {
    const a = e.target.closest('[data-ay]'), g = e.target.closest('[data-tarih]'), s = e.target.closest('[data-saat]');
    if (a) { ay = ayGez(Number(a.dataset.ay)); await ayYukle(); }
    else if (g) await gunSec(g.dataset.tarih);
    else if (s) { saat = s.dataset.saat; onSec({ tarih, saat, uzman_id: Number(s.dataset.uzman) }); await ciz(); NB.$(`[data-saat="${saat}"]`, kok)?.focus(); }
  };
  ayYukle().then(() => { if (secili) gunSec(secili, true); });
};
