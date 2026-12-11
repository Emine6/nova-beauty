import Link from 'next/link';
export const metadata = { title: 'Sayfa bulunamadı | Nova Beauty' };
export default function Bulunamadi() {
  return <section className="bolum dar merkez"><h1>Sayfa bulunamadı</h1><p>Aradığınız sayfa mevcut değil.</p><Link className="dugme birincil" href="/">Ana Sayfa</Link></section>;
}
