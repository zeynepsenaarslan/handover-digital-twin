# Simülasyon parametreleri

Aşağıdaki değerler doğrulama başlangıç noktalarıdır. Araştırma kampanyasının parametreleri ayrıca belirlenir.

| Grup | Mevcut varsayılan veya deney ayarı |
|---|---|
| Referans ağ | 7 saha, 1 sektör/saha, 50 UE, ISD 200 m, gNB/UE 10/1,5 m, en az 10 m yatay mesafe |
| Radyo | UMi Street Canyon, ortak BWP, 3,5 GHz, 20 MHz, numerology 1, gNB/UE 30/23 dBm |
| Kanal | Shadowing ve fast fading açık, `channelMs=20`, varsayılan `Default` koşulu, `conditionMs=0` |
| Başlangıç | `closest`; seçenekler `matched-closest` ve `score`; durağan süre varsayılan 0 |
| A3 | Histerezis 3 dB, TTT 256 ms, yerel L3 katsayı kodu 4 (α=0,5) |
| Anten | Varsayılan 1×1, tek sektörde izotropik. Üç sektörde 3GPP dış ortam elemanı, azimut 0/+120/−120 derece. Varsayılan downtilt 0 derece. Direct Path. |
| Kayıt | Varsayılan PHY penceresi 200 ms, grid 20 ms. Bu aşamanın kısa koşularında PHY 20 ms. |
| Eşlenmiş deney | 7 saha, 24 UE, 1 s, ilk 0,6 s durağan, seed 2 ve 3, run 1, SRS kapalı. Her seed için iki seçim yöntemi. |
| Binalar | `--condition=Buildings --buildingsFile=...`. Başlık `xmin,xmax,ymin,ymax,zmin,zmax`, metre. Dört basit doğrulama kutusu `validation-buildings.csv` içinde. `los-state.csv` periyodu `gridMs`. |
| Tek bağlantı kaybı | `attenuationUe` ve `attenuationGnb` sıfır tabanlı dizin, `attenuationDb` dB, `attenuationStart/End` saniye. Karşılıklı link, yarı açık zaman aralığı. Pilot 12 dB, [0,3; 0,7) s. |
| Trafik yükü | 24 UE × 1200 bayt DL; 50, 5 ve 0,5 ms gönderim aralığı. Pilot 0,8 s, trafik başlangıcı 0,15 s, A3/SRS kapalı. Orta yük ayrıca 10 MHz ile karşılaştırıldı. |
| Anten pilotu | 12 UE, 7 saha, 0,8 s, yönlü eleman, 6 derece downtilt, UE 1×1, gNB 1×1 veya 2×2, A3/SRS kapalı. |

## Pilot hazırlık ayarları

- Kalibrasyon 7 saha/7 hücre, 50 UE, 20 MHz, 1.200 bayt DL ve SRS/A3 kapalı. Yük yalnız paket aralığıyla değişir. Kısa koşuda `duration=0.8`, `trafficStart=0.15`, `evaluationStart=0.35`, `measurementMs=20`.
- Dengesiz profilde `trafficDemandFile` ile bazı UE’lere daha kısa aralık verilir. Senaryo dosyasındaki bina kutuları ile trafik talebi bağımsız bileşenlerdir.
- 21 hücreli anten karşılaştırması 7 saha, 3 sektör, 50 UE, gNB’de 1×1 veya 2×2 3GPP elemanı, 6° downtilt, UE’de 1×1, ortak 20 MHz, SRS kapalı, A3 açık. Proje varsayılanları bu seçeneklerden bağımsızdır.
- 30 saniye, sonraki pilot koşu süresi adayıdır. Bu aşamada kısa ölçümden tahminlenir. Nihai warm-up ve yük seçimleri daha uzun pilotta doğrulanmalıdır.

Ölçülen 7 hücreli pilot adayları, 1.200 bayt paketle 30/12/7,5 ms aralıklar. Bunlar sırasıyla düşük, orta ve yüksek hedef kullanım bantlarına ulaştı. 21 hücreli pilot ve başka seed’ler için süre ve PRB kullanımı yeniden ölçülmeli.

