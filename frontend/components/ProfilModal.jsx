'use client';
import { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { FormHata, ROL_ADI, Yukleniyor } from '@/lib/yardim';
import { useUyg } from '@/components/Uygulama';

export default function ProfilModal() {
  const { setKullanici, modalKapat, toast } = useUyg();
  const [k, setK] = useState(null);
  const [hata, setHata] = useState('');
  const [mesgul, setMesgul] = useState(false);
  useEffect(() => { api('/users/me').then((r) => setK(r.kullanici)).catch((e) => { toast(e.message, 'hata'); modalKapat(); }); }, []); // eslint-disable-line

  if (!k) return <Yukleniyor />;
  const kaydet = async (e) => {
    e.preventDefault(); setHata('');
    const v = Object.fromEntries(new FormData(e.currentTarget).entries());
    if (!v.ad_soyad.trim() || !v.eposta.trim() || !v.telefon.trim()) return setHata('Ad, e-posta ve telefon boş bırakılamaz.');
    const govde = { ad_soyad: v.ad_soyad, eposta: v.eposta, telefon: v.telefon };
    if (v.yeni_parola) { govde.mevcut_parola = v.mevcut_parola; govde.yeni_parola = v.yeni_parola; }
    setMesgul(true);
    try { const r = await api('/users/me', { metot: 'PATCH', govde }); setKullanici(r.kullanici); modalKapat(true); toast(r.mesaj || 'Profiliniz güncellendi.', 'basari'); }
    catch (x) { setHata(x.message); setMesgul(false); }
  };
  return (
    <form className="form" onSubmit={kaydet} noValidate>
      <p className="soluk">Hesap türü: <strong>{ROL_ADI[k.rol] || k.rol}</strong></p>
      <label>Ad Soyad<input name="ad_soyad" defaultValue={k.ad_soyad} maxLength={80} required /></label>
      <label>E-posta<input name="eposta" type="email" defaultValue={k.eposta} autoComplete="email" required /></label>
      <label>Cep Telefonu<input name="telefon" type="tel" defaultValue={k.telefon} autoComplete="tel" required /></label>
      <details className="sss"><summary>Parolamı değiştirmek istiyorum</summary>
        <label>Mevcut Parola<input name="mevcut_parola" type="password" autoComplete="current-password" /></label>
        <label>Yeni Parola<input name="yeni_parola" type="password" minLength={8} autoComplete="new-password" placeholder="En az 8 karakter" /></label></details>
      <FormHata mesaj={hata} />
      <button className="dugme birincil" type="submit" disabled={mesgul}>Değişiklikleri Kaydet</button>
    </form>
  );
}
