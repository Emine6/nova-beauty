'use client';
// Salon yönetim paneli (FR-16 … FR-21). Yetki kontrolü SUNUCUDA yapılır; buradaki kontroller yalnızca doğru ekranı göstermek içindir.
// Yönetici: tüm sekmeler. Ön büro: günlük işler (canlı randevular, takvim & vardiya, uyarılar).
import { useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { api } from '@/lib/api';
import { FormHata, GUN_ADI_ISO, Rozet, Yukleniyor, gunEkle, tarihTR, tarihUzun, tl } from '@/lib/yardim';
import { useUyg } from '@/components/Uygulama';
import { Resim, katKisa, useMesgul } from '@/components/ui';
import { Bekle, useVeri } from '@/components/sayfalar/Acik';
import { Bekci, ErtelemePenceresi } from '@/components/sayfalar/Uye';

const SEKMELER = [['randevular', 'Canlı Randevular'], ['uzmanlar', 'Takvim & Vardiya'], ['hizmetler', 'Hizmet & Fiyat'], ['kampanya', 'Kampanya & Galeri'], ['analiz', 'Üye Analizi'], ['uyarilar', 'Uyarılar']];
const ON_BURO = ['randevular', 'uzmanlar', 'uyarilar'];
const Alan = ({ etiket, ...r }) => <label>{etiket}<input {...r} /></label>;

export function Yonetim() { return <Bekci baslik="Yönetim Paneli" izin={['on_buro', 'yonetici']}><Panel /></Bekci>; }

function Panel() {
  const { kullanici } = useUyg();
  const yonlendir = useRouter();
  const onBuro = kullanici.rol === 'on_buro';
  const izinli = onBuro ? SEKMELER.filter((s) => ON_BURO.includes(s[0])) : SEKMELER;
  const istenen = useSearchParams().get('sekme');
  const sekme = izinli.some((s) => s[0] === istenen) ? istenen : 'randevular';
  const [sayac, setSayac] = useState(0);
  useEffect(() => { api('/admin/summary').then((o) => setSayac(o.basarisiz_bildirim)).catch(() => {}); }, [sekme]);
  const ad = onBuro ? 'Ön Büro Paneli' : 'Yönetim Paneli';
  const Ic = { randevular: Randevular, uzmanlar: Uzmanlar, hizmetler: Hizmetler, kampanya: Kampanya, analiz: Analiz, uyarilar: Uyarilar }[sekme];
  return (
    <section className="bolum"><div className="kap">
      <header className="sayfa-ust"><span className="ust-etiket">{onBuro ? 'Ön Büro' : 'Salon Yönetimi'}</span><h1>{ad}</h1></header>
      <div className="sekmeler genis" role="tablist">{izinli.map(([k, e]) => (
        <button key={k} type="button" role="tab" className={k === sekme ? 'aktif' : ''} aria-selected={k === sekme} onClick={() => yonlendir.replace(`/yonetim/?sekme=${k}`)}>{e}{k === 'uyarilar' && sayac > 0 && <span className="sayac">{sayac}</span>}</button>))}</div>
      <div role="tabpanel"><Ic key={sekme} onBuro={onBuro} /></div>
    </div></section>
  );
}

/* ---------------------------------------------------------------- 1) canlı randevular (FR-17, FR-18) */
function Randevular() {
  const { ayar, modalAc, onayla, toast } = useUyg();
  const [tarih, setTarih] = useState(ayar.bugun); const [yenile, setYenile] = useState(0);
  const tazele = () => setYenile((n) => n + 1);
  const d = useVeri(async () => { const [l, o] = await Promise.all([api(`/admin/appointments?date=${tarih}&pageSize=200`), api('/admin/summary')]); return { liste: l.items, o }; }, [tarih, yenile]);
  const durum = async (r, yeni) => {
    if (yeni === 'IptalEdildi' && !(await onayla('Randevuyu iptal et', 'Bu randevu iptal edilecek ve danışana bilgilendirme mesajı gönderilecek.', 'İptal Et'))) return;
    if (yeni === 'Gelmedi' && !(await onayla('Gelmedi olarak işaretle', 'Danışan randevuya gelmedi olarak işaretlenecek.', 'İşaretle'))) return;
    try { await api(`/admin/appointments/${r.randevu_id}/status`, { metot: 'PATCH', govde: { status: yeni } }); toast('Durum güncellendi.', 'basari'); } catch (x) { toast(x.message, 'hata'); }
    tazele();
  };
  return (<>
    <div className="arac-cubugu"><div className="tarih-gez"><button className="dugme ikincil kucuk" aria-label="Önceki gün" onClick={() => setTarih(gunEkle(tarih, -1))}>‹</button>
      <input type="date" value={tarih} aria-label="Tarih" onChange={(e) => e.target.value && setTarih(e.target.value)} /><button className="dugme ikincil kucuk" aria-label="Sonraki gün" onClick={() => setTarih(gunEkle(tarih, 1))}>›</button>
      <button className="dugme ikincil kucuk" onClick={() => setTarih(ayar.bugun)}>Bugün</button></div>
      <button className="dugme birincil" onClick={() => modalAc(<ManuelRandevu tarih={tarih} bitti={tazele} />, { baslik: 'Manuel Randevu Ekle', genis: true })}>+ Telefonla Gelen Randevu Ekle</button></div>
    <Bekle d={d}>{({ liste, o }) => (<>
      <div className="istatistik-kartlari">{[['Bugün toplam', o.toplam], ['Bugün aktif', o.aktif], ['Bugün tamamlanan', o.tamamlanan], ['Bugün gelmedi / iptal', `${o.gelmedi} / ${o.iptal}`], ['Web Payı (30 gün)', o.web_payi == null ? '—' : `%${o.web_payi}`]].map(([e, v]) => <div key={e} className="kart kart-ic"><small>{e}</small><strong>{v}</strong></div>)}</div>
      <h2 className="mini-baslik">Canlı Randevu ve Durum Yönetimi — {tarihUzun(tarih)}</h2>
      {liste.length ? <table className="tablo"><thead><tr><th>Ref</th><th>Danışan</th><th>Hizmet / Uzman</th><th>Saat</th><th>Durum</th><th>İşlem</th></tr></thead><tbody>{liste.map((r) => (
        <tr key={r.randevu_id}><td data-label="Ref"><span className="referans-kodu">{r.referans_kodu}</span>{r.kaynak === 'manuel' && <> <span className="etiket">telefon</span></>}</td>
          <td data-label="Danışan"><strong>{r.musteri_ad}</strong><br /><small>{r.musteri_telefon}</small>{r.musteri_notu && <><br /><small className="not-satir">Not: {r.musteri_notu}</small></>}</td>
          <td data-label="Hizmet / Uzman">{r.hizmet_adlari}<br /><small>{r.uzman_ad}</small></td><td data-label="Saat">{r.baslangic_saati}–{r.bitis_saati}</td><td data-label="Durum"><Rozet durum={r.durum} /></td>
          <td data-label="İşlem" className="eylemler">{['Onaylandi', 'HatirlatmaGonderildi'].includes(r.durum) ? (<>
            <button className="dugme birincil kucuk" onClick={() => durum(r, 'Islemde')}>Seansı Başlat</button>
            <button className="dugme ikincil kucuk" title="Randevu saatinden 20 dk sonra işaretlenebilir" onClick={() => durum(r, 'Gelmedi')}>Gelmedi</button>
            <button className="dugme ikincil kucuk" onClick={() => modalAc(<ErtelemePenceresi r={r} yonetim bitti={tazele} />, { baslik: 'Randevuyu Ertele', genis: true })}>Ertele</button>
            <button className="dugme tehlike kucuk" onClick={() => durum(r, 'IptalEdildi')}>İptal Et</button></>)
            : r.durum === 'Islemde' ? <button className="dugme birincil kucuk" onClick={() => durum(r, 'Tamamlandi')}>Seansı Tamamla</button> : <span className="soluk">—</span>}</td></tr>))}</tbody></table>
        : <p className="bos-mesaj">Bu tarihte randevu bulunmuyor.</p>}</>)}</Bekle>
  </>);
}

/** FR-18: telefonla/yüz yüze gelen randevuyu panelden ekle */
function ManuelRandevu({ tarih: ilkTarih, bitti }) {
  const { ayar, modalKapat, toast } = useUyg();
  const [hizmetler, setHizmetler] = useState([]); const [uzmanlar, setUzmanlar] = useState([]); const [slotlar, setSlotlar] = useState(null);
  const [f, setF] = useState({ ad_soyad: '', telefon: '', hizmet: '', uzman: 0, tarih: ilkTarih < ayar.bugun ? ayar.bugun : ilkTarih, saat: '', note: '' });
  const [hata, setHata] = useState(''); const [mesgul, calistir] = useMesgul();
  const g = (d) => setF((o) => ({ ...o, ...d }));
  useEffect(() => { api('/services?pageSize=100').then((r) => setHizmetler(r.items)); }, []);
  useEffect(() => { if (!f.hizmet) return; api(`/experts?serviceIds=${f.hizmet}&pageSize=100`).then((r) => { setUzmanlar(r.items); g({ uzman: 0 }); }); }, [f.hizmet]);
  useEffect(() => {
    if (!f.hizmet || !f.tarih) { setSlotlar([]); return; }
    setSlotlar(null); api(`/availability?serviceIds=${f.hizmet}&expertId=${f.uzman}&date=${f.tarih}`).then((r) => { setSlotlar(r.slotlar); g({ saat: r.slotlar[0]?.saat || '' }); }).catch((e) => { setSlotlar([]); setHata(e.message); });
  }, [f.hizmet, f.uzman, f.tarih]);
  const gonder = (e) => {
    e.preventDefault(); setHata('');
    if (!f.ad_soyad.trim() || !f.telefon.trim() || !f.hizmet || !f.saat) return setHata('Lütfen zorunlu alanları doldurun.');
    calistir(async () => {
      try { await api('/admin/appointments', { metot: 'POST', govde: { ad_soyad: f.ad_soyad, telefon: f.telefon, serviceIds: [Number(f.hizmet)], expertId: Number(f.uzman), date: f.tarih, time: f.saat, note: f.note } }); modalKapat(true); toast('Randevu takvime eklendi.', 'basari'); bitti(); }
      catch (x) { setHata(x.message); }
    });
  };
  return (
    <form className="form" onSubmit={gonder} noValidate><p className="soluk">Telefonla veya salona gelerek randevu alan danışan için kayıt. Saat web sitesinde anında kapanır. Telefon kayıtlı bir üyeyle eşleşirse randevu o hesaba işlenir.</p><FormHata mesaj={hata} />
      <div className="iki-alan"><Alan etiket="Danışan Adı *" value={f.ad_soyad} onChange={(e) => g({ ad_soyad: e.target.value })} required /><Alan etiket="Telefon *" type="tel" placeholder="05XX XXX XX XX" value={f.telefon} onChange={(e) => g({ telefon: e.target.value })} required /></div>
      <label>Hizmet *<select value={f.hizmet} onChange={(e) => g({ hizmet: e.target.value })} required><option value="">Seçin…</option>{hizmetler.map((h) => <option key={h.hizmet_id} value={h.hizmet_id}>{h.hizmet_adi} ({h.sure_dk} dk)</option>)}</select></label>
      <div className="iki-alan"><label>Uzman<select value={f.uzman} disabled={!f.hizmet} onChange={(e) => g({ uzman: Number(e.target.value) })}><option value={0}>{f.hizmet ? 'Fark Etmez (en uygun uzman)' : 'Önce hizmet seçin'}</option>{uzmanlar.map((u) => <option key={u.uzman_id} value={u.uzman_id}>{u.ad_soyad}</option>)}</select></label>
        <Alan etiket="Tarih *" type="date" min={ayar.bugun} value={f.tarih} onChange={(e) => g({ tarih: e.target.value })} required /></div>
      <label>Saat *<select value={f.saat} disabled={!slotlar?.length} onChange={(e) => g({ saat: e.target.value })}>{slotlar === null ? <option>Yükleniyor…</option> : !f.hizmet ? <option>Önce hizmet ve tarih seçin</option> : slotlar.length ? slotlar.map((s) => <option key={s.saat}>{s.saat}</option>) : <option value="">Bu tarihte uygun saat yok</option>}</select></label>
      <label>Not (isteğe bağlı)<textarea rows={2} maxLength={1000} value={f.note} onChange={(e) => g({ note: e.target.value })} /></label>
      <div className="eylem-satiri"><button type="button" className="dugme ikincil" onClick={() => modalKapat()}>Vazgeç</button><button type="submit" className="dugme birincil" disabled={mesgul}>Takvime Ekle</button></div></form>
  );
}

/* ---------------------------------------------------------------- 2) uzman vardiya, mola, izin (FR-19) */
function Uzmanlar({ onBuro }) {
  const { modalAc } = useUyg(); const [yenile, setYenile] = useState(0);
  const d = useVeri(() => api('/admin/experts'), [yenile]);
  return <Bekle d={d}>{(l) => l.map((u) => <UzmanKart key={u.uzman_id} u={u} onBuro={onBuro} tazele={() => setYenile((n) => n + 1)} modalAc={modalAc} />)}</Bekle>;
}
function UzmanKart({ u, onBuro, tazele, modalAc }) {
  const { toast, ayar } = useUyg();
  const [gunler, setGunler] = useState(() => [1, 2, 3, 4, 5, 6, 7].map((g) => {
    const v = u.shifts.find((x) => x.gun === g), m = u.breaks.find((x) => x.gun === g);
    return { gun: g, calisiyor: !!v, b: v?.baslangic_saati || '09:30', s: v?.bitis_saati || '19:30', mb: m?.baslangic_saati || '', ms: m?.bitis_saati || '' };
  }));
  const [izin, setIzin] = useState({ bas: ayar.bugun, bit: ayar.bugun, aciklama: 'İzin' });
  const [hata, setHata] = useState('');
  const gd = (g, d) => setGunler((l) => l.map((x) => (x.gun === g ? { ...x, ...d } : x)));
  const kaydet = async (e) => {
    e.preventDefault(); setHata('');
    try {
      const r = await api(`/admin/experts/${u.uzman_id}/shifts`, { metot: 'PUT', govde: {
        shifts: gunler.filter((x) => x.calisiyor).map((x) => ({ gun: x.gun, baslangic_saati: x.b, bitis_saati: x.s })),
        breaks: gunler.filter((x) => x.calisiyor && x.mb && x.ms).map((x) => ({ gun: x.gun, baslangic_saati: x.mb, bitis_saati: x.ms })) } });
      toast(r.mesaj, 'basari');
    } catch (x) { setHata(x.message); }
  };
  const izinEkle = async (e) => {
    e.preventDefault();
    try { const r = await api(`/admin/experts/${u.uzman_id}/leaves`, { metot: 'POST', govde: { baslangic_tarihi: izin.bas, bitis_tarihi: izin.bit, aciklama: izin.aciklama } });
      toast(r.cakisan_randevu ? `${r.mesaj} Dikkat: bu döneme denk gelen ${r.cakisan_randevu} mevcut randevu var; danışanlarla görüşün.` : r.mesaj, r.cakisan_randevu ? 'hata' : 'basari'); tazele(); }
    catch (x) { toast(x.message, 'hata'); }
  };
  const izinSil = async (id) => { try { await api(`/admin/leaves/${id}`, { metot: 'DELETE' }); tazele(); } catch (x) { toast(x.message, 'hata'); } };
  return (
    <article className="kart kart-ic uzman-yonet">
      <div className="randevu-ust"><div><h2>{u.ad_soyad} {!u.aktif_mi && <span className="rozet durum-IptalEdildi">Pasif</span>}</h2><p className="soluk">{u.unvan} • {u.hizmet_idleri.length} hizmet</p></div>
        {!onBuro && <button className="dugme ikincil kucuk" onClick={() => modalAc(<UzmanDuzenle u={u} bitti={tazele} />, { baslik: `${u.ad_soyad} — Bilgiler`, genis: true })}>Bilgileri Düzenle</button>}</div>
      <div className="iki-sutun ust">
        <form className="vardiya-form" onSubmit={kaydet}><h3 className="mini-baslik">Haftalık Çalışma Saatleri ve Öğle Molası</h3><FormHata mesaj={hata} />
          {gunler.map((x) => (<div key={x.gun} className="vardiya-satir"><label className="onay"><input type="checkbox" checked={x.calisiyor} onChange={(e) => gd(x.gun, { calisiyor: e.target.checked })} /> <span>{GUN_ADI_ISO[x.gun]}</span></label>
            <input type="time" value={x.b} disabled={!x.calisiyor} onChange={(e) => gd(x.gun, { b: e.target.value })} aria-label={`${GUN_ADI_ISO[x.gun]} başlangıç`} /><span>–</span><input type="time" value={x.s} disabled={!x.calisiyor} onChange={(e) => gd(x.gun, { s: e.target.value })} aria-label={`${GUN_ADI_ISO[x.gun]} bitiş`} />
            <small className="soluk">mola</small><input type="time" value={x.mb} disabled={!x.calisiyor} onChange={(e) => gd(x.gun, { mb: e.target.value })} aria-label={`${GUN_ADI_ISO[x.gun]} mola başlangıç`} /><span>–</span><input type="time" value={x.ms} disabled={!x.calisiyor} onChange={(e) => gd(x.gun, { ms: e.target.value })} aria-label={`${GUN_ADI_ISO[x.gun]} mola bitiş`} /></div>))}
          <button type="submit" className="dugme birincil kucuk">Çalışma Saatlerini Kaydet</button></form>
        <div><form className="izin-form" onSubmit={izinEkle}><h3 className="mini-baslik">İzin / Rapor (tarih aralığı)</h3>
          <div className="iki-alan"><Alan etiket="Başlangıç" type="date" min={ayar.bugun} value={izin.bas} onChange={(e) => setIzin({ ...izin, bas: e.target.value, bit: e.target.value > izin.bit ? e.target.value : izin.bit })} required />
            <Alan etiket="Bitiş" type="date" min={izin.bas} value={izin.bit} onChange={(e) => setIzin({ ...izin, bit: e.target.value })} required /></div>
          <label>Neden<select value={izin.aciklama} onChange={(e) => setIzin({ ...izin, aciklama: e.target.value })}><option>İzin</option><option>Yıllık İzin</option><option>Rapor</option><option>Diğer</option></select></label>
          <p className="soluk"><small>Seçilen tarih aralığındaki tüm günler uzman için kapanır.</small></p>
          <button type="submit" className="dugme ikincil kucuk">İzin Ekle</button></form>
          <details className="sss"><summary>Yaklaşan izinler ({u.leaves.length})</summary><ul className="blok-liste">{u.leaves.map((i) => <li key={i.izin_id}>{tarihTR(i.baslangic_tarihi)} – {tarihTR(i.bitis_tarihi)} • {i.aciklama} <button className="baglanti-dugme" onClick={() => izinSil(i.izin_id)} aria-label="İzni sil">Sil</button></li>)}{!u.leaves.length && <li className="soluk">İzin yok</li>}</ul></details></div></div>
    </article>
  );
}
function UzmanDuzenle({ u, bitti }) {
  const { modalKapat, toast, kategoriler } = useUyg(); const [hizmetler, setHizmetler] = useState([]); const [hata, setHata] = useState('');
  const [f, setF] = useState({ unvan: u.unvan, deneyim_yili: u.deneyim_yili, aktif_mi: !!u.aktif_mi, biyografi: u.biyografi || '', sertifikalar: u.sertifikalar || '', uzmanlik_alanlari: u.uzmanlik_alanlari || '', hizmet_idleri: u.hizmet_idleri });
  useEffect(() => { api('/services?pageSize=100').then((r) => setHizmetler(r.items)); }, []);
  const g = (d) => setF((o) => ({ ...o, ...d }));
  const kaydet = async (e) => { e.preventDefault(); try { await api(`/admin/experts/${u.uzman_id}`, { metot: 'PUT', govde: { ...f, deneyim_yili: Number(f.deneyim_yili) } }); modalKapat(true); toast('Uzman bilgileri güncellendi.', 'basari'); bitti(); } catch (x) { setHata(x.message); } };
  return (
    <form className="form" onSubmit={kaydet} noValidate><FormHata mesaj={hata} /><Alan etiket="Unvan" value={f.unvan} maxLength={120} required onChange={(e) => g({ unvan: e.target.value })} />
      <div className="iki-alan"><Alan etiket="Deneyim (yıl)" type="number" min="0" value={f.deneyim_yili} onChange={(e) => g({ deneyim_yili: e.target.value })} /><label className="onay alt"><input type="checkbox" checked={f.aktif_mi} onChange={(e) => g({ aktif_mi: e.target.checked })} /> <span>Aktif (sitede listelenir, randevu alabilir)</span></label></div>
      <Alan etiket="Uzmanlık alanları (virgülle)" value={f.uzmanlik_alanlari} maxLength={300} onChange={(e) => g({ uzmanlik_alanlari: e.target.value })} />
      <label>Biyografi<textarea rows={2} maxLength={800} value={f.biyografi} onChange={(e) => g({ biyografi: e.target.value })} /></label>
      <label>Mesleki sertifikalar<textarea rows={2} maxLength={400} value={f.sertifikalar} onChange={(e) => g({ sertifikalar: e.target.value })} /></label>
      <fieldset className="alan-grubu"><legend>Uygulayabildiği hizmetler</legend>{kategoriler.map((k) => (<div key={k.kategori_id}><p className="mini-baslik">{k.kisa_ad}</p><div className="onay-izgara">{hizmetler.filter((h) => h.kategori_id === k.kategori_id).map((h) => (
        <label key={h.hizmet_id} className="onay"><input type="checkbox" checked={f.hizmet_idleri.includes(h.hizmet_id)} onChange={(e) => g({ hizmet_idleri: e.target.checked ? [...f.hizmet_idleri, h.hizmet_id] : f.hizmet_idleri.filter((x) => x !== h.hizmet_id) })} /> <span>{h.hizmet_adi}</span></label>))}</div></div>))}</fieldset>
      <div className="eylem-satiri"><button type="button" className="dugme ikincil" onClick={() => modalKapat()}>Vazgeç</button><button type="submit" className="dugme birincil">Kaydet</button></div></form>
  );
}

/* ---------------------------------------------------------------- 3) hizmet, fiyat, SSS (FR-20) */
function Hizmetler() {
  const { modalAc, onayla, toast, kategoriler } = useUyg(); const [yenile, setYenile] = useState(0); const tazele = () => setYenile((n) => n + 1);
  const d = useVeri(() => api('/admin/services'), [yenile]);
  const pasif = async (h) => { if (!(await onayla('Hizmeti pasife al', 'Hizmet sitede görünmez ve yeni randevuya kapanır. Geçmiş randevular etkilenmez (silinmez).', 'Pasife Al'))) return; try { await api(`/admin/services/${h.hizmet_id}`, { metot: 'DELETE' }); toast('Hizmet pasife alındı.', 'basari'); } catch (x) { toast(x.message, 'hata'); } tazele(); };
  return (
    <Bekle d={d}>{(liste) => (<>
      <div className="arac-cubugu"><p className="soluk">Fiyat veya süre değişikliği yalnızca <strong>yeni</strong> randevulara yansır; mevcut randevuların tutarı değişmez.</p>
        <button className="dugme birincil" onClick={() => modalAc(<HizmetFormu h={null} bitti={tazele} />, { baslik: 'Yeni Hizmet', genis: true })}>+ Yeni Hizmet</button></div>
      <table className="tablo"><thead><tr><th>Kategori</th><th>Hizmet</th><th>Süre</th><th>Fiyat</th><th>Durum</th><th>İşlem</th></tr></thead><tbody>{liste.map((h) => (
        <tr key={h.hizmet_id} className={h.aktif_mi ? '' : 'pasif'}><td data-label="Kategori">{katKisa(kategoriler, h.kategori_id)}</td><td data-label="Hizmet"><strong>{h.hizmet_adi}</strong>{!!h.one_cikan_mi && <> <span className="etiket">öne çıkan</span></>}</td>
          <td data-label="Süre">{h.sure_dk} dk</td><td data-label="Fiyat">{tl(h.fiyat)}</td><td data-label="Durum">{h.aktif_mi ? <span className="rozet durum-Onaylandi">Aktif</span> : <span className="rozet durum-IptalEdildi">Pasif</span>}</td>
          <td data-label="İşlem" className="eylemler"><button className="dugme ikincil kucuk" onClick={() => modalAc(<HizmetFormu h={h} bitti={tazele} />, { baslik: h.hizmet_adi, genis: true })}>Düzenle</button>{!!h.aktif_mi && <button className="dugme tehlike kucuk" onClick={() => pasif(h)}>Pasife Al</button>}</td></tr>))}</tbody></table></>)}</Bekle>
  );
}
function HizmetFormu({ h, bitti }) {
  const { modalKapat, toast, kategoriler } = useUyg(); const yeni = !h; const [hata, setHata] = useState(''); const [mesgul, calistir] = useMesgul();
  const [f, setF] = useState(() => ({ kategori_id: h?.kategori_id || kategoriler[0]?.kategori_id, hizmet_adi: h?.hizmet_adi || '', aciklama: h?.aciklama || '', cihaz_bilgisi: h?.cihaz_bilgisi || '', onerilen_seans: h?.onerilen_seans ?? 1,
    islem_oncesi_sonrasi: h?.islem_oncesi_sonrasi || '', sure_dk: h?.sure_dk ?? 60, fiyat: h?.fiyat ?? '', one_cikan_mi: !!h?.one_cikan_mi, aktif_mi: h ? !!h.aktif_mi : true, sss: h?.sss || [] }));
  const g = (d) => setF((o) => ({ ...o, ...d }));
  const sss = (i, d) => g({ sss: f.sss.map((s, j) => (j === i ? { ...s, ...d } : s)) });
  const gonder = (e) => {
    e.preventDefault(); setHata('');
    calistir(async () => { try {
      const govde = { ...f, kategori_id: Number(f.kategori_id), sure_dk: Number(f.sure_dk), fiyat: Number(f.fiyat), onerilen_seans: Number(f.onerilen_seans) };
      await api(yeni ? '/admin/services' : `/admin/services/${h.hizmet_id}`, { metot: yeni ? 'POST' : 'PATCH', govde }); modalKapat(true); toast('Hizmet kaydedildi.', 'basari'); bitti(); } catch (x) { setHata(x.message); } });
  };
  return (
    <form className="form" onSubmit={gonder} noValidate><FormHata mesaj={hata} />
      <div className="iki-alan"><label>Kategori *<select value={f.kategori_id} onChange={(e) => g({ kategori_id: e.target.value })}>{kategoriler.map((k) => <option key={k.kategori_id} value={k.kategori_id}>{k.kategori_adi}</option>)}</select></label>
        <Alan etiket="Hizmet adı *" value={f.hizmet_adi} maxLength={120} required onChange={(e) => g({ hizmet_adi: e.target.value })} /></div>
      <label>Açıklama<textarea rows={2} maxLength={1000} value={f.aciklama} onChange={(e) => g({ aciklama: e.target.value })} /></label>
      <div className="iki-alan"><Alan etiket="Cihaz / teknoloji" value={f.cihaz_bilgisi} maxLength={200} onChange={(e) => g({ cihaz_bilgisi: e.target.value })} /><Alan etiket="Önerilen seans sayısı" type="number" min="1" value={f.onerilen_seans} onChange={(e) => g({ onerilen_seans: e.target.value })} /></div>
      <label>İşlem öncesi / sonrası kurallar<textarea rows={2} maxLength={1000} value={f.islem_oncesi_sonrasi} onChange={(e) => g({ islem_oncesi_sonrasi: e.target.value })} /></label>
      <div className="iki-alan"><Alan etiket="Süre (dk) *" type="number" min="1" value={f.sure_dk} required onChange={(e) => g({ sure_dk: e.target.value })} /><Alan etiket="Fiyat (₺) *" type="number" min="0" step="0.01" value={f.fiyat} required onChange={(e) => g({ fiyat: e.target.value })} /></div>
      <div className="iki-alan"><label className="onay"><input type="checkbox" checked={f.one_cikan_mi} onChange={(e) => g({ one_cikan_mi: e.target.checked })} /> <span>Anasayfada öne çıkar</span></label><label className="onay"><input type="checkbox" checked={f.aktif_mi} onChange={(e) => g({ aktif_mi: e.target.checked })} /> <span>Aktif</span></label></div>
      <fieldset className="alan-grubu"><legend>Sıkça Sorulan Sorular</legend>{f.sss.map((s, i) => <div key={i} className="sss-satir"><input placeholder="Soru" value={s.soru} maxLength={200} onChange={(e) => sss(i, { soru: e.target.value })} /><input placeholder="Cevap" value={s.cevap} maxLength={1000} onChange={(e) => sss(i, { cevap: e.target.value })} /><button type="button" className="baglanti-dugme" onClick={() => g({ sss: f.sss.filter((_, j) => j !== i) })}>Sil</button></div>)}
        <button type="button" className="dugme ikincil kucuk" onClick={() => g({ sss: [...f.sss, { soru: '', cevap: '' }] })}>+ Soru Ekle</button></fieldset>
      <div className="eylem-satiri"><button type="button" className="dugme ikincil" onClick={() => modalKapat()}>Vazgeç</button><button type="submit" className="dugme birincil" disabled={mesgul}>{yeni ? 'Hizmeti Ekle' : 'Kaydet'}</button></div></form>
  );
}

/* ---------------------------------------------------------------- 4) kampanya ve KVKK kontrollü galeri (FR-21) */
function Kampanya() {
  const { ayar, modalAc, onayla, toast } = useUyg(); const [yenile, setYenile] = useState(0); const tazele = () => setYenile((n) => n + 1);
  const d = useVeri(async () => { const [k, g] = await Promise.all([api('/admin/campaigns'), api('/admin/gallery')]); return { k, g }; }, [yenile]);
  const hata = (x) => toast(x.message, 'hata');
  return (
    <Bekle d={d}>{({ k: kamp, g: galeri }) => (<>
      <div className="arac-cubugu"><h2>Kampanyalar</h2><button className="dugme birincil" onClick={() => modalAc(<KampanyaFormu k={null} bitti={tazele} />, { baslik: 'Yeni Kampanya' })}>+ Yeni Kampanya</button></div>
      <table className="tablo"><thead><tr><th>Başlık</th><th>Avantaj</th><th>Tarih aralığı</th><th>Durum</th><th>İşlem</th></tr></thead><tbody>{kamp.map((k) => { const yayinda = k.aktif_mi && k.baslangic_tarihi <= ayar.bugun && k.bitis_tarihi >= ayar.bugun; return (
        <tr key={k.kampanya_id} className={k.aktif_mi ? '' : 'pasif'}><td data-label="Başlık"><strong>{k.kampanya_adi}</strong></td><td data-label="Avantaj">{k.indirim_orani ? `%${k.indirim_orani} indirim` : `Paket ${tl(k.paket_fiyati)}`}</td>
          <td data-label="Tarih">{tarihTR(k.baslangic_tarihi)} – {tarihTR(k.bitis_tarihi)}</td><td data-label="Durum">{yayinda ? <span className="rozet durum-Onaylandi">Yayında</span> : <span className="rozet durum-IptalEdildi">Yayında değil</span>}</td>
          <td data-label="İşlem" className="eylemler"><button className="dugme ikincil kucuk" onClick={() => modalAc(<KampanyaFormu k={k} bitti={tazele} />, { baslik: 'Kampanyayı Düzenle' })}>Düzenle</button>
            {!!k.aktif_mi && <button className="dugme tehlike kucuk" onClick={async () => { try { await api(`/admin/campaigns/${k.kampanya_id}`, { metot: 'DELETE' }); tazele(); } catch (x) { hata(x); } }}>Pasife Al</button>}</td></tr>); })}</tbody></table>
      <div className="arac-cubugu"><h2>Öncesi / Sonrası Galerisi</h2><button className="dugme birincil" onClick={() => modalAc(<GaleriFormu bitti={tazele} />, { baslik: 'Yeni Öncesi / Sonrası Görseli' })}>+ Yeni Görsel</button></div>
      <p className="soluk">Müşteriden yazılı KVKK ve yayın onayı alınmamış görseller yayınlanamaz.</p>
      <div className="izgara dort galeri-yonet">{galeri.length ? galeri.map((g) => (<figure key={g.gorsel_id} className={`kart ${g.aktif_mi ? '' : 'pasif'}`}><div className="mini-cift"><Resim src={g.once_resim} alt="Öncesi" /><Resim src={g.sonra_resim} alt="Sonrası" /></div>
        <figcaption>{g.kategori_adi} {g.aktif_mi ? <button className="baglanti-dugme" onClick={async () => { if (await onayla('Görseli kaldır', 'Görsel sitede artık gösterilmeyecek.', 'Kaldır')) { try { await api(`/admin/gallery/${g.gorsel_id}`, { metot: 'DELETE' }); tazele(); } catch (x) { hata(x); } } }}>Yayından kaldır</button> : <span className="rozet durum-IptalEdildi">Kaldırıldı</span>}</figcaption></figure>)) : <p className="bos-mesaj">Henüz görsel yok.</p>}</div></>)}</Bekle>
  );
}
function KampanyaFormu({ k, bitti }) {
  const { ayar, modalKapat, toast } = useUyg(); const yeni = !k; const [hata, setHata] = useState('');
  const [f, setF] = useState(() => ({ kampanya_adi: k?.kampanya_adi || '', icerik_aciklamasi: k?.icerik_aciklamasi || '', indirim_orani: k?.indirim_orani ?? '', paket_fiyati: k?.paket_fiyati ?? '', baslangic_tarihi: k?.baslangic_tarihi || ayar.bugun, bitis_tarihi: k?.bitis_tarihi || gunEkle(ayar.bugun, 30), aktif_mi: k ? !!k.aktif_mi : true }));
  const g = (d) => setF((o) => ({ ...o, ...d }));
  const gonder = async (e) => { e.preventDefault(); try { await api(yeni ? '/admin/campaigns' : `/admin/campaigns/${k.kampanya_id}`, { metot: yeni ? 'POST' : 'PATCH', govde: { ...f, indirim_orani: f.indirim_orani === '' ? null : Number(f.indirim_orani), paket_fiyati: f.paket_fiyati === '' ? null : Number(f.paket_fiyati) } }); modalKapat(true); toast('Kampanya kaydedildi.', 'basari'); bitti(); } catch (x) { setHata(x.message); } };
  return (
    <form className="form" onSubmit={gonder} noValidate><FormHata mesaj={hata} /><Alan etiket="Başlık *" value={f.kampanya_adi} maxLength={120} required onChange={(e) => g({ kampanya_adi: e.target.value })} />
      <label>İçerik açıklaması<textarea rows={2} maxLength={600} value={f.icerik_aciklamasi} onChange={(e) => g({ icerik_aciklamasi: e.target.value })} /></label>
      <div className="iki-alan"><Alan etiket="İndirim oranı (%)" type="number" min="0" max="100" step="0.5" value={f.indirim_orani} onChange={(e) => g({ indirim_orani: e.target.value })} /><Alan etiket="veya Paket tutarı (₺)" type="number" min="0" step="0.01" value={f.paket_fiyati} onChange={(e) => g({ paket_fiyati: e.target.value })} /></div>
      <p className="soluk">İndirim oranı tüm randevu tutarına uygulanır. Paket tutarı, “Özel Konsept ve Gelin Paketleri” hizmeti seçildiğinde toplam tutar olur.</p>
      <div className="iki-alan"><Alan etiket="Başlangıç *" type="date" value={f.baslangic_tarihi} required onChange={(e) => g({ baslangic_tarihi: e.target.value })} /><Alan etiket="Bitiş *" type="date" value={f.bitis_tarihi} required onChange={(e) => g({ bitis_tarihi: e.target.value })} /></div>
      <label className="onay"><input type="checkbox" checked={f.aktif_mi} onChange={(e) => g({ aktif_mi: e.target.checked })} /> <span>Aktif (süresi dolunca otomatik pasife alınır)</span></label>
      <div className="eylem-satiri"><button type="button" className="dugme ikincil" onClick={() => modalKapat()}>Vazgeç</button><button type="submit" className="dugme birincil">{yeni ? 'Yayınla' : 'Kaydet'}</button></div></form>
  );
}
function GaleriFormu({ bitti }) {
  const { kategoriler, modalKapat, toast } = useUyg(); const [hata, setHata] = useState(''); const [mesgul, calistir] = useMesgul(); const [onay, setOnay] = useState(false);
  const [kat, setKat] = useState(kategoriler[0]?.kategori_id);
  const gonder = (e) => {
    e.preventDefault(); setHata(''); const fm = e.currentTarget;
    if (!onay) return setHata('Müşteriden yazılı KVKK ve yayın onam formu alındığını onaylamadan görsel yayınlanamaz.');
    if (!fm.once.files[0] || !fm.sonra.files[0]) return setHata('Öncesi ve sonrası görsellerini seçin.');
    calistir(async () => { try {
      const yukle = async (dosya) => { const fd = new FormData(); fd.append('dosya', dosya); return (await api('/admin/gallery/upload', { metot: 'POST', form: fd })).url; };
      const [once, sonra] = [await yukle(fm.once.files[0]), await yukle(fm.sonra.files[0])];
      await api('/admin/gallery', { metot: 'POST', govde: { kategori_id: Number(kat), once_resim: once, sonra_resim: sonra, musteri_yayin_onayi: true } });
      modalKapat(true); toast('Görsel yayına alındı.', 'basari'); bitti(); } catch (x) { setHata(x.message); } });
  };
  return (
    <form className="form" onSubmit={gonder} noValidate><FormHata mesaj={hata} />
      <label>Kategori *<select value={kat} onChange={(e) => setKat(e.target.value)}>{kategoriler.map((k) => <option key={k.kategori_id} value={k.kategori_id}>{k.kategori_adi}</option>)}</select></label>
      <div className="iki-alan"><label>Öncesi görseli * <small className="soluk">(JPG/PNG/WebP, en çok 5 MB)</small><input type="file" name="once" accept="image/jpeg,image/png,image/webp" required /></label>
        <label>Sonrası görseli *<input type="file" name="sonra" accept="image/jpeg,image/png,image/webp" required /></label></div>
      <label className="onay kvkk-kutu"><input type="checkbox" checked={onay} onChange={(e) => setOnay(e.target.checked)} /> <span><strong>Müşteriden yazılı KVKK ve yayın onam formu alınmıştır.</strong> (Zorunlu — işaretlenmeden görsel yayınlanamaz.)</span></label>
      <div className="eylem-satiri"><button type="button" className="dugme ikincil" onClick={() => modalKapat()}>Vazgeç</button><button type="submit" className="dugme birincil" disabled={mesgul}>Yayına Al</button></div></form>
  );
}

/* ---------------------------------------------------------------- 5) üye-işlem analizi (US-15) ve üyeler */
function Analiz() {
  const { ayar, onayla, toast } = useUyg(); const [yenile, setYenile] = useState(0);
  const [ar, setAr] = useState({ bas: gunEkle(ayar.bugun, -90), bit: gunEkle(ayar.bugun, 90) }); const [girdi, setGirdi] = useState(ar);
  const d = useVeri(async () => { const [a, u] = await Promise.all([api(`/admin/analytics/services?from=${ar.bas}&to=${ar.bit}`), api('/admin/members')]); return { a, u }; }, [ar, yenile]);
  const uyeDurum = async (u) => {
    const pasif = !!u.aktif_mi;
    if (pasif && !(await onayla('Hesabı pasife al', 'Üye giriş yapamaz ve yaklaşan randevuları iptal edilir (saatler takvime geri açılır).', 'Pasife Al'))) return;
    try { await api(`/admin/members/${u.kullanici_id}`, { metot: 'PATCH', govde: { aktif_mi: !pasif } }); toast('Hesap güncellendi.', 'basari'); } catch (x) { toast(x.message, 'hata'); }
    setYenile((n) => n + 1);
  };
  return (<>
    <form className="arac-cubugu" onSubmit={(e) => { e.preventDefault(); setAr(girdi); }}><div className="tarih-gez"><Alan etiket="Başlangıç " type="date" value={girdi.bas} onChange={(e) => setGirdi({ ...girdi, bas: e.target.value })} /><Alan etiket="Bitiş " type="date" value={girdi.bit} onChange={(e) => setGirdi({ ...girdi, bit: e.target.value })} /><button className="dugme ikincil kucuk" type="submit">Raporu Getir</button></div></form>
    <Bekle d={d}>{({ a, u: uyeler }) => {
      const enCok = a.en_cok.length ? a.en_cok[0].adet : 1; const grup = {};
      a.uye_islem.forEach((x) => { (grup[x.kullanici_id] ||= { ad: x.ad_soyad, tel: x.telefon, kalemler: [] }).kalemler.push(x); });
      return (<>
        {a.veri_var ? <div className="iki-sutun"><div className="kart kart-ic"><h2>En Çok Talep Gören Hizmetler</h2><ol className="cubuk-liste">{a.en_cok.map((x) => <li key={x.hizmet_adi}><span>{x.hizmet_adi} <small>({x.uye_sayisi} üye)</small></span><div className="cubuk"><i style={{ width: `${Math.round(100 * x.adet / enCok)}%` }} /></div><strong>{x.adet}</strong></li>)}</ol>
          <p className="soluk">Kampanya planlamak için en çok talep gören hizmetleri ve bu hizmetleri tercih eden üyeleri kullanabilirsiniz.</p></div>
          <div className="kart kart-ic"><h2>Üye – İşlem Geçmişi</h2><ul className="uye-islem">{Object.entries(grup).map(([id, x]) => <li key={id}><strong>{x.ad}</strong> <small>{x.tel}</small><br />{x.kalemler.map((k) => <span key={k.hizmet_adi} className="etiket">{k.hizmet_adi} ×{k.adet} </span>)}</li>)}</ul></div></div>
          : <p className="bos-mesaj">Seçilen aralıkta analiz edilecek veri bulunamadı.</p>}
        <h2 className="mini-baslik">Üyeler</h2><table className="tablo"><thead><tr><th>Üye</th><th>İletişim</th><th>Randevu</th><th>Gelmedi</th><th>Durum</th><th>İşlem</th></tr></thead><tbody>{uyeler.map((m) => (
          <tr key={m.kullanici_id} className={m.aktif_mi ? '' : 'pasif'}><td data-label="Üye"><strong>{m.ad_soyad}</strong></td><td data-label="İletişim">{m.telefon}<br /><small>{m.eposta}</small></td><td data-label="Randevu">{m.randevu_sayisi}</td>
            <td data-label="Gelmedi" className={m.gelmedi_sayisi >= 2 ? 'uyari-metin' : ''}>{m.gelmedi_sayisi || 0}</td><td data-label="Durum">{m.aktif_mi ? <span className="rozet durum-Onaylandi">Aktif</span> : <span className="rozet durum-IptalEdildi">Pasif</span>}</td>
            <td data-label="İşlem" className="eylemler"><button className={`dugme ${m.aktif_mi ? 'tehlike' : 'ikincil'} kucuk`} onClick={() => uyeDurum(m)}>{m.aktif_mi ? 'Pasife Al' : 'Aktifleştir'}</button></td></tr>))}</tbody></table></>);
    }}</Bekle>
  </>);
}

/* ---------------------------------------------------------------- 6) uyarılar (FR-24), gelen mesajlar, denetim kaydı */
function Uyarilar({ onBuro }) {
  const { toast } = useUyg(); const [yenile, setYenile] = useState(0);
  const d = useVeri(async () => { const [b, m] = await Promise.all([api('/admin/notifications'), api('/admin/messages')]); return { b, m }; }, [yenile]);
  const tekrar = async (id) => { try { await api(`/admin/notifications/${id}/retry`, { metot: 'POST' }); toast('Mesaj yeniden kuyruğa alındı.', 'basari'); } catch (x) { toast(x.message, 'hata'); } setTimeout(() => setYenile((n) => n + 1), 600); };
  return (
    <Bekle d={d}>{({ b, m }) => {
      const basarisiz = b.filter((x) => x.durum === 'Basarisiz'), bekleyen = b.filter((x) => x.durum === 'Bekliyor');
      return (<>
        <h2>Gönderilemeyen Mesajlar {basarisiz.length > 0 && <span className="rozet durum-IptalEdildi">{basarisiz.length}</span>}</h2>
        {basarisiz.length ? <><p className="uyari-kutu">Bu mesajlar 3 denemede de gönderilemedi. Lütfen danışanı telefonla bilgilendirin; servis düzeldiyse “Tekrar Dene”yi kullanın.</p>
          <table className="tablo"><thead><tr><th>Ref</th><th>Tür</th><th>Telefon</th><th>Mesaj</th><th>İşlem</th></tr></thead><tbody>{basarisiz.map((x) => <tr key={x.bildirim_id}><td data-label="Ref">{x.referans_kodu}</td><td data-label="Tür">{x.bildirim_turu}</td><td data-label="Telefon">{x.alici_telefon}</td><td data-label="Mesaj"><small>{x.mesaj}</small></td><td data-label="İşlem" className="eylemler"><button className="dugme ikincil kucuk" onClick={() => tekrar(x.bildirim_id)}>Tekrar Dene</button></td></tr>)}</tbody></table></>
          : <p className="bos-mesaj">Gönderilemeyen mesaj yok.</p>}
        {bekleyen.length > 0 && <p className="soluk">{bekleyen.length} mesaj yeniden deneme kuyruğunda bekliyor.</p>}
        <h2 className="mini-baslik">İletişim Formundan Gelen Mesajlar</h2>
        {m.length ? <ul className="mesaj-liste">{m.map((x) => <li key={x.mesaj_id} className="kart kart-ic"><strong>{x.ad_soyad}</strong> • <a href={`tel:${x.telefon}`}>{x.telefon}</a> <small className="soluk">{x.olusturma_tarihi}</small><p>{x.mesaj}</p></li>)}</ul> : <p className="bos-mesaj">Henüz mesaj yok.</p>}
        {!onBuro && <DenetimKaydi />}</>);
    }}</Bekle>
  );
}
function DenetimKaydi() {
  const d = useVeri(() => api('/admin/audit-log?pageSize=25'));
  return (<><h2 className="mini-baslik">Denetim Kaydı (son 25 işlem)</h2>
    <Bekle d={d}>{(v) => <table className="tablo"><thead><tr><th>Zaman</th><th>Kullanıcı</th><th>İşlem</th><th>Kaynak</th></tr></thead><tbody>{v.items.map((x) => <tr key={x.denetim_id}><td data-label="Zaman">{x.olusturma_tarihi}</td><td data-label="Kullanıcı">{x.ad_soyad || '—'}</td><td data-label="İşlem">{x.islem}</td><td data-label="Kaynak">{x.kaynak_turu} {x.kaynak_id ?? ''}</td></tr>)}</tbody></table>}</Bekle></>);
}
