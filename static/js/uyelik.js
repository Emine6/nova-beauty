'use strict';
/* =====================================================================
   uyelik.js — giriş/kayıt/şifre sıfırlama (FR-13), 4 adımlı randevu sihirbazı (FR-10),
   üye profili "Randevularım" (FR-14)
   ===================================================================== */

/* ================================================================ GİRİŞ / KAYIT PENCERESİ */
NB.girisSonrasi = (kullanici, donus) => {
  NB.kullanici = kullanici;
  NB.modal.kapat(true);
  NB.ustCiz();
  NB.toast(`Hoş geldiniz, ${kullanici.ad_soyad}`, 'basari');
  if (kullanici.rol === 'admin') return NB.git('/yonetim');          // personel kendi paneline gider
  if (kullanici.rol === 'uzman') return NB.git('/uzman-paneli');
  return NB.git(donus || (location.pathname === '/sifre-sifirla' ? '/' : location.pathname + location.search));
};

NB.girisModal = (donus = null, sekme = 'giris', bilgi = '', kimlik = '') => {
  const demo = NB.ayar.demo_hesaplar ? `<div class="demo"><p>Tek tıkla hızlı demo girişi <small>(yalnızca geliştirme modunda görünür)</small></p>
    <div class="demo-dugmeler">${NB.ayar.demo_hesaplar.map((d, i) => `<button type="button" class="demo-dugme" data-demo="${i}"><strong>${NB.esc(d.etiket)}</strong><small>${NB.esc(d.ad)}</small></button>`).join('')}</div></div>` : '';
  const sekmeler = (a) => `<div class="sekmeler" role="tablist"><button type="button" role="tab" class="${a === 'giris' ? 'aktif' : ''}" aria-selected="${a === 'giris'}" data-sekme="giris">Giriş Yap</button>
    <button type="button" role="tab" class="${a === 'kayit' ? 'aktif' : ''}" aria-selected="${a === 'kayit'}" data-sekme="kayit">Kayıt Ol</button></div>`;

  const govdeler = {
    giris: () => `${sekmeler('giris')}${bilgi ? `<p class="bilgi-kutu-basari" role="status">${NB.esc(bilgi)}</p>` : ''}
      <form id="giris-formu" class="form" novalidate>
        <label>E-posta Adresi veya Telefon<input name="kimlik" value="${NB.esc(kimlik)}" autocomplete="username" required></label>
        <label>Parola<input name="parola" type="password" autocomplete="current-password" required></label>
        <button type="submit" class="dugme birincil tam">Giriş Yap ${NB.ikon('arrow', 18)}</button>
        <p class="merkez"><button type="button" class="baglanti-dugme" data-sekme="sifre">Parolamı unuttum</button></p></form>${demo}`,
    kayit: () => `${sekmeler('kayit')}<form id="kayit-formu" class="form" novalidate>
        <label>Ad Soyad *<input name="ad_soyad" placeholder="Örn: Elif Demir" autocomplete="name" required maxlength="80"></label>
        <div class="iki-alan"><label>Telefon Numarası *<input name="telefon" type="tel" placeholder="05XX XXX XX XX" autocomplete="tel" required></label>
          <label>E-posta Adresi *<input name="eposta" type="email" placeholder="ornek@eposta.com" autocomplete="email" required></label></div>
        <label>Parola *<input name="parola" type="password" placeholder="En az 8 karakter" autocomplete="new-password" minlength="8" required></label>
        <label class="onay"><input type="checkbox" name="kvkk_onay"> <span><a href="#" data-kvkk>KVKK Aydınlatma Metni</a>'ni okudum ve açık rıza veriyorum.</span></label>
        <button type="submit" class="dugme birincil tam">Kaydı Tamamla ${NB.ikon('arrow', 18)}</button></form>`,
    sifre: () => `<form id="sifre-formu" class="form" novalidate><p>Kayıtlı e-posta adresinizi girin; parola sıfırlama bağlantısı gönderelim.</p>
        <label>E-posta Adresi<input name="eposta" type="email" autocomplete="email" required></label>
        <button type="submit" class="dugme birincil tam">Bağlantı Gönder</button>
        <p class="merkez"><button type="button" class="baglanti-dugme" data-sekme="giris">← Giriş ekranına dön</button></p></form>`,
  };
  const baslik = { giris: 'Oturum Açın', kayit: 'Üyelik Oluşturun', sifre: 'Parolamı Unuttum' };

  const p = NB.modal.ac('', { baslik: baslik[sekme] });
  const ciz = (s, b = '', k = '') => {
    bilgi = b; kimlik = k;
    NB.$('.modal-baslik', p).textContent = baslik[s];
    NB.$('.modal-ic', p).innerHTML = govdeler[s]();
    const ilk = NB.$('input', NB.$('.modal-ic', p)); ilk && ilk.focus();
  };
  ciz(sekme, bilgi, kimlik);

  p.addEventListener('click', async (e) => {
    const s = e.target.closest('[data-sekme]'), d = e.target.closest('[data-demo]');
    if (s) ciz(s.dataset.sekme);
    if (d) { const h = NB.ayar.demo_hesaplar[d.dataset.demo]; const f = NB.$('#giris-formu', p); f.kimlik.value = h.kimlik; f.parola.value = h.parola; f.requestSubmit(); }
  });
  p.addEventListener('submit', async (e) => {
    e.preventDefault();
    const f = e.target, v = NB.formVeri(f), dugme = NB.$('button[type=submit]', f);
    NB.hataGoster(f, '');
    try {
      if (f.id === 'giris-formu') {
        if (!v.kimlik.trim() || !v.parola) return NB.hataGoster(f, 'E-posta/telefon ve parola girin.');
        await NB.mesgul(dugme, async () => NB.girisSonrasi((await NB.api('/auth/giris', { metot: 'POST', govde: v })).kullanici, donus));
      } else if (f.id === 'kayit-formu') {
        if (!v.ad_soyad.trim() || !v.telefon.trim() || !v.eposta.trim() || !v.parola) return NB.hataGoster(f, 'Lütfen yıldızlı alanların tümünü doldurun.');
        if (v.parola.length < 8) return NB.hataGoster(f, 'Parola en az 8 karakter olmalıdır.');
        if (!f.kvkk_onay.checked) return NB.hataGoster(f, 'Devam etmek için KVKK Aydınlatma Metnini onaylamalısınız.');
        await NB.mesgul(dugme, async () => {
          const r = await NB.api('/auth/kayit', { metot: 'POST', govde: { ...v, kvkk_onay: true } });
          ciz('giris', r.mesaj, v.eposta);            // US-01: kayıttan sonra giriş ekranına yönlendir
        });
      } else if (f.id === 'sifre-formu') {
        await NB.mesgul(dugme, async () => { const r = await NB.api('/auth/sifre-sifirla-iste', { metot: 'POST', govde: v }); ciz('giris', r.mesaj); });
      }
    } catch (h) { NB.hataGoster(f, h.message); }
  });
};

