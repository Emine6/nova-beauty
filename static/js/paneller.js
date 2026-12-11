'use strict';
/* =====================================================================
   paneller.js — uzman paneli (salt okunur, FR-16) ve salon yönetim paneli (FR-16 … FR-21)
   Yetki kontrolü SUNUCUDA yapılır; buradaki kontroller yalnızca doğru ekranı göstermek içindir.
   ===================================================================== */

const GUN_ADLARI_TR = { 1: 'Pazartesi', 2: 'Salı', 3: 'Çarşamba', 4: 'Perşembe', 5: 'Cuma', 6: 'Cumartesi', 7: 'Pazar' };
const alan = (etiket, ad, deger = '', ek = '') => `<label>${etiket}<input name="${ad}" value="${NB.esc(deger)}" ${ek}></label>`;
const hata = (e) => NB.toast(e.message, 'hata');

/* ================================================================ UZMAN PANELİ */
NB.sayfalar.uzmanPaneli = async (_, q) => {
  if (!NB.kullanici) return NB.girisGerekli('/uzman-paneli', 'Seans Programım');
  if (NB.kullanici.rol !== 'uzman') return { baslik: 'Yetkisiz', html: '<section class="bolum dar merkez"><h1>Bu sayfa yalnızca uzman estetisyenler içindir.</h1></section>' };
  const gun = Number(q.get('gun')) || 14, bas = NB.bugun(), bit = NB.gunEkle(bas, gun - 1);
  const r = await NB.api(`/uzman/takvim?bas=${bas}&bit=${bit}`);
  const gruplar = {};
  r.randevular.forEach((x) => (gruplar[x.randevu_tarihi] ||= []).push(x));
  const html = `<section class="bolum"><div class="kap dar-orta"><div class="profil kart kart-ic"><div><span class="ust-etiket">Uzman Estetisyen Paneli • Salt Okunur</span>
    <h1>Seans Programım • ${NB.esc(r.uzman)}</h1><p class="soluk">${r.randevular.filter((x) => !x.gecmis_mi).length} aktif seans</p></div></div>
    <nav class="cipler" aria-label="Aralık">${[[1, 'Bugün'], [7, '7 Gün'], [14, '14 Gün']].map(([g, e]) => `<a class="cip${g === gun ? ' secili' : ''}" href="/uzman-paneli?gun=${g}" data-link>${e}</a>`).join('')}</nav>
    ${Object.keys(gruplar).length ? Object.entries(gruplar).map(([t, l]) => `<h2 class="mini-baslik">${NB.esc(NB.tarihUzun(t))}</h2><div class="liste-dikey">${l.map((x) => `<article class="kart kart-ic randevu-kart">
      <div class="randevu-ust"><span class="referans-kodu">${NB.esc(x.referans_kodu)}</span>${NB.durumRozet(x.durum)}</div><h3>${NB.esc(x.hizmet_adlari)}</h3>
      <p class="meta">${NB.ikon('user', 15)} Danışan: <strong>${NB.esc(x.musteri_ad)}</strong> &nbsp; ${NB.ikon('clock', 15)} ${NB.esc(x.baslangic_saati)} – ${NB.esc(x.bitis_saati)} (${x.uygulanan_sure_dk} dk)</p>
      ${x.musteri_notu ? `<p class="not-kutu"><strong>Danışan Cilt/Alerji Notu:</strong> ${NB.esc(x.musteri_notu)}</p>` : ''}</article>`).join('')}</div>`).join('')
      : '<p class="bos-mesaj">Seçilen aralıkta size atanmış seans bulunmamaktadır.</p>'}</div></section>`;
  return { baslik: 'Seans Programım', html };
};

/* ================================================================ YÖNETİM PANELİ */
const YON = { tarih: null };
const SEKMELER = [['randevular', 'Canlı Randevular'], ['uzmanlar', 'Takvim & Vardiya'], ['hizmetler', 'Hizmet & Fiyat'], ['kampanya', 'Kampanya & Galeri'], ['analiz', 'Üye Analizi'], ['uyarilar', 'Uyarılar']];

NB.sayfalar.yonetim = async (_, q) => {
  if (!NB.kullanici) return NB.girisGerekli('/yonetim', 'Yönetim Paneli');
  if (NB.kullanici.rol !== 'admin') return { baslik: 'Yetkisiz', html: '<section class="bolum dar merkez"><h1>Bu sayfa yalnızca salon yönetimi içindir.</h1></section>' };
  YON.tarih ||= NB.bugun();
  const sekme = SEKMELER.some((s) => s[0] === q.get('sekme')) ? q.get('sekme') : 'randevular';
  return { baslik: 'Yönetim Paneli', odakYok: true, html: `<section class="bolum"><div class="kap"><header class="sayfa-ust"><span class="ust-etiket">Salon Yönetimi</span><h1>Yönetim Paneli</h1></header>
    <div class="sekmeler genis" role="tablist" id="yon-sekmeler">${SEKMELER.map(([k, e]) => `<button type="button" role="tab" data-sekme="${k}" class="${k === sekme ? 'aktif' : ''}" aria-selected="${k === sekme}">${e}${k === 'uyarilar' ? '<span class="sayac" id="uyari-sayac" hidden></span>' : ''}</button>`).join('')}</div>
    <div id="yon-icerik" role="tabpanel" aria-live="polite"></div></div></section>`,
    baglan: (kok) => {
      const git = async (k) => {
        NB.$$('[data-sekme]', kok).forEach((b) => { const a = b.dataset.sekme === k; b.classList.toggle('aktif', a); b.setAttribute('aria-selected', a); });
        history.replaceState(null, '', `/yonetim?sekme=${k}`);
        const ic = NB.$('#yon-icerik', kok); ic.innerHTML = '<div class="yukleniyor"><span class="donen"></span> Yükleniyor…</div>';
        try { await ({ randevular: yonRandevular, uzmanlar: yonUzmanlar, hizmetler: yonHizmetler, kampanya: yonKampanya, analiz: yonAnaliz, uyarilar: yonUyarilar })[k](ic); } catch (e) { ic.innerHTML = `<p class="form-hata">${NB.esc(e.message)}</p>`; }
        NB.api('/admin/ozet').then((o) => { const s = NB.$('#uyari-sayac'); if (s) { s.hidden = !o.basarisiz_bildirim; s.textContent = o.basarisiz_bildirim; } }).catch(() => {});
      };
      NB.$('#yon-sekmeler', kok).onclick = (e) => { const b = e.target.closest('[data-sekme]'); if (b) git(b.dataset.sekme); };
      git(sekme);
    } };
};