- Düşük arka plan doğrulamasında 50 UE’den ilk bağlantısı hücre 1 veya 2 olan 15 UE’ye 1,5 ms paket aralığı, diğer 35 UE’ye 75 ms verildi. Birleşik aile aynı talep dosyasını `validation-buildings.csv` ile kullandı. Her koşu 0,8 s ve 20 MHz. Parametreler kısa doğrulama adaylarıdır.

30 s pilot için **geçici** değerlendirme sınırı `evaluationStart=2` s. Sonuca göre fiziksel hareket ve trafik başlangıcı ayrı ayarlanır. Tüm 100/200/500 ms ufuklarıyla eşlenmiş kararların zamanı 29,5 s öncesinde kalır.

## Anten ve açık çevrim doğrulama

- Anten eşlemesi 7 saha / 21 hücre / 50 UE, UMi Default 3,5 GHz, 20 MHz, 0,8 s, değerlendirme başlangıcı 0,35 s, seed/run 1/1, DL 1200 B/12 ms, gNB/UE 30/23 dBm, 6° gNB downtilt, 1×1 izotropik UE, DirectPath, tek polarizasyon ve tek port. A3 açık, SRS kapalı. Karşılaştırılan tek ayar gNB satır/sütun sayısıdır.
- Açık çevrim smoke test 2 saha / 1 UE, sabit LOS koşulu, SRS kapalı, 0,8 s, DL UDP 256 B/5 ms, başlangıç 0,05 s + akış jitter'ı, varsayılan ideal RRC. 250 ms'de geçerli komut, ayrıca ret ve sağ sansürleme örnekleri. Tek UE ve iki hücre burada API doğrulamasına özeldir.

- 30 s veri pilotu için geçici profil 21 hücre / 50 UE, 2×2 yönlü gNB, 6° downtilt, SRS kapalı, 20 ms PHY/grid ve `evaluationStart=2`. Nihai anten optimizasyonu yapılmadı.
- Çevrimdışı PRB ağırlığı 10, radyo tabanı −3 dB ve 100 ms yük penceresi geçici araştırma ayarları. A3 histerezisi ve TTT varsayılan olarak kaynak koşudan okunur.

- Aşama 2 referans pilotu 30 s, 2 s değerlendirme sınırı ve seed/run 1/1 kullanır. Eğitim kampanyası aile başına üç bağımsız seed, 1,4 s süre ve 0,35 s değerlendirme sınırı kullanır. Her ikisinde PHY ve grid 20 ms, 2×2 yönlü gNB, 21 hücre ve 50 UE.
- Kampanya referans/bina kolları 12 ms DL aralığıyla, dengesiz/birleşik kolları 75 ms arka plan ve mevcut özel UE aralığı dosyasıyla çalışır. Hücre yükü gerçekleşen PRB oranlarından kontrol edilir.

- Canlı kontrollü doğrulama 2 hücre, 1 UE, 0,9 s, sabit LOS, 20 ms ölçüm ve bariyer, 80 ms TTT ile çalışır. Servis hücresine 0,24–0,8 s boyunca 35 dB ek zayıflama uygulanır. Gecikme deneyi 5 ms simülasyon karar gecikmesini açar.
- Dört politika pilotu 21 hücre, 50 UE, 0,8 s, 0,12 s değerlendirme başlangıcı, seed/run 1/1, 2×2 yönlü gNB, 6° downtilt, SRS kapalı, 1200 B/12 ms DL ve 20 ms bariyer kullanır. Ortak gecikme 0 ms, A3 histerezis 3 dB, TTT 256 ms.

## Canlı performans kampanyası

21 hücre, 50 UE, 20 MHz, UMi, geometrik bina koşulu ve mevcut dengesiz DL talebi. 2×2 yönlü gNB, 6° tilt, SRS kapalı, seed 1, hız 10–20 m/s, değerlendirme başlangıcı 2 s. 10 s ilk doğrulama, 30 ve 60 s dört politika karşılaştırması. 120 ve 300 s koşucu seçenekleri. Ayrıntılar [deney sözleşmesinde](research/LIVE_PERFORMANCE.md).

Tamamlanan pilotun etkin TDD deseni `DL|DL|DL|DL|UL|`. Her gNB BWP 0 geri okuması ayrı saklanır. Desen, trafik kapasitesi ve HARQ zamanlaması nedeniyle koşu kimliğinin bir parçasıdır.