NB.sayfalar.sifreSifirla = async (_, q) => {
  const token = q.get('token') || '';
  return { baslik: 'Parola Sıfırla', html: `<section class="bolum dar"><form id="sifirla" class="kart kart-ic form"><h1>Yeni Parola Belirleyin</h1>
    <label>Yeni Parola<input name="yeni_parola" type="password" minlength="8" autocomplete="new-password" required></label>
    <button class="dugme birincil" type="submit">Parolayı Güncelle</button></form></section>`,
    baglan: (kok) => NB.$('#sifirla', kok).addEventListener('submit', async (e) => {
      e.preventDefault(); const f = e.target;
      await NB.mesgul(NB.$('button', f), async () => {
        try { const r = await NB.api('/auth/sifre-sifirla', { metot: 'POST', govde: { token, yeni_parola: f.yeni_parola.value } }); await NB.git('/', true); NB.girisModal(null, 'giris', r.mesaj); }
        catch (h) { NB.hataGoster(f, h.message); }
      });
    }) };
};

/* "giriş gerekli" ekranı (adrese doğrudan gelen ziyaretçi için) */
NB.girisGerekli = (yol, baslik) => ({ baslik, html: `<section class="bolum dar merkez"><h1>${NB.esc(baslik)}</h1><p>Bu sayfayı görmek için oturum açmalısınız.</p>
  <button type="button" class="dugme birincil" id="gg-giris">Giriş Yap / Kayıt Ol</button></section>`, baglan: () => { NB.$('#gg-giris').onclick = () => NB.girisModal(yol); NB.girisModal(yol); } });