/* ---------------------------------------------------------------- 1) canlı randevular (FR-17, FR-18) */
async function yonRandevular(ic) {
  const [liste, o] = await Promise.all([NB.api(`/admin/randevular?tarih=${YON.tarih}`), NB.api(`/admin/ozet?tarih=${YON.tarih}`)]);
  const eylem = (r) => {
    if (['Onaylandi', 'HatirlatmaGonderildi'].includes(r.durum)) return `<button class="dugme birincil kucuk" data-durum="Islemde" data-id="${r.randevu_id}">Seansı Başlat</button>
      <button class="dugme ikincil kucuk" data-durum="Gelmedi" data-id="${r.randevu_id}" title="Randevu saatinden ${20} dk sonra işaretlenebilir">Gelmedi</button>
      <button class="dugme ikincil kucuk" data-ertele="${r.randevu_id}">Ertele</button><button class="dugme tehlike kucuk" data-durum="IptalEdildi" data-id="${r.randevu_id}">İptal Et</button>`;
    if (r.durum === 'Islemde') return `<button class="dugme birincil kucuk" data-durum="Tamamlandi" data-id="${r.randevu_id}">Seansı Tamamla</button>`;
    return '<span class="soluk">—</span>';
  };
  ic.innerHTML = `<div class="istatistik-kartlari">
      ${[['Toplam Randevu', o.toplam], ['Aktif', o.aktif], ['Tamamlanan', o.tamamlanan], ['Gelmedi / İptal', `${o.gelmedi} / ${o.iptal}`], ['Web Payı (30 gün)', o.web_payi === null ? '—' : `%${o.web_payi}`]].map(([e, d]) => `<div class="kart kart-ic"><small>${e}</small><strong>${d}</strong></div>`).join('')}</div>
    <div class="arac-cubugu"><div class="tarih-gez"><button class="dugme ikincil kucuk" id="g-onceki" aria-label="Önceki gün">‹</button>
      <input type="date" id="g-tarih" value="${YON.tarih}" aria-label="Tarih"><button class="dugme ikincil kucuk" id="g-sonraki" aria-label="Sonraki gün">›</button>
      <button class="dugme ikincil kucuk" id="g-bugun">Bugün</button></div><button class="dugme birincil" id="manuel-ekle">+ Telefonla Gelen Randevu Ekle</button></div>
    <h2 class="mini-baslik">Canlı Randevu ve Durum Yönetimi — ${NB.esc(NB.tarihUzun(YON.tarih))}</h2>
    ${liste.length ? `<table class="tablo"><thead><tr><th>Ref</th><th>Danışan</th><th>Hizmet / Uzman</th><th>Saat</th><th>Durum</th><th>İşlem</th></tr></thead><tbody>
      ${liste.map((r) => `<tr><td data-label="Ref"><span class="referans-kodu">${NB.esc(r.referans_kodu)}</span>${r.kaynak === 'manuel' ? ' <span class="etiket">telefon</span>' : ''}</td>
        <td data-label="Danışan"><strong>${NB.esc(r.musteri_ad)}</strong><br><small>${NB.esc(r.musteri_telefon)}</small>${r.musteri_notu ? `<br><small class="not-satir">Not: ${NB.esc(r.musteri_notu)}</small>` : ''}</td>
        <td data-label="Hizmet / Uzman">${NB.esc(r.hizmet_adlari)}<br><small>${NB.esc(r.uzman_ad)}</small></td><td data-label="Saat">${NB.esc(r.baslangic_saati)}–${NB.esc(r.bitis_saati)}</td>
        <td data-label="Durum">${NB.durumRozet(r.durum)}</td><td data-label="İşlem" class="eylemler">${eylem(r)}</td></tr>`).join('')}</tbody></table>`
      : '<p class="bos-mesaj">Bu tarihte randevu bulunmuyor.</p>'}`;
  const yenile = () => yonRandevular(ic);
  const tarihDegis = (t) => { YON.tarih = t; yenile(); };
  NB.$('#g-tarih', ic).onchange = (e) => e.target.value && tarihDegis(e.target.value);
  NB.$('#g-onceki', ic).onclick = () => tarihDegis(NB.gunEkle(YON.tarih, -1));
  NB.$('#g-sonraki', ic).onclick = () => tarihDegis(NB.gunEkle(YON.tarih, 1));
  NB.$('#g-bugun', ic).onclick = () => tarihDegis(NB.bugun());
  NB.$('#manuel-ekle', ic).onclick = () => manuelRandevuAc(yenile);
  ic.onclick = async (e) => {
    const d = e.target.closest('[data-durum]'), er = e.target.closest('[data-ertele]');
    if (d) {
      const yeni = d.dataset.durum;
      if (yeni === 'IptalEdildi' && !(await NB.onayla('Randevuyu iptal et', 'Bu randevu iptal edilecek ve danışana bilgilendirme mesajı gönderilecek.', 'İptal Et'))) return;
      if (yeni === 'Gelmedi' && !(await NB.onayla('Gelmedi olarak işaretle', 'Danışan randevuya gelmedi olarak işaretlenecek.', 'İşaretle'))) return;
      try { await NB.api(`/admin/randevular/${d.dataset.id}/durum`, { metot: 'PATCH', govde: { durum: yeni } }); NB.toast('Durum güncellendi.', 'basari'); } catch (x) { hata(x); }
      yenile();
    }
    if (er) NB.ertelemeAc(liste.find((x) => x.randevu_id === Number(er.dataset.ertele)), yenile, true);
  };
}

