# Canlı dijital ikiz performans kampanyası

## Deney tasarımı

7 saha, saha başına üç sektör, 50 hareketli UE, UMi, 3,5 GHz, 20 MHz, 2×2 yönlü gNB ve sabit seed 1. Birleşik bina ve dengesiz yük ailesi kullanılır. Bina ve trafik girdileri daha önce doğrulanan CSV'lerden gelir. DL trafik 1200 bayt, dosya dışında kalan UE'ler için 75 ms aralık. 10–20 m/s hız aralığı, ölçüm penceresinde daha fazla geometrik sınır geçişi gözlemek için seçildi. Rota başına en yakın saha değişimleri gerçek UE konumundan hesaplanır. Sektör seçimi ve radyo handover ayrı olaylardır.

Ölçüm ve karar periyodu 20 ms, değerlendirme aralığı [2 s, dur). A3 kolu dış karar motorundaki A3-RSRP uygulamasıdır. Dört kolda aynı NoOp + harici NR/X2 çağrı yolu gecikme karşılaştırmasını dengeler. Bu kol yerleşik RRC A3'ün yeniden üretimi iddiası taşımaz. Sabit seed altında politika geri beslemesinden sonra girişim, planlayıcı ve radyo ölçümleri farklılaşabilir. Aynı süre grubunda rotalar ham grid konum ve hız izinin SHA-256 özetiyle doğrulanır. Rota üreticisi süre kadar adım çektiğinden 10, 30 ve 60 saniye grupları kendi içlerinde eşlenir. Süreler arasında rotanın ortak öneki varsayılmaz.

## Çalıştırma ve çıktılar

ns-3 kökünde, mevcut deney ortamının Python yorumlayıcısıyla ve yeni bir sonuç diziniyle çalıştırılır.

```bash
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
/tmp/hdt-ml-venv/bin/python scratch/handover-digital-twin/research/long_campaign.py \
  scratch/handover-digital-twin/results/live-new --durations 10 30 60
```

Koşular tek süreç sırasıyla yürür. Koşu bitişindeki `validated.json` başarılı denetimi, `*.resources` GNU time duvar süresi ve azami RSS ölçümünü gösterir. GNU time RSS tek süreç azamisidir. Süreç ağacının eşzamanlı toplam tepe belleği olarak kullanılamaz. Yarım klasör korunur ve otomatik üzerine yazma engellenir. 120 ve 300 saniye aynı komutun geçerli süreleridir. Bu süreler için tamamlanmış test bulunması ayrıca gerekir.

`performance.pdf` bir saniyelik teslim goodput'unu ve hücre başına PRB-sembol tahsisini çizer. `paired-*.json` gözlenen komut farklarını ve RF katkısını, `paired-*.pdf` dört politikanın QoS ve radyo özetini gösterir. Aynı (zaman, IMSI) anahtarında eksik komut, gecikmiş komut veya farklı hedef ayrışma yaratabilir. Bir zaman kayması iki satır üretebilir. İlk ayrışma sonrasındaki farklar kapalı çevrim geri beslemesini de içerir. Karar satırları tek başına RF'nin nedensel etkisini ispatlamaz.

Bir saniyeden kısa ziyaret, iki gözlenen başarılı handover arasındaki tamamlanmış kalıştır. Bitişe yakın son ziyaretler sağdan sansürlenir. Ping-pong proje ayarı 1 saniye. Goodput değerlendirme kesitinde alınan benzersiz paket baytlarından hesaplanır. Teslim açığı tüm koşuda gönderilen ve bitişe kadar alınmayan paketleri içerir. Kuyrukta veya uçuşta kalanlar ayırt edilemez. UE hataları, gNB hata kanıtı, ret ve sonucu belirsiz komutlar ayrı tutulur. Mevcut izler tam RLF ve hizmet kesintisi kapsamı sağlamaz.

## Protokol kaydı ve zaman alanları

`protocol_correlation.py` özgün komut CSV'sinin SHA-256 özetini, IMSI ve ns-3 hücre eşleşmesini doğrular. Çıktıda gözlem ve karar kimliği, ns-3 karar/uygulama/RRC zamanları, lab UE/gNB eşlemesi, IPC monoton saatleri, NGAP PCAP Unix zamanı ve GTP-U yolları vardır. Kurulu lab yolunu içeren `protocol-replay-request.json` mevcutsa koşucu ilk pilotun başarılı bir gerçek kararını iki gNB'li tek UE laboratuvarına rol bazında aktarır. Açık çevrim yeniden oynatmadır. Canlı ağ ölçümü, QoS geri beslemesi ve üretim bağlamına uygun kalıcı IMSI/hücre eşlemesi ayrı entegrasyon işidir.

Ölçüm yaşı ve karar–uygulama/HO süreleri simülasyon zamanındadır. Soket gidiş dönüşü, özellik hazırlama, toplu RF ve karar işlemi gerçek monoton saattedir. N2 ve N3 süreleri ayrı PCAP gözlemidir. Bu süreler uçtan uca tek bir gecikme olarak toplanmaz.

İlk esnek TDD pilotu 4,140428564 s'de UL kontrol/TX çakışmasıyla durdu. Tekrar, `--tdd-pattern dl4-ul1` kampanya seçeneğiyle eşleşir. Bu seçenek `--tddPattern=DL|DL|DL|DL|UL|` geçirir. Etkin desen gNB başına `tdd-pattern.csv` dosyasında doğrulanır. Aktif tekrar sonucu doğrulanınca TDD deseniyle birlikte raporlanır.