NB.sadeceUye = (baslik) => ({ baslik, html: `<section class="bolum dar merkez"><h1>${NB.esc(baslik)}</h1><p>Bu bölüm yalnızca müşteri üyelerine açıktır. Personel hesabıyla panelinizi kullanabilirsiniz.</p>
  <a class="dugme birincil" href="${NB.kullanici && NB.kullanici.rol === 'admin' ? '/yonetim' : '/uzman-paneli'}" data-link>Panelime Git</a></section>` });

/* ================================================================ RANDEVU SİHİRBAZI (FR-10) */
NB.rvSifirla = (on = {}) => {
  NB.rv = { adim: 1, hizmetler: on.hizmetler || [], uzman: on.uzman ?? null, tarih: null, saat: null, saatUzman: null,
            kampanya: on.kampanya || null, kategori: on.kampanya && on.kampanya.paket_tutari ? NB.ayar.paket_kategorisi : '', not: '', kvkk: false, sonuc: null };
};

NB.sayfalar.randevu = async () => {
  if (!NB.kullanici) return NB.girisGerekli('/randevu', 'Randevu Oluştur');
  if (NB.kullanici.rol !== 'musteri') return NB.sadeceUye('Randevu Oluştur');
  await NB.hizmetleriYukle();
  if (!NB.rv) NB.rvSifirla();
  return { baslik: 'Randevu Oluştur', aciklama: 'Hizmet, uzman, tarih ve saat seçerek 4 adımda online randevu oluşturun.', odakYok: true,
    html: `<section class="bolum"><div class="kap"><header class="sayfa-ust"><span class="ust-etiket">7/24 Online Takvim</span><h1>Randevu Oluştur</h1></header>
      <ol class="adimlar" id="rv-adimlar" aria-label="Randevu adımları"></ol>
      <div class="rv-yerlesim"><div id="rv-icerik" class="kart kart-ic" aria-live="polite"></div><aside id="rv-ozet" class="kart kart-ic rv-ozet" aria-label="Randevu özeti"></aside></div></div></section>`,
    baglan: () => rvCiz() };
};

function rvHesap() {
  const rv = NB.rv;
  const h = rv.hizmetler.map((id) => NB.hizmetler.find((x) => x.hizmet_id === id)).filter(Boolean);
  const sure = h.reduce((t, x) => t + x.guncel_sure_dk, 0), liste = h.reduce((t, x) => t + x.guncel_fiyat, 0);
  let fiyat = liste, kampanyaNotu = '';
  const k = rv.kampanya;
  if (k && h.length) {      // bu hesap yalnızca EKRAN içindir; asıl fiyatı sunucu hesaplar
    if (k.indirim_orani) { fiyat = liste * (1 - k.indirim_orani / 100); kampanyaNotu = `${k.baslik} (%${k.indirim_orani} indirim)`; }
    else if (k.paket_tutari) {
      if (h.some((x) => x.kategori_adi === NB.ayar.paket_kategorisi)) { fiyat = k.paket_tutari; kampanyaNotu = `${k.baslik} (paket fiyatı)`; }
      else kampanyaNotu = `${k.baslik}: yalnızca paket hizmetleriyle geçerli`;
    }
  }
  return { h, sure, liste, fiyat: Math.round(fiyat * 100) / 100, kampanyaNotu };
}