/* FR-18: telefonla/yüz yüze gelen randevuyu panelden ekle */
async function manuelRandevuAc(bitti) {
  await NB.hizmetleriYukle();
  const p = NB.modal.ac(`<form class="form" id="manuel-form" novalidate><p class="soluk">Telefonla veya salona gelerek randevu alan danışan için kayıt. Saat web sitesinde anında kapanır. Telefon kayıtlı bir üyeyle eşleşirse randevu o hesaba işlenir.</p>
    <div class="iki-alan">${alan('Danışan Adı *', 'ad_soyad', '', 'required')}${alan('Telefon *', 'telefon', '', 'type="tel" placeholder="05XX XXX XX XX" required')}</div>
    <label>Hizmet *<select name="hizmet" required><option value="">Seçin…</option>${NB.hizmetler.map((h) => `<option value="${h.hizmet_id}">${NB.esc(h.hizmet_adi)} (${h.guncel_sure_dk} dk)</option>`).join('')}</select></label>
    <div class="iki-alan"><label>Uzman<select name="uzman" disabled><option value="0">Önce hizmet seçin</option></select></label>
      <label>Tarih *<input type="date" name="tarih" min="${NB.bugun()}" value="${NB.bugun()}" required></label></div>
    <label>Saat *<select name="saat" disabled><option value="">Önce hizmet ve tarih seçin</option></select></label>
    <label>Not (isteğe bağlı)<textarea name="musteri_notu" rows="2" maxlength="1000"></textarea></label>
    <div class="eylem-satiri"><button type="button" class="dugme ikincil" data-modal-kapat>Vazgeç</button><button type="submit" class="dugme birincil">Takvime Ekle</button></div></form>`, { baslik: 'Manuel Randevu Ekle', genis: true });
  const f = NB.$('#manuel-form', p);
  const saatYukle = async () => {
    f.saat.innerHTML = '<option value="">Yükleniyor…</option>'; f.saat.disabled = true;
    if (!f.hizmet.value || !f.tarih.value) { f.saat.innerHTML = '<option value="">Önce hizmet ve tarih seçin</option>'; return; }
    try {
      const r = await NB.api(`/musaitlik?hizmet=${f.hizmet.value}&uzman=${f.uzman.value}&tarih=${f.tarih.value}`);
      f.saat.innerHTML = r.slotlar.length ? r.slotlar.map((s) => `<option value="${s.saat}">${s.saat}</option>`).join('') : '<option value="">Bu tarihte uygun saat yok</option>';
      f.saat.disabled = !r.slotlar.length;
    } catch (e) { f.saat.innerHTML = '<option value="">Saatler alınamadı</option>'; NB.hataGoster(f, e.message); }
  };
  f.hizmet.onchange = async () => {
    f.uzman.disabled = true;
    if (!f.hizmet.value) return;
    const u = await NB.api(`/uzmanlar?hizmetler=${f.hizmet.value}`);
    f.uzman.innerHTML = `<option value="0">Fark Etmez (en uygun uzman)</option>${u.map((x) => `<option value="${x.uzman_id}">${NB.esc(x.ad_soyad)}</option>`).join('')}`;
    f.uzman.disabled = false; saatYukle();
  };
  f.uzman.onchange = saatYukle; f.tarih.onchange = saatYukle;
  f.onsubmit = async (e) => {
    e.preventDefault(); NB.hataGoster(f, '');
    if (!f.ad_soyad.value.trim() || !f.telefon.value.trim() || !f.hizmet.value || !f.saat.value) return NB.hataGoster(f, 'Lütfen zorunlu alanları doldurun.');
    await NB.mesgul(NB.$('button[type=submit]', f), async () => {
      try {
        await NB.api('/admin/randevular', { metot: 'POST', govde: { ad_soyad: f.ad_soyad.value, telefon: f.telefon.value, hizmet_idleri: [Number(f.hizmet.value)],
          uzman_id: Number(f.uzman.value), tarih: f.tarih.value, saat: f.saat.value, musteri_notu: f.musteri_notu.value } });
        NB.modal.kapat(true); NB.toast('Randevu takvime eklendi.', 'basari'); bitti();
      } catch (x) { NB.hataGoster(f, x.message); if (x.kod === 409) saatYukle(); }
    });
  };
}

