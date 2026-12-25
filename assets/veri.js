// ============================================================
//  Sitedeki tüm içerik bu dosyada. Başka bir yere dokunmana gerek yok.
//  Yeni kod eklemek için README.md'ye bak.
// ============================================================

const PROFIL = {
  ad: 'Levent Efe',
  kullanici: '@leventcodes',
  rol: 'Yazılım Geliştirme öğrencisi · Ankara',
  bio: 'Yazılım öğrenen bir öğrenci. Kodladıklarım burada.',
  // Fotoğraf koymak için: ../avatar-hazirla.sh foto.jpg çalıştır,
  // ya da assets/avatar.jpg'yi elle koy ve aşağıyı '/assets/avatar.jpg' yap.
  // Boş kalırsa "LE" harfleri görünür.
  avatar: '/assets/avatar.jpg',
};

// Kodlar: en yeni en üstte. Her öğenin bir klasörü var: kodlar/<klasor>/
//   kodlar/<klasor>/index.html   -> animasyonun kendisi (Canlı izle + İndir)
//   kodlar/<klasor>/kapak.webp   -> kart görseli (kare, 320x320 yeterli)
//   kodlar/<klasor>/kod/index.html -> "Kodu gör" sayfası (başka bir klasörden kopyala, değiştirme)
const KODLAR = [
  {
    klasor: 'kokina',
    baslik: 'Kokina Çiçeği',
    aciklama: 'yılbaşı çiçeği animasyonu, kırmızı meyveli kokina buketi.',
    tarih: '2026-12-24',
  },
  {
    klasor: 'manolya',
    baslik: 'manolya 🌸',
    aciklama: 'manolya buketi, sağdan ve soldan gelen dallarla.',
    tarih: '2026-12-16',
  },
  {
    klasor: 'orumcek-zambagi',
    baslik: 'kırmızı örümcek zambağı 🌺',
    aciklama: 'kırmızı örümcek zambağı buketi gece mavisi fonda açılıyor.',
    tarih: '2026-12-09',
  },
  {
    klasor: 'goz',
    baslik: 'göz 🫀',
    aciklama: 'ascii mavi bir göz kırpıyor, gözbebeğine yaklaşıyor, içinde bir kalp atıyor.',
    tarih: '2026-12-05',
  },
  {
    klasor: 'papatya',
    baslik: 'Papatya',
    aciklama: '',
    tarih: '2026-11-28',
  },
  {
    klasor: 'ogretmenler-sitesi',
    baslik: 'Öğretmenler Günü',
    aciklama: '',
    tarih: '2026-11-23',
  },
  {
    klasor: 'beyaz-gul',
    baslik: 'Beyaz gül buketi',
    aciklama: '',
    tarih: '2026-11-21',
  },
  {
    klasor: 'cikma-teklifi',
    baslik: 'Çıkma teklifi',
    aciklama: '',
    tarih: '2026-11-18',
  },
  {
    klasor: 'kasimpati',
    baslik: 'Kasımpatı',
    aciklama: '',
    tarih: '2026-11-16',
  },
];

// Linkler: adres boş ('') ya da '#' ise sayfada görünmez.
// ikon: site | github | instagram | youtube | eposta
// altYazi: başlığın altında küçük açıklama (ör. @kullanici ya da kısa rol)
const LINKLER = [
  { baslik: 'Dexlet Studio', adres: 'https://dexletstudio.com', ikon: 'site', altYazi: 'Freelance web tasarım' },
  { baslik: 'GitHub', adres: 'https://github.com/Leventefe06', ikon: 'github', altYazi: '@Leventefe06' },
  { baslik: 'Instagram', adres: 'https://instagram.com/leventcodes', ikon: 'instagram', altYazi: '@leventcodes' },
  // TODO: YouTube kanal adresini yaz (örnek: 'https://youtube.com/@kanaladi'). '#' iken gizli.
  { baslik: 'YouTube', adres: '#', ikon: 'youtube' },
  // TODO: e-posta adresini yaz (örnek: 'mailto:ad@ornek.com'). Boşken gizli.
  { baslik: 'İletişim', adres: '', ikon: 'eposta', altYazi: '' },
];