function rvCiz() {
  const rv = NB.rv, kok = NB.$('#rv-icerik');
  if (!kok) return;
  NB.$('#rv-adimlar').innerHTML = ['Hizmet', 'Uzman', 'Tarih & Saat', 'Özet & Onay'].map((a, i) => {
    const n = i + 1, bitti = rv.adim > n && rv.adim < 5;
    return `<li class="${rv.adim === n ? 'aktif' : rv.adim > n ? 'bitti' : ''}" ${rv.adim === n ? 'aria-current="step"' : ''}>${bitti ? `<button type="button" data-adim="${n}">✓ ${n}. ${a}</button>` : `<span>${n}. ${a}</span>`}</li>`;
  }).join('');
  rvOzetCiz();
  [rvAdim1, rvAdim2, rvAdim3, rvAdim4, rvBasari][rv.adim - 1](kok);
  NB.$('#rv-adimlar').onclick = (e) => { const b = e.target.closest('[data-adim]'); if (b) { rv.adim = Number(b.dataset.adim); rvCiz(); } };
  const baslik = NB.$('h2', kok); if (baslik) { baslik.setAttribute('tabindex', '-1'); baslik.focus({ preventScroll: true }); }
}

function rvOzetCiz() {
  const rv = NB.rv, { h, sure, fiyat, liste, kampanyaNotu } = rvHesap();
  const uzmanAd = rv.uzman === null ? '—' : rv.uzman === 0 ? 'Fark Etmez (en uygun uzman)' : (rv.uzmanAd || '—');
  NB.$('#rv-ozet').innerHTML = `<h2>Randevu Özeti</h2><dl class="ozet-liste">
    <div><dt>Hizmet</dt><dd>${h.length ? h.map((x) => NB.esc(x.hizmet_adi)).join('<br>') : '—'}</dd></div>
    <div><dt>Uzman</dt><dd>${NB.esc(uzmanAd)}</dd></div>
    <div><dt>Zaman</dt><dd>${rv.tarih ? `${NB.tarihTR(rv.tarih)}${rv.saat ? ' • ' + rv.saat : ''}` : '—'}${sure ? ` (${sure} dk)` : ''}</dd></div>
    ${kampanyaNotu ? `<div><dt>Kampanya</dt><dd>${NB.esc(kampanyaNotu)}</dd></div>` : ''}</dl>
    <div class="toplam"><span>Toplam Tutar</span><strong>${h.length ? NB.tl(fiyat) : '—'}</strong></div>
    ${fiyat !== liste ? `<p class="soluk"><s>${NB.tl(liste)}</s> liste fiyatı</p>` : ''}<p class="soluk">Ödeme, işlem sonrası salonumuzda alınır.</p>`;
}

/* ---- adım 1: hizmet seçimi (tekli/çoklu) */
function rvAdim1(kok) {
  const rv = NB.rv, kats = NB.kategoriListesi();
  const liste = NB.hizmetler.filter((x) => !rv.kategori || x.kategori_adi === rv.kategori);
  kok.innerHTML = `<h2>Hizmet Seçimi</h2><p class="soluk">Birden fazla hizmet seçebilirsiniz; toplam süre ve tutar otomatik hesaplanır.</p>
    ${rv.kampanya ? `<div class="bilgi-kutu-basari">${NB.ikon('gift', 18)} <span><strong>${NB.esc(rv.kampanya.baslik)}</strong> kampanyası uygulanacak.</span> <button type="button" class="baglanti-dugme" id="rv-kamp-kaldir">Kaldır</button></div>` : ''}
    <div class="cipler" role="group" aria-label="Kategori filtresi"><button type="button" class="cip${rv.kategori ? '' : ' secili'}" data-kat="">Tümü</button>
      ${kats.map((k) => `<button type="button" class="cip${k === rv.kategori ? ' secili' : ''}" data-kat="${NB.esc(k)}" title="${NB.esc(k)}">${NB.esc(NB.katKisa(k))}</button>`).join('')}</div>
    <div class="secim-izgara">${liste.map((x) => `<label class="secim-kart"><input type="checkbox" value="${x.hizmet_id}" ${rv.hizmetler.includes(x.hizmet_id) ? 'checked' : ''}>
      <span class="secim-ic"><strong>${NB.esc(x.hizmet_adi)}</strong><small>${x.guncel_sure_dk} dk • ${NB.tl(x.guncel_fiyat)}</small></span></label>`).join('')}</div>
    <div class="eylem-satiri"><button type="button" class="dugme birincil" id="rv-ileri" ${rv.hizmetler.length ? '' : 'disabled'}>Devam Et ${NB.ikon('arrow', 18)}</button></div>`;
  kok.onchange = (e) => {
    if (!e.target.matches('input[type=checkbox]')) return;
    const id = Number(e.target.value);
    rv.hizmetler = e.target.checked ? [...rv.hizmetler, id] : rv.hizmetler.filter((x) => x !== id);
    rv.uzman = null; rv.uzmanAd = null; rv.tarih = null; rv.saat = null;           // hizmet değişince sonraki adımlar sıfırlanır
    NB.$('#rv-ileri').disabled = !rv.hizmetler.length; rvOzetCiz();
  };
  kok.onclick = (e) => {
    const k = e.target.closest('[data-kat]');
    if (k) { rv.kategori = k.dataset.kat; rvAdim1(kok); return; }
    if (e.target.closest('#rv-kamp-kaldir')) { rv.kampanya = null; rvCiz(); return; }
    if (e.target.closest('#rv-ileri') && rv.hizmetler.length) { rv.adim = 2; rvCiz(); }
  };
}