/* ---------------------------------------------------------------- 2) uzman vardiya, mola, izin (FR-19) */
async function yonUzmanlar(ic) {
  const [uzmanlar] = await Promise.all([NB.api('/admin/uzmanlar'), NB.hizmetleriYukle()]);
  ic.innerHTML = uzmanlar.map((u) => {
    const gunler = [1, 2, 3, 4, 5, 6, 7].map((g) => u.vardiyalar.find((v) => v.gun_no === g) || { gun_no: g, baslangic_saati: '09:30', bitis_saati: '19:30', calisiyor_mu: 0 });
    return `<article class="kart kart-ic uzman-yonet" data-uzman="${u.uzman_id}"><div class="randevu-ust"><div><h2>${NB.esc(u.ad_soyad)} ${u.aktif_mi ? '' : '<span class="rozet durum-IptalEdildi">Pasif</span>'}</h2><p class="soluk">${NB.esc(u.unvan)} • ${u.hizmet_idleri.length} hizmet</p></div>
      <button class="dugme ikincil kucuk" data-duzenle="${u.uzman_id}">Bilgileri Düzenle</button></div>
      <div class="iki-sutun ust">
        <form class="vardiya-form" data-vardiya="${u.uzman_id}"><h3 class="mini-baslik">Haftalık Çalışma Saatleri</h3>
          ${gunler.map((g) => `<div class="vardiya-satir"><label class="onay"><input type="checkbox" name="c${g.gun_no}" ${g.calisiyor_mu ? 'checked' : ''}> <span>${GUN_ADLARI_TR[g.gun_no]}</span></label>
            <input type="time" name="b${g.gun_no}" value="${g.baslangic_saati}" aria-label="${GUN_ADLARI_TR[g.gun_no]} başlangıç"><span>–</span><input type="time" name="s${g.gun_no}" value="${g.bitis_saati}" aria-label="${GUN_ADLARI_TR[g.gun_no]} bitiş"></div>`).join('')}
          <button type="submit" class="dugme birincil kucuk">Çalışma Saatlerini Kaydet</button></form>
        <div><form class="izin-form" data-izin="${u.uzman_id}"><h3 class="mini-baslik">Mola / İzin / Rapor Bloğu</h3>
          <div class="iki-alan"><label>Tarih<input type="date" name="tarih" min="${NB.bugun()}" value="${NB.bugun()}" required></label>
            <label>Neden<select name="neden"><option>Öğle Molası</option><option>Yıllık İzin</option><option>Rapor</option><option>Diğer</option></select></label></div>
          <div class="iki-alan"><label>Başlangıç<input type="time" name="b" value="13:00" required></label><label>Bitiş<input type="time" name="s" value="14:00" required></label></div>
          <label>Kaç gün tekrarlansın? <small class="soluk">(1 = yalnızca bu gün; örn. her gün öğle molası için 30)</small><input type="number" name="tekrar" min="1" max="366" value="1"></label>
          <button type="submit" class="dugme ikincil kucuk">Bloğu Ekle</button></form>
          <details class="sss"><summary>Yaklaşan bloklar (${u.izinler.length})</summary><ul class="blok-liste">${u.izinler.map((i) => `<li>${NB.esc(i.baslangic_zamani.slice(0, 10).split('-').reverse().join('.'))} ${NB.esc(i.baslangic_zamani.slice(11))}–${NB.esc(i.bitis_zamani.slice(11))} • ${NB.esc(i.neden || '')}
            <button class="baglanti-dugme" data-izin-sil="${i.izin_id}" aria-label="Bloğu sil">Sil</button></li>`).join('') || '<li class="soluk">Blok yok</li>'}</ul></details></div></div></article>`;
  }).join('');
  const yenile = () => yonUzmanlar(ic);
  ic.onsubmit = async (e) => {
    e.preventDefault(); const f = e.target;
    try {
      if (f.dataset.vardiya) {
        const vardiyalar = [1, 2, 3, 4, 5, 6, 7].map((g) => ({ gun_no: g, calisiyor_mu: f[`c${g}`].checked, baslangic_saati: f[`b${g}`].value, bitis_saati: f[`s${g}`].value }));
        const r = await NB.api(`/admin/uzmanlar/${f.dataset.vardiya}/vardiya`, { metot: 'PUT', govde: { vardiyalar } }); NB.toast(r.mesaj, 'basari');
      } else if (f.dataset.izin) {
        const r = await NB.api(`/admin/uzmanlar/${f.dataset.izin}/izin`, { metot: 'POST', govde: { baslangic: `${f.tarih.value} ${f.b.value}`, bitis: `${f.tarih.value} ${f.s.value}`, neden: f.neden.value, tekrar_gun: Number(f.tekrar.value) } });
        NB.toast(r.cakisan_randevu ? `${r.mesaj} Dikkat: bu bloğa denk gelen ${r.cakisan_randevu} mevcut randevu var; danışanlarla görüşün.` : r.mesaj, r.cakisan_randevu ? 'hata' : 'basari'); yenile();
      }
    } catch (x) { hata(x); }
  };
  ic.onclick = async (e) => {
    const s = e.target.closest('[data-izin-sil]'), d = e.target.closest('[data-duzenle]');
    if (s) { try { await NB.api(`/admin/izinler/${s.dataset.izinSil}`, { metot: 'DELETE' }); yenile(); } catch (x) { hata(x); } }
    if (d) uzmanDuzenleAc(uzmanlar.find((u) => u.uzman_id === Number(d.dataset.duzenle)), yenile);
  };
}
function uzmanDuzenleAc(u, bitti) {
  const kats = NB.kategoriListesi();
  const p = NB.modal.ac(`<form class="form" id="uzman-form" novalidate>${alan('Unvan', 'unvan', u.unvan, 'required maxlength="120"')}
    <div class="iki-alan">${alan('Deneyim (yıl)', 'deneyim_yili', u.deneyim_yili, 'type="number" min="0"')}<label class="onay alt"><input type="checkbox" name="aktif_mi" ${u.aktif_mi ? 'checked' : ''}> <span>Aktif (sitede listelenir, randevu alabilir)</span></label></div>
    <label>Biyografi<textarea name="biyografi" rows="2" maxlength="800">${NB.esc(u.biyografi || '')}</textarea></label>
    <label>Mesleki sertifikalar<textarea name="sertifikalar" rows="2" maxlength="400">${NB.esc(u.sertifikalar || '')}</textarea></label>
    <fieldset class="alan-grubu"><legend>Uygulayabildiği hizmetler</legend>${kats.map((k) => `<p class="mini-baslik">${NB.esc(NB.katKisa(k))}</p><div class="onay-izgara">${NB.hizmetler.filter((h) => h.kategori_adi === k).map((h) => `<label class="onay"><input type="checkbox" name="h" value="${h.hizmet_id}" ${u.hizmet_idleri.includes(h.hizmet_id) ? 'checked' : ''}> <span>${NB.esc(h.hizmet_adi)}</span></label>`).join('')}</div>`).join('')}</fieldset>
    <div class="eylem-satiri"><button type="button" class="dugme ikincil" data-modal-kapat>Vazgeç</button><button type="submit" class="dugme birincil">Kaydet</button></div></form>`, { baslik: `${u.ad_soyad} — Bilgiler`, genis: true });
  const f = NB.$('#uzman-form', p);
  f.onsubmit = async (e) => {
    e.preventDefault();
    try {
      await NB.api(`/admin/uzmanlar/${u.uzman_id}`, { metot: 'PUT', govde: { unvan: f.unvan.value, deneyim_yili: Number(f.deneyim_yili.value), aktif_mi: f.aktif_mi.checked, biyografi: f.biyografi.value, sertifikalar: f.sertifikalar.value,
        hizmet_idleri: NB.$$('input[name=h]:checked', f).map((x) => Number(x.value)) } });
      NB.modal.kapat(true); NB.toast('Uzman bilgileri güncellendi.', 'basari'); bitti();
    } catch (x) { NB.hataGoster(f, x.message); }
  };
}

