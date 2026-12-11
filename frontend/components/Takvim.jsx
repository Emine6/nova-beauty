'use client';
import { useCallback, useEffect, useState } from 'react';
import { AYLAR, isoTarih, tarihUzun } from '@/lib/yardim';
import { useUyg } from '@/components/Uygulama';

/** Ay takvimi + saat seçici. Hem randevu sihirbazı hem erteleme penceresi kullanır.
 *  gunlerGetir(ay) -> {tarih: true/false}   saatlerGetir(tarih) -> [{saat, uzman_id}] */
export default function Takvim({ gunlerGetir, saatlerGetir, tarih, saat, onSec }) {
  const { ayar, toast } = useUyg();
  const bugun = ayar.bugun;
  const [ay, setAy] = useState((tarih || bugun).slice(0, 7));
  const [gunler, setGunler] = useState({});
  const [slotlar, setSlotlar] = useState(null);

  const ayGez = (n) => { const d = new Date(ay + '-01T12:00:00'); d.setMonth(d.getMonth() + n); return isoTarih(d).slice(0, 7); };
  const ilkAy = bugun.slice(0, 7);
  const sonAy = (() => { const d = new Date(bugun + 'T12:00:00'); d.setMonth(d.getMonth() + 3); return isoTarih(d).slice(0, 7); })();

  useEffect(() => { let iptal = false; gunlerGetir(ay).then((r) => !iptal && setGunler(r.gunler)).catch((h) => { if (!iptal) { toast(h.message, 'hata'); setGunler({}); } }); return () => { iptal = true; }; }, [ay]); // eslint-disable-line
  const saatYukle = useCallback((t) => { setSlotlar(null); saatlerGetir(t).then((r) => setSlotlar(r.slotlar)).catch((h) => { toast(h.message, 'hata'); setSlotlar([]); }); }, []); // eslint-disable-line
  useEffect(() => { if (tarih) saatYukle(tarih); }, [tarih]); // eslint-disable-line

  const [y, m] = ay.split('-').map(Number);
  const bosluk = (new Date(y, m - 1, 1).getDay() + 6) % 7;     // hafta Pazartesi'den başlar
  const gunSayisi = new Date(y, m, 0).getDate();
  return (
    <div>
      <div className="takvim-ust">
        <button type="button" className="dugme ikincil kucuk" disabled={ay <= ilkAy} aria-label="Önceki ay" onClick={() => setAy(ayGez(-1))}>‹</button>
        <strong aria-live="polite">{AYLAR[m - 1]} {y}</strong>
        <button type="button" className="dugme ikincil kucuk" disabled={ay >= sonAy} aria-label="Sonraki ay" onClick={() => setAy(ayGez(1))}>›</button>
      </div>
      <div className="takvim-baslik" aria-hidden="true">{['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz'].map((x) => <span key={x}>{x}</span>)}</div>
      <div className="takvim-izgara">
        {Array.from({ length: bosluk }, (_, i) => <span key={`b${i}`} />)}
        {Array.from({ length: gunSayisi }, (_, i) => {
          const iso = `${ay}-${String(i + 1).padStart(2, '0')}`; const acik = gunler[iso] === true;
          return <button key={iso} type="button" className={`takvim-gun${iso === tarih ? ' secili' : ''}${iso === bugun ? ' bugun' : ''}`} disabled={!acik}
            aria-label={`${tarihUzun(iso)}${acik ? '' : ' (uygun değil)'}`} aria-pressed={iso === tarih ? true : undefined} onClick={() => onSec({ tarih: iso, saat: null })}>{i + 1}</button>;
        })}
      </div>
      <div className="takvim-ipucu">Pasif günler kapalı, geçmiş veya dolu günlerdir.</div>
      <div className="saatler" aria-live="polite">
        {!tarih ? <span className="soluk">Önce bir gün seçin.</span>
          : slotlar === null ? <span className="soluk">Saatler yükleniyor…</span>
          : !slotlar.length ? <p className="bos-mesaj">Bu tarih için uygun saat dilimi bulunmamaktadır. Lütfen başka bir gün seçin.</p>
          : (<><div className="saat-izgara" role="group" aria-label="Müsait saatler">
              {slotlar.map((s) => <button key={s.saat} type="button" className={`saat${s.saat === saat ? ' secili' : ''}`} aria-pressed={s.saat === saat} onClick={() => onSec({ tarih, saat: s.saat, uzman_id: s.uzman_id })}>{s.saat}</button>)}</div>
            <div className="lejant"><span><i className="nokta musait" /> Müsait</span><span><i className="nokta secili" /> Seçili</span></div></>)}
      </div>
    </div>
  );
}