/* ---- adım 2: uzman seçimi ("Fark Etmez" dahil) */
async function rvAdim2(kok) {
  const rv = NB.rv;
  kok.innerHTML = '<h2>Uzman Seçimi</h2><p class="soluk"><span class="donen"></span> Uzmanlar yükleniyor…</p>';
  let uzmanlar;
  try { uzmanlar = await NB.api(`/uzmanlar?hizmetler=${rv.hizmetler.join(',')}`); }
  catch (h) { kok.innerHTML = `<h2>Uzman Seçimi</h2><p class="form-hata">${NB.esc(h.message)}</p>`; return; }
  if (rv.uzman > 0 && !uzmanlar.some((u) => u.uzman_id === rv.uzman)) {      // kadro sayfasından seçilen uzman bu hizmeti vermiyorsa
    NB.toast('Seçtiğiniz uzman bu hizmetleri sunmuyor; lütfen listeden seçin.', 'bilgi'); rv.uzman = null;
  }
  if (rv.uzman > 0) rv.uzmanAd = uzmanlar.find((u) => u.uzman_id === rv.uzman).ad_soyad;
  rvOzetCiz();
  kok.innerHTML = `<h2>Uzman Seçimi</h2><p class="soluk">Seçtiğiniz hizmetlerin tümünü uygulayabilen uzmanlar listelenir.</p>
    ${uzmanlar.length ? `<div class="secim-liste" role="radiogroup" aria-label="Uzman">
      <label class="secim-kart"><input type="radio" name="uzman" value="0" ${rv.uzman === 0 ? 'checked' : ''}><span class="secim-ic"><strong>★ Fark Etmez (En Uygun Uzman)</strong><small>Seçtiğiniz saatte müsait olan uzmanı sistem atar.</small></span></label>
      ${uzmanlar.map((u) => `<label class="secim-kart"><input type="radio" name="uzman" value="${u.uzman_id}" data-ad="${NB.esc(u.ad_soyad)}" ${rv.uzman === u.uzman_id ? 'checked' : ''}>
        <span class="secim-ic"><strong>${NB.esc(u.ad_soyad)} <small>(${u.deneyim_yili} yıl deneyim)</small></strong><small>${NB.esc(u.unvan)}</small>
        <span class="etiketler">${u.uzmanlik.map((x) => `<span class="etiket">${NB.esc(x)}</span>`).join('')}</span></span></label>`).join('')}</div>`
      : '<p class="bos-mesaj">Seçtiğiniz hizmetlerin tümünü uygulayabilen bir uzman bulunamadı. Lütfen hizmet seçiminizi değiştirin.</p>'}
    <div class="eylem-satiri"><button type="button" class="dugme ikincil" id="rv-geri">← Geri</button>
      <button type="button" class="dugme birincil" id="rv-ileri" ${rv.uzman === null ? 'disabled' : ''}>Devam Et ${NB.ikon('arrow', 18)}</button></div>`;
  kok.onchange = (e) => {
    if (!e.target.matches('input[type=radio]')) return;
    rv.uzman = Number(e.target.value); rv.uzmanAd = e.target.dataset.ad || null; rv.tarih = null; rv.saat = null;
    NB.$('#rv-ileri').disabled = false; rvOzetCiz();
  };
  kok.onclick = (e) => {
    if (e.target.closest('#rv-geri')) { rv.adim = 1; rvCiz(); }
    else if (e.target.closest('#rv-ileri') && rv.uzman !== null) { rv.adim = 3; rvCiz(); }
  };
}