/* ---------------------------------------------------------------- 3) hizmet, fiyat, SSS (FR-20) */
async function yonHizmetler(ic) {
  const liste = await NB.api('/admin/hizmetler');
  ic.innerHTML = `<div class="arac-cubugu"><p class="soluk">Fiyat veya süre değişikliği yalnızca <strong>yeni</strong> randevulara yansır; mevcut randevuların tutarı değişmez.</p>
    <button class="dugme birincil" id="hizmet-yeni">+ Yeni Hizmet</button></div>
    <table class="tablo"><thead><tr><th>Kategori</th><th>Hizmet</th><th>Süre</th><th>Fiyat</th><th>Durum</th><th>İşlem</th></tr></thead><tbody>
    ${liste.map((h) => `<tr class="${h.aktif_mi ? '' : 'pasif'}"><td data-label="Kategori">${NB.esc(NB.katKisa(h.kategori_adi))}</td><td data-label="Hizmet"><strong>${NB.esc(h.hizmet_adi)}</strong>${h.one_cikan_mi ? ' <span class="etiket">öne çıkan</span>' : ''}</td>
      <td data-label="Süre">${h.guncel_sure_dk} dk</td><td data-label="Fiyat">${NB.tl(h.guncel_fiyat)}</td><td data-label="Durum">${h.aktif_mi ? '<span class="rozet durum-Onaylandi">Aktif</span>' : '<span class="rozet durum-IptalEdildi">Pasif</span>'}</td>
      <td data-label="İşlem" class="eylemler"><button class="dugme ikincil kucuk" data-duzenle="${h.hizmet_id}">Düzenle</button>${h.aktif_mi ? `<button class="dugme tehlike kucuk" data-pasif="${h.hizmet_id}">Pasife Al</button>` : ''}</td></tr>`).join('')}</tbody></table>`;
  const yenile = () => yonHizmetler(ic);
  NB.$('#hizmet-yeni', ic).onclick = () => hizmetFormuAc(null, yenile);
  ic.onclick = async (e) => {
    const d = e.target.closest('[data-duzenle]'), ps = e.target.closest('[data-pasif]');
    if (d) hizmetFormuAc(liste.find((h) => h.hizmet_id === Number(d.dataset.duzenle)), yenile);
    if (ps && await NB.onayla('Hizmeti pasife al', 'Hizmet sitede görünmez ve yeni randevuya kapanır. Geçmiş randevular etkilenmez (silinmez).', 'Pasife Al')) {
      try { await NB.api(`/admin/hizmetler/${ps.dataset.pasif}`, { metot: 'DELETE' }); NB.toast('Hizmet pasife alındı.', 'basari'); } catch (x) { hata(x); } yenile();
    }
  };
}
function hizmetFormuAc(h, bitti) {
  const yeni = !h; h ||= { kategori_adi: '', hizmet_adi: '', aciklama: '', cihaz_bilgisi: '', onerilen_seans: 1, guncel_fiyat: '', guncel_sure_dk: 60, one_cikan_mi: 0, aktif_mi: 1, islem_oncesi_sonrasi: '', sss: [] };
  const sssSatir = (s = { soru: '', cevap: '' }) => `<div class="sss-satir"><input name="soru" placeholder="Soru" value="${NB.esc(s.soru)}" maxlength="200"><input name="cevap" placeholder="Cevap" value="${NB.esc(s.cevap)}" maxlength="1000"><button type="button" class="baglanti-dugme" data-sss-sil>Sil</button></div>`;
  const p = NB.modal.ac(`<form class="form" id="hizmet-form" novalidate>
    <div class="iki-alan"><label>Kategori *<input name="kategori_adi" list="kat-liste" value="${NB.esc(h.kategori_adi)}" required maxlength="80"><datalist id="kat-liste">${NB.kategoriListesi().map((k) => `<option value="${NB.esc(k)}">`).join('')}</datalist></label>${alan('Hizmet adı *', 'hizmet_adi', h.hizmet_adi, 'required maxlength="120"')}</div>
    <label>Açıklama<textarea name="aciklama" rows="2" maxlength="1000">${NB.esc(h.aciklama || '')}</textarea></label>
    <div class="iki-alan">${alan('Cihaz / teknoloji', 'cihaz_bilgisi', h.cihaz_bilgisi || '', 'maxlength="200"')}${alan('Önerilen seans sayısı', 'onerilen_seans', h.onerilen_seans, 'type="number" min="1"')}</div>
    <label>İşlem öncesi / sonrası kurallar<textarea name="islem_oncesi_sonrasi" rows="2" maxlength="1000">${NB.esc(h.islem_oncesi_sonrasi || '')}</textarea></label>
    <div class="iki-alan">${alan('Süre (dk) *', 'guncel_sure_dk', h.guncel_sure_dk, 'type="number" min="1" required')}${alan('Fiyat (₺) *', 'guncel_fiyat', h.guncel_fiyat, 'type="number" min="0" step="0.01" required')}</div>
    <div class="iki-alan"><label class="onay"><input type="checkbox" name="one_cikan_mi" ${h.one_cikan_mi ? 'checked' : ''}> <span>Anasayfada öne çıkar</span></label><label class="onay"><input type="checkbox" name="aktif_mi" ${h.aktif_mi ? 'checked' : ''}> <span>Aktif</span></label></div>
    <fieldset class="alan-grubu"><legend>Sıkça Sorulan Sorular</legend><div id="sss-liste">${h.sss.map(sssSatir).join('')}</div><button type="button" class="dugme ikincil kucuk" id="sss-ekle">+ Soru Ekle</button></fieldset>
    <div class="eylem-satiri"><button type="button" class="dugme ikincil" data-modal-kapat>Vazgeç</button><button type="submit" class="dugme birincil">${yeni ? 'Hizmeti Ekle' : 'Kaydet'}</button></div></form>`, { baslik: yeni ? 'Yeni Hizmet' : h.hizmet_adi, genis: true });
  const f = NB.$('#hizmet-form', p);
  NB.$('#sss-ekle', p).onclick = () => NB.$('#sss-liste', p).insertAdjacentHTML('beforeend', sssSatir());
  p.addEventListener('click', (e) => { const s = e.target.closest('[data-sss-sil]'); if (s) s.closest('.sss-satir').remove(); });
  f.onsubmit = async (e) => {
    e.preventDefault(); NB.hataGoster(f, '');
    const sss = NB.$$('.sss-satir', f).map((r) => ({ soru: NB.$('[name=soru]', r).value, cevap: NB.$('[name=cevap]', r).value }));
    const govde = { kategori_adi: f.kategori_adi.value, hizmet_adi: f.hizmet_adi.value, aciklama: f.aciklama.value, cihaz_bilgisi: f.cihaz_bilgisi.value, onerilen_seans: f.onerilen_seans.value,
      islem_oncesi_sonrasi: f.islem_oncesi_sonrasi.value, guncel_sure_dk: f.guncel_sure_dk.value, guncel_fiyat: f.guncel_fiyat.value, one_cikan_mi: f.one_cikan_mi.checked, aktif_mi: f.aktif_mi.checked, sss };
    await NB.mesgul(NB.$('button[type=submit]', f), async () => {
      try { await NB.api(yeni ? '/admin/hizmetler' : `/admin/hizmetler/${h.hizmet_id}`, { metot: yeni ? 'POST' : 'PUT', govde }); NB.modal.kapat(true); NB.toast('Hizmet kaydedildi.', 'basari'); bitti(); }
      catch (x) { NB.hataGoster(f, x.message); }
    });
  };
}

