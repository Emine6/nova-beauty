import './globals.css';
import Uygulama from '@/components/Uygulama';

export const metadata = {
  title: 'Nova Beauty Güzellik & Estetik Merkezi | Online Randevu',
  description: 'Nova Beauty Güzellik & Estetik Merkezi: lazer epilasyon, cilt bakımı, medikal estetik ve daha fazlası için 7/24 online randevu.',
  icons: { icon: '/favicon.svg' },
  other: { 'theme-color': '#a8505f' },
};
export const viewport = { width: 'device-width', initialScale: 1 };

const SALON = {
  '@context': 'https://schema.org', '@type': 'BeautySalon', name: 'Nova Beauty Güzellik & Estetik Merkezi',
  address: { '@type': 'PostalAddress', streetAddress: 'Mevlana Mah. Papatya Cad. No: 24', addressLocality: 'Talas', addressRegion: 'Kayseri', addressCountry: 'TR' },
  openingHours: 'Tu-Su 09:30-19:30',
};

export default function Kok({ children }) {
  return (
    <html lang="tr">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="" />
        <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Inter:wght@400;500;600&display=swap" />
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(SALON) }} />
      </head>
      <body>
        <Uygulama>{children}</Uygulama>
        <noscript><p style={{ padding: '2rem' }}>Bu site JavaScript gerektirir. Randevu için lütfen bizi arayın.</p></noscript>
      </body>
    </html>
  );
}