/* ---- adım 3: tarih ve saat */
function rvAdim3(kok) {
  const rv = NB.rv, ids = rv.hizmetler.join(','), u = rv.uzman || 0;
  kok.innerHTML = `<h2>Tarih & Müsait Saat Seçimi</h2><p class="soluk">Seçtiğiniz hizmetlerin toplam süresini kesintisiz karşılayan saatler gösterilir.</p>
    <div id="rv-takvim"></div><div class="eylem-satiri"><button type="button" class="dugme ikincil" id="rv-geri">← Geri</button>
    <button type="button" class="dugme birincil" id="rv-ileri" ${rv.saat ? '' : 'disabled'}>Devam Et ${NB.ikon('arrow', 18)}</button></div>`;
  NB.takvim(NB.$('#rv-takvim', kok), {
    gunlerGetir: (ay) => NB.api(`/musaitlik/gunler?hizmet=${ids}&uzman=${u}&ay=${ay}`),
    saatlerGetir: (t) => NB.api(`/musaitlik?hizmet=${ids}&uzman=${u}&tarih=${t}`),
    secili: rv.tarih, seciliSaat: rv.saat,
    onSec: ({ tarih, saat, uzman_id }) => { rv.tarih = tarih; rv.saat = saat; rv.saatUzman = uzman_id || null; NB.$('#rv-ileri').disabled = !saat; rvOzetCiz(); },
  });
  kok.addEventListener('click', (e) => {
    if (e.target.closest('#rv-geri')) { rv.adim = 2; rvCiz(); }
    else if (e.target.closest('#rv-ileri') && rv.saat) { rv.adim = 4; rvCiz(); }
  });
}

/* ---- adım 4: özet, not, KVKK ve onay */
function rvAdim4(kok) {
  const rv = NB.rv, k = NB.kullanici, { sure } = rvHesap();
  kok.innerHTML = `<h2>Özet & Onay</h2><form id="rv-form" class="form" novalidate>
    <dl class="ozet-liste iki"><div><dt>Ad Soyad</dt><dd>${NB.esc(k.ad_soyad)}</dd></div><div><dt>Telefon</dt><dd>${NB.esc(k.telefon)}</dd></div>
      <div><dt>E-posta</dt><dd>${NB.esc(k.eposta)}</dd></div><div><dt>Süre</dt><dd>${sure} dk</dd></div></dl>
    <p class="soluk">İletişim bilgileriniz üyelik profilinizden otomatik getirildi.</p>
    <label>Özel Cilt / Alerji Notu (isteğe bağlı)<textarea name="not" rows="3" maxlength="1000" placeholder="Varsa alerji veya özel cilt durumunuzu yazın.">${NB.esc(rv.not)}</textarea></label>
    <p class="uyari-kutu">${NB.ikon('shield', 16)} Bu alana yazdığınız cilt/sağlık bilgileri yalnızca hizmetin güvenli sunulması amacıyla ilgili uzmanla paylaşılır.</p>
    <label class="onay"><input type="checkbox" name="kvkk" ${rv.kvkk ? 'checked' : ''}> <span><a href="#" data-kvkk>KVKK Aydınlatma Metni</a>'ni okudum ve açık rıza veriyorum.</span></label>
    <div class="eylem-satiri"><button type="button" class="dugme ikincil" id="rv-geri">← Geri</button>
      <button type="submit" class="dugme birincil" id="rv-onay">Randevuyu Onayla ✓</button></div></form>`;
  const f = NB.$('#rv-form', kok);
  f.not.oninput = () => (rv.not = f.not.value);
  f.kvkk.onchange = () => (rv.kvkk = f.kvkk.checked);
  NB.$('#rv-geri', kok).onclick = () => { rv.adim = 3; rvCiz(); };
  f.onsubmit = async (e) => {
    e.preventDefault();
    if (!f.kvkk.checked) return NB.hataGoster(f, 'Randevu oluşturmak için KVKK Aydınlatma Metnini onaylamalısınız.');
    NB.hataGoster(f, '');
    await NB.mesgul(NB.$('#rv-onay', f), async () => {
      try {
        const r = await NB.api('/randevular', { metot: 'POST', govde: { hizmet_idleri: rv.hizmetler, uzman_id: rv.uzman || 0, tarih: rv.tarih, saat: rv.saat,
          musteri_notu: rv.not, kampanya_id: rv.kampanya ? rv.kampanya.kampanya_id : null, kvkk_onay: true } });
        rv.sonuc = r.randevu; rv.mesaj = r.mesaj; rv.adim = 5; rvCiz();
      } catch (h) {
        if (h.kod === 409) {           // saat az önce başkası tarafından alındı -> saat seçimine geri dön, güncel saatleri yükle
          NB.toast(h.message, 'hata'); rv.saat = null; rv.adim = 3; rvCiz();
        } else if (h.kod === 401) { NB.girisModal('/randevu', 'giris', 'Oturum süreniz doldu. Lütfen tekrar giriş yapın.'); }
        else NB.hataGoster(f, h.message);
      }
    });
  };
}