/* ---------------------------------------------------------------- 4) kampanya ve KVKK kontrollü galeri (FR-21) */
async function yonKampanya(ic) {
  const [kamp, galeri] = await Promise.all([NB.api('/admin/kampanyalar'), NB.api('/admin/galeri')]);
  const bugun = NB.bugun();
  ic.innerHTML = `<div class="arac-cubugu"><h2>Kampanyalar</h2><button class="dugme birincil" id="kamp-yeni">+ Yeni Kampanya</button></div>
    <table class="tablo"><thead><tr><th>Başlık</th><th>Avantaj</th><th>Tarih aralığı</th><th>Durum</th><th>İşlem</th></tr></thead><tbody>
    ${kamp.map((k) => { const yayinda = k.aktif_mi && k.baslangic_tarihi <= bugun && k.bitis_tarihi >= bugun; return `<tr class="${k.aktif_mi ? '' : 'pasif'}"><td data-label="Başlık"><strong>${NB.esc(k.baslik)}</strong></td>
      <td data-label="Avantaj">${k.indirim_orani ? `%${NB.esc(k.indirim_orani)} indirim` : `Paket ${NB.tl(k.paket_tutari)}`}</td><td data-label="Tarih">${NB.tarihTR(k.baslangic_tarihi)} – ${NB.tarihTR(k.bitis_tarihi)}</td>
      <td data-label="Durum">${yayinda ? '<span class="rozet durum-Onaylandi">Yayında</span>' : '<span class="rozet durum-IptalEdildi">Yayında değil</span>'}</td>
      <td data-label="İşlem" class="eylemler"><button class="dugme ikincil kucuk" data-kduzenle="${k.kampanya_id}">Düzenle</button>${k.aktif_mi ? `<button class="dugme tehlike kucuk" data-kpasif="${k.kampanya_id}">Pasife Al</button>` : ''}</td></tr>`; }).join('')}</tbody></table>
    <div class="arac-cubugu"><h2>Öncesi / Sonrası Galerisi</h2><button class="dugme birincil" id="galeri-yeni">+ Yeni Görsel</button></div>
    <p class="soluk">Müşteriden yazılı KVKK ve yayın onayı alınmamış görseller yayınlanamaz.</p>
    <div class="izgara dort galeri-yonet">${galeri.map((g) => `<figure class="kart ${g.aktif_mi ? '' : 'pasif'}"><div class="mini-cift"><img src="${NB.esc(g.oncesi_uri)}" alt="Öncesi" data-yedek><img src="${NB.esc(g.sonrasi_uri)}" alt="Sonrası" data-yedek></div>
      <figcaption>${NB.esc(g.kategori_adi)} ${g.aktif_mi ? '' : '<span class="rozet durum-IptalEdildi">Kaldırıldı</span>'} ${g.aktif_mi ? `<button class="baglanti-dugme" data-gkaldir="${g.galeri_id}">Yayından kaldır</button>` : ''}</figcaption></figure>`).join('') || '<p class="bos-mesaj">Henüz görsel yok.</p>'}</div>`;
  const yenile = () => yonKampanya(ic);
  NB.$('#kamp-yeni', ic).onclick = () => kampanyaFormuAc(null, yenile);
  NB.$('#galeri-yeni', ic).onclick = () => galeriFormuAc(yenile);
  ic.onclick = async (e) => {
    const d = e.target.closest('[data-kduzenle]'), ps = e.target.closest('[data-kpasif]'), gk = e.target.closest('[data-gkaldir]');
    try {
      if (d) kampanyaFormuAc(kamp.find((k) => k.kampanya_id === Number(d.dataset.kduzenle)), yenile);
      if (ps) { await NB.api(`/admin/kampanyalar/${ps.dataset.kpasif}`, { metot: 'DELETE' }); yenile(); }
      if (gk && await NB.onayla('Görseli kaldır', 'Görsel sitede artık gösterilmeyecek.', 'Kaldır')) { await NB.api(`/admin/galeri/${gk.dataset.gkaldir}`, { metot: 'DELETE' }); yenile(); }
    } catch (x) { hata(x); }
  };
}
function kampanyaFormuAc(k, bitti) {
  const yeni = !k; k ||= { baslik: '', icerik_aciklamasi: '', indirim_orani: '', paket_tutari: '', baslangic_tarihi: NB.bugun(), bitis_tarihi: NB.gunEkle(NB.bugun(), 30), aktif_mi: 1 };
  const p = NB.modal.ac(`<form class="form" id="kamp-form" novalidate>${alan('Başlık *', 'baslik', k.baslik, 'required maxlength="120"')}
    <label>İçerik açıklaması<textarea name="icerik_aciklamasi" rows="2" maxlength="600">${NB.esc(k.icerik_aciklamasi || '')}</textarea></label>
    <div class="iki-alan">${alan('İndirim oranı (%)', 'indirim_orani', k.indirim_orani ?? '', 'type="number" min="0" max="100" step="0.5"')}${alan('veya Paket tutarı (₺)', 'paket_tutari', k.paket_tutari ?? '', 'type="number" min="0" step="0.01"')}</div>
    <p class="soluk">İndirim oranı tüm randevu tutarına uygulanır. Paket tutarı, “Özel Konsept ve Gelin Paketleri” hizmeti seçildiğinde toplam tutar olur.</p>
    <div class="iki-alan">${alan('Başlangıç *', 'baslangic_tarihi', k.baslangic_tarihi, 'type="date" required')}${alan('Bitiş *', 'bitis_tarihi', k.bitis_tarihi, 'type="date" required')}</div>
    <label class="onay"><input type="checkbox" name="aktif_mi" ${k.aktif_mi ? 'checked' : ''}> <span>Aktif (süresi dolunca otomatik pasife alınır)</span></label>
    <div class="eylem-satiri"><button type="button" class="dugme ikincil" data-modal-kapat>Vazgeç</button><button type="submit" class="dugme birincil">${yeni ? 'Yayınla' : 'Kaydet'}</button></div></form>`, { baslik: yeni ? 'Yeni Kampanya' : 'Kampanyayı Düzenle' });
  const f = NB.$('#kamp-form', p);
  f.onsubmit = async (e) => {
    e.preventDefault();
    const govde = { baslik: f.baslik.value, icerik_aciklamasi: f.icerik_aciklamasi.value, indirim_orani: f.indirim_orani.value, paket_tutari: f.paket_tutari.value, baslangic_tarihi: f.baslangic_tarihi.value, bitis_tarihi: f.bitis_tarihi.value, aktif_mi: f.aktif_mi.checked };
    try { await NB.api(yeni ? '/admin/kampanyalar' : `/admin/kampanyalar/${k.kampanya_id}`, { metot: yeni ? 'POST' : 'PUT', govde }); NB.modal.kapat(true); NB.toast('Kampanya kaydedildi.', 'basari'); bitti(); }
    catch (x) { NB.hataGoster(f, x.message); }
  };
}
function galeriFormuAc(bitti) {
  const p = NB.modal.ac(`<form class="form" id="galeri-form" novalidate><div class="iki-alan"><label>Kategori *<select name="kategori_adi">${NB.ayar.galeri_kategorileri.map((k) => `<option>${NB.esc(k)}</option>`).join('')}</select></label>
      <label>İlgili hizmet (isteğe bağlı)<select name="hizmet_id"><option value="">—</option>${NB.hizmetler.map((h) => `<option value="${h.hizmet_id}">${NB.esc(h.hizmet_adi)}</option>`).join('')}</select></label></div>
    <div class="iki-alan"><label>Öncesi görseli * <small class="soluk">(JPG/PNG/WebP, en çok 5 MB)</small><input type="file" name="once" accept="image/jpeg,image/png,image/webp" required></label>
      <label>Sonrası görseli *<input type="file" name="sonra" accept="image/jpeg,image/png,image/webp" required></label></div>
    <label class="onay kvkk-kutu"><input type="checkbox" name="onay"> <span><strong>Müşteriden yazılı KVKK ve yayın onam formu alınmıştır.</strong> (Zorunlu — işaretlenmeden görsel yayınlanamaz.)</span></label>
    <div class="eylem-satiri"><button type="button" class="dugme ikincil" data-modal-kapat>Vazgeç</button><button type="submit" class="dugme birincil">Yayına Al</button></div></form>`, { baslik: 'Yeni Öncesi / Sonrası Görseli' });
  const f = NB.$('#galeri-form', p);
  f.onsubmit = async (e) => {
    e.preventDefault(); NB.hataGoster(f, '');
    if (!f.onay.checked) return NB.hataGoster(f, 'Müşteriden yazılı KVKK ve yayın onam formu alındığını onaylamadan görsel yayınlanamaz.');
    if (!f.once.files[0] || !f.sonra.files[0]) return NB.hataGoster(f, 'Öncesi ve sonrası görsellerini seçin.');
    await NB.mesgul(NB.$('button[type=submit]', f), async () => {
      try {
        const yukle = async (dosya) => { const fd = new FormData(); fd.append('dosya', dosya); return (await NB.api('/admin/galeri/yukle', { metot: 'POST', form: fd })).url; };
        const [once, sonra] = [await yukle(f.once.files[0]), await yukle(f.sonra.files[0])];
        await NB.api('/admin/galeri', { metot: 'POST', govde: { kategori_adi: f.kategori_adi.value, hizmet_id: f.hizmet_id.value || null, oncesi_uri: once, sonrasi_uri: sonra, musteri_yayin_onayi: true } });
        NB.modal.kapat(true); NB.toast('Görsel yayına alındı.', 'basari'); bitti();
      } catch (x) { NB.hataGoster(f, x.message); }
    });
  };
}

/* ---------------------------------------------------------------- 5) üye-işlem analizi (US-15) ve üyeler */
async function yonAnaliz(ic, bas = NB.gunEkle(NB.bugun(), -90), bit = NB.gunEkle(NB.bugun(), 90)) {
  const [a, uyeler] = await Promise.all([NB.api(`/admin/analiz?bas=${bas}&bit=${bit}`), NB.api('/admin/uyeler')]);
  const enCok = a.en_cok.length ? a.en_cok[0].adet : 1;
  const uyeGrup = {};
  a.uye_islem.forEach((x) => { (uyeGrup[x.kullanici_id] ||= { ad: x.ad_soyad, tel: x.telefon, kalemler: [] }).kalemler.push(x); });
  ic.innerHTML = `<form class="arac-cubugu" id="analiz-form"><div class="tarih-gez"><label>Başlangıç <input type="date" name="bas" value="${a.bas}"></label><label>Bitiş <input type="date" name="bit" value="${a.bit}"></label>
      <button class="dugme ikincil kucuk" type="submit">Raporu Getir</button></div></form>
    ${a.veri_var ? `<div class="iki-sutun"><div class="kart kart-ic"><h2>En Çok Talep Gören Hizmetler</h2><ol class="cubuk-liste">${a.en_cok.map((x) => `<li><span>${NB.esc(x.hizmet_adi)} <small>(${x.uye_sayisi} üye)</small></span>
        <div class="cubuk"><i style="width:${Math.round(100 * x.adet / enCok)}%"></i></div><strong>${x.adet}</strong></li>`).join('')}</ol>
        <p class="soluk">Kampanya planlamak için en çok talep gören hizmetleri ve bu hizmetleri tercih eden üyeleri kullanabilirsiniz.</p></div>
      <div class="kart kart-ic"><h2>Üye – İşlem Geçmişi</h2><ul class="uye-islem">${Object.values(uyeGrup).map((u) => `<li><strong>${NB.esc(u.ad)}</strong> <small>${NB.esc(u.tel)}</small><br>${u.kalemler.map((k) => `<span class="etiket">${NB.esc(k.hizmet_adi)} ×${k.adet}</span>`).join(' ')}</li>`).join('')}</ul></div></div>`
      : '<p class="bos-mesaj">Seçilen aralıkta analiz edilecek veri bulunamadı.</p>'}
    <h2 class="mini-baslik">Üyeler</h2><table class="tablo"><thead><tr><th>Üye</th><th>İletişim</th><th>Randevu</th><th>Gelmedi</th><th>Durum</th><th>İşlem</th></tr></thead><tbody>
    ${uyeler.map((u) => `<tr class="${u.aktif_mi ? '' : 'pasif'}"><td data-label="Üye"><strong>${NB.esc(u.ad_soyad)}</strong></td><td data-label="İletişim">${NB.esc(u.telefon)}<br><small>${NB.esc(u.eposta)}</small></td><td data-label="Randevu">${u.randevu_sayisi}</td>
      <td data-label="Gelmedi" class="${u.gelmedi_sayisi >= 2 ? 'uyari-metin' : ''}">${u.gelmedi_sayisi || 0}</td><td data-label="Durum">${u.aktif_mi ? '<span class="rozet durum-Onaylandi">Aktif</span>' : '<span class="rozet durum-IptalEdildi">Pasif</span>'}</td>
      <td data-label="İşlem" class="eylemler"><button class="dugme ${u.aktif_mi ? 'tehlike' : 'ikincil'} kucuk" data-uye="${u.kullanici_id}" data-aktif="${u.aktif_mi ? 0 : 1}">${u.aktif_mi ? 'Pasife Al' : 'Aktifleştir'}</button></td></tr>`).join('')}</tbody></table>`;
  NB.$('#analiz-form', ic).onsubmit = (e) => { e.preventDefault(); yonAnaliz(ic, e.target.bas.value, e.target.bit.value); };
  ic.onclick = async (e) => {
    const b = e.target.closest('[data-uye]');
    if (!b) return;
    const pasif = b.dataset.aktif === '0';
    if (pasif && !(await NB.onayla('Hesabı pasife al', 'Üye giriş yapamaz ve yaklaşan randevuları iptal edilir (saatler takvime geri açılır).', 'Pasife Al'))) return;
    try { await NB.api(`/admin/uyeler/${b.dataset.uye}`, { metot: 'PATCH', govde: { aktif_mi: !pasif } }); NB.toast('Hesap güncellendi.', 'basari'); } catch (x) { hata(x); }
    yonAnaliz(ic, bas, bit);
  };
}