/* ---- başarı ekranı (FR-12) */
function rvBasari(kok) {
  const r = NB.rv.sonuc;
  kok.innerHTML = `<div class="basari"><span class="basari-ikon">${NB.ikon('check', 34)}</span><h2>${NB.esc(NB.rv.mesaj || 'Randevunuz Başarıyla Oluşturuldu ve Onaylandı')}</h2>
    <p class="referans">Referans Kodu: <strong>${NB.esc(r.referans_kodu)}</strong></p>
    <dl class="ozet-liste iki"><div><dt>Hizmet</dt><dd>${NB.esc(r.hizmet_adlari)}</dd></div><div><dt>Uzman</dt><dd>${NB.esc(r.uzman_ad)}</dd></div>
      <div><dt>Tarih</dt><dd>${NB.esc(NB.tarihUzun(r.randevu_tarihi))}</dd></div><div><dt>Saat</dt><dd>${NB.esc(r.baslangic_saati)} – ${NB.esc(r.bitis_saati)}</dd></div>
      <div><dt>Tutar</dt><dd>${NB.tl(r.uygulanan_fiyat)}</dd></div><div><dt>Durum</dt><dd>${NB.durumRozet(r.durum)}</dd></div></dl>
    <p class="soluk">Randevu bilgilerinizi içeren onay mesajı telefonunuza gönderilir.</p>
    <div class="eylem-satiri merkez"><a class="dugme birincil" href="/randevularim" data-link>Randevularım</a><a class="dugme ikincil" href="/" data-link>Ana Sayfa</a></div></div>`;
  NB.$('#rv-ozet').hidden = true;
  NB.rv = null;
}