/* ---------------------------------------------------------------- 6) uyarılar (FR-24) ve gelen mesajlar */
async function yonUyarilar(ic) {
  const [b, m] = await Promise.all([NB.api('/admin/bildirimler'), NB.api('/admin/mesajlar')]);
  const basarisiz = b.filter((x) => x.gonderim_durumu === 'Basarisiz'), bekleyen = b.filter((x) => x.gonderim_durumu === 'Bekliyor');
  ic.innerHTML = `<h2>Gönderilemeyen Mesajlar ${basarisiz.length ? `<span class="rozet durum-IptalEdildi">${basarisiz.length}</span>` : ''}</h2>
    ${basarisiz.length ? `<p class="uyari-kutu">Bu mesajlar 3 denemede de gönderilemedi. Lütfen danışanı telefonla bilgilendirin; servis düzeldiyse “Tekrar Dene”yi kullanın.</p>
      <table class="tablo"><thead><tr><th>Ref</th><th>Tür</th><th>Telefon</th><th>Mesaj</th><th>İşlem</th></tr></thead><tbody>${basarisiz.map((x) => `<tr><td data-label="Ref">${NB.esc(x.referans_kodu)}</td><td data-label="Tür">${NB.esc(x.bildirim_tipi)}</td>
      <td data-label="Telefon">${NB.esc(x.alici_telefon)}</td><td data-label="Mesaj"><small>${NB.esc(x.mesaj_icerigi)}</small></td><td data-label="İşlem" class="eylemler"><button class="dugme ikincil kucuk" data-tekrar="${x.bildirim_id}">Tekrar Dene</button></td></tr>`).join('')}</tbody></table>`
      : '<p class="bos-mesaj">Gönderilemeyen mesaj yok.</p>'}
    ${bekleyen.length ? `<p class="soluk">${bekleyen.length} mesaj yeniden deneme kuyruğunda bekliyor.</p>` : ''}
    <h2 class="mini-baslik">İletişim Formundan Gelen Mesajlar</h2>${m.length ? `<ul class="mesaj-liste">${m.map((x) => `<li class="kart kart-ic"><strong>${NB.esc(x.ad_soyad)}</strong> • <a href="tel:${NB.esc(x.telefon)}">${NB.esc(x.telefon)}</a> <small class="soluk">${NB.esc(x.olusturma_tarihi)}</small><p>${NB.esc(x.mesaj)}</p></li>`).join('')}</ul>` : '<p class="bos-mesaj">Henüz mesaj yok.</p>'}`;
  ic.onclick = async (e) => {
    const t = e.target.closest('[data-tekrar]');
    if (t) { try { await NB.api(`/admin/bildirimler/${t.dataset.tekrar}/tekrar`, { metot: 'POST' }); NB.toast('Mesaj yeniden kuyruğa alındı.', 'basari'); } catch (x) { hata(x); } setTimeout(() => yonUyarilar(ic), 600); }
  };
}