/* ================================================================ RANDEVULARIM (FR-14) */
NB.sayfalar.randevularim = async () => {
  if (!NB.kullanici) return NB.girisGerekli('/randevularim', 'Randevularım');
  if (NB.kullanici.rol !== 'musteri') return NB.sadeceUye('Randevularım');
  const liste = await NB.api('/randevularim'), k = NB.kullanici;
  const aktif = liste.filter((r) => !r.gecmis_mi).length;
  const kart = (r) => `<article class="kart kart-ic randevu-kart" data-id="${r.randevu_id}"><div class="randevu-ust"><span class="referans-kodu">${NB.esc(r.referans_kodu)}</span>${NB.durumRozet(r.durum)}</div>
    <h3>${NB.esc(r.hizmet_adlari)}</h3>
    <p class="meta">${NB.ikon('calendar', 15)} ${NB.tarihTR(r.randevu_tarihi)} • ${NB.esc(r.baslangic_saati)} (${r.uygulanan_sure_dk} dk) &nbsp; ${NB.ikon('user', 15)} ${NB.esc(r.uzman_ad)} &nbsp; <strong>${NB.tl(r.uygulanan_fiyat)}</strong></p>
    ${r.musteri_notu ? `<p class="soluk">Notunuz: ${NB.esc(r.musteri_notu)}</p>` : ''}
    ${r.degistirilebilir ? `<div class="eylem-satiri sag"><button type="button" class="dugme ikincil kucuk" data-ertele="${r.randevu_id}">Ertele</button><button type="button" class="dugme tehlike kucuk" data-iptal="${r.randevu_id}">İptal Et</button></div>`
      : (!r.gecmis_mi ? `<p class="uyari-kutu">${NB.ayar.iptal_esigi_saat} saatten az kaldığı için online iptal/erteleme yapılamaz. Lütfen salonumuzu arayın: <a href="tel:${NB.esc(NB.telefonLink())}">${NB.esc(r.salon_telefonu)}</a></p>` : '')}</article>`;
  const html = `<section class="bolum"><div class="kap dar-orta"><div class="profil kart kart-ic"><span class="avatar buyuk" aria-hidden="true">${NB.esc(NB.bas(k.ad_soyad))}</span>
    <div><span class="ust-etiket">Hoş geldiniz • Kayıtlı Üye Hesabı</span><h1>${NB.esc(k.ad_soyad)}</h1><p class="soluk">${NB.esc(k.telefon)} • ${aktif} aktif randevu • ${liste.length - aktif} geçmiş kayıt</p></div>
    <button type="button" class="dugme birincil" data-randevu>+ Yeni Randevu Oluştur</button></div>
    <div class="liste-dikey">${liste.length ? liste.map(kart).join('') : '<p class="bos-mesaj">Henüz oluşturulmuş bir randevunuz bulunmamaktadır.</p>'}</div></div></section>`;
  return { baslik: 'Randevularım', html, baglan: (kok) => {
    kok.addEventListener('click', async (e) => {
      const ip = e.target.closest('[data-iptal]'), er = e.target.closest('[data-ertele]');
      if (ip) {
        if (!(await NB.onayla('Randevuyu iptal et', 'Bu randevuyu iptal etmek istediğinize emin misiniz? Saat başkalarının kullanımına açılır.', 'Evet, İptal Et', 'Vazgeç'))) return;
        try { const r = await NB.api(`/randevular/${ip.dataset.iptal}/iptal`, { metot: 'POST' }); NB.toast(r.mesaj, 'basari'); } catch (h) { NB.toast(h.message, 'hata'); }
        NB.cizSayfa();
      }
      if (er) NB.ertelemeAc(liste.find((x) => x.randevu_id === Number(er.dataset.ertele)), () => NB.cizSayfa());
    });
  } };
};

/* erteleme penceresi (üye ve yönetici ortak kullanır) — randevunun KAYITLI süresine göre müsaitlik gösterir */
NB.ertelemeAc = (r, bitti, admin = false) => {
  const p = NB.modal.ac(`<p>Mevcut randevu: <strong>${NB.tarihTR(r.randevu_tarihi)} ${NB.esc(r.baslangic_saati)}</strong> • ${NB.esc(r.uzman_ad)} (${r.uygulanan_sure_dk} dk)</p>
    <div id="ert-takvim"></div><div class="eylem-satiri"><button type="button" class="dugme ikincil" data-modal-kapat>Vazgeç</button><button type="button" class="dugme birincil" id="ert-onay" disabled>Ertelemeyi Onayla</button></div>`, { baslik: 'Randevuyu Ertele', genis: true });
  let secim = null;
  const on = admin ? `/randevular/${r.randevu_id}` : `/randevular/${r.randevu_id}`;
  NB.takvim(NB.$('#ert-takvim', p), {
    gunlerGetir: (ay) => NB.api(`${on}/musaitlik/gunler?ay=${ay}`), saatlerGetir: (t) => NB.api(`${on}/musaitlik?tarih=${t}`),
    onSec: ({ tarih, saat }) => { secim = saat ? { tarih, saat } : null; NB.$('#ert-onay', p).disabled = !secim; },
  });
  NB.$('#ert-onay', p).onclick = async () => {
    try {
      const yol = admin ? `/admin/randevular/${r.randevu_id}/ertele` : `/randevular/${r.randevu_id}/ertele`;
      await NB.api(yol, { metot: 'POST', govde: secim }); NB.modal.kapat(true); NB.toast('Randevu ertelendi.', 'basari'); bitti();
    } catch (h) { NB.toast(h.message, 'hata'); }
  };
};
