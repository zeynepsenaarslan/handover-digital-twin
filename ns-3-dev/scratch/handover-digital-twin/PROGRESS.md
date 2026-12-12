# Proje durumu

## Tamamlandı

- Referans UMi çok hücreli simülasyon, veri akışı, PHY/RRC ve uygulama telemetrisi.
- Başlangıç skoru güç ve aday sırası doğrulaması, önceki 7 ve 21 hücreli denemeler.
- Seed 2 ve 3 ile ilave eşlenmiş koşular ve durağan A3 olaylarının PHY/RRC denetimi.
- Yapılandırılabilir bina kutuları ve LOS/NLOS kayıtları, ayrı kontrollü ek kayıp koşusu.
- Üç trafik profili, 10/20 MHz orta yük karşılaştırması ve 1×1/2×2 yönlü anten pilotu.

## Açık araştırma konuları

- Başlangıç skorunun mutlak RSRP kalibrasyonu ve daha geniş seed kümesinde seçim yöntemlerinin etkisi.
- Gerçek saha geometrisi, LOS/NLOS uzamsal istatistikleri ve NLOS hüzme keşfi.
- Yük profillerinin daha uzun koşularda, farklı dağılım ve zamanlayıcılarla kararlılığı.
- Yoğun 21 hücreli SRS açık koşuda gözlenen TX/SRS çakışması.
- Handover hata olayının referans ağda uçtan uca doğrulanması.
- NetSimulyzer modülünün ns-3.48 ile ayrı derleme ve çalışma kontrolü.

Büyük ölçekli veri üretimi ve ML eğitimine geçilmedi.

## Pilot veri üretiminden önce açık

- 30 s koşular için temiz değerlendirme sınırını ve hedef kapsamasını ölç. 500 ms hedefler için kısa koşuların son bölümünü label olarak kullanma.
- Handover hata/RLF etiketleri kullanılacaksa gNB hazırlık ve UE radyo/yeniden bağlanma izlerini ekle ve kontrollü olaylarla doğrula.
- Akış ve radyo birleşimlerinde değerlendirme sınırına, nedensel zamana ve RNTI değişimine dayanan kuralları uygulamaya al.
- Yük profillerinin başka seed, bina düzeni ve 21 hücre için aynı kullanım yüzdesini vereceği varsayılmamalı.

## Pilot hazırlığında tamamlananlar

- Başlangıç seçimi varsayılanı korundu. Bu konu bağımsız optimizasyon hedefi olarak genişletilmedi.
- Değerlendirme sınırı ve UE başına trafik aralığı seçeneği eklendi.
- Dört senaryo ailesi kısa koşularda çalıştırıldı. 21 hücre/50 UE yönlü 1×1 ve 2×2 ölçümleri, gerçek PHY ve paket izleriyle tamamlandı.
- Çıktı anahtarları, 100/200/500 ms hedef kapsaması ve kesinti/RLF gözlem sınırları [DECISIONS.md](DECISIONS.md) içinde kayıtlı.

## 7 Aralık 2026 durum kontrolü

- Son pilot dizinindeki 13 koşu tamamlandı, CSV doğrulayıcısı hepsini geçti. `combined-low-background` ve `analysis-final.json` disk üzerinde tamamlanmış bulundu. Bu kontrolde yeni simülasyon başlatılmadı.
- Geçmişte hata ile duran üç koşu arşivde. Düzeltilmiş tanılama, azimut düzeltmesi ve SRS kapalı 21 hücre koşusu daha önce tamamlandı. SRS açık yoğun 21 hücre senaryosu ayrı bir açık konu.
- Sonraki aşama, 30 s pilot kapsamı kesinleştiğinde başlangıç sınırını, zaman birleştirme kurallarını ve etiket kapsamasını doğrulamak. GNB hata/RLF izleri, bu olaylar etiketlenecekse ölçüme eklenip ayrıca doğrulanmalı.

## Kayıt inceleme ve veri sözleşmesi

- Streamlit/Plotly oynatıcı eklendi. Mevcut 7 ve 21 hücre kayıtlarına dayanır.
- 100/200/500 ms için grid kökeni ve tam PHY çiftlerini sayan denetim eklendi. Eğitim tablosu ve model üretilmedi.
- Harici handover yolu kaynak koddan araştırıldı. C++ komut bağdaştırıcısı ve kısa gerçek X2 doğrulaması sonraki bölümde tamamlandı.

## Bilimsel anten ve harici kontrol

- V19.1.0 §7.3/7.8 ile yerel RP-180524 kalibrasyon örneği karşılaştırıldı. Koşu anten varsayımları ve model sınırları belgelendi.
- Python karar CSV'si ve C++ zamanlanmış NoOp bağdaştırıcısı gerçek X2 geçişinde doğrulandı. Retler, açık kalan son komut ve QoS, doğrulama kayıtlarında.
- 21 hücreli SRS açık çalışma, tam standart kalibrasyonu, harici gNB/UE radyo hata yolları ve çift yönlü canlı bariyer sonraki doğrulama konularıdır.
- 4×4 ve 8×8 21 hücreli kısa koşular sırayla tamamlandı. Önceki 1×1/2×2 çıktılarına dokunulmadı. 8×8 kaydındaki süre ve RAM artışı nedeniyle daha uzun koşulara otomatik taşınmadı.
- 1 ms joining timer enjeksiyonunda gNB hata izi ve UE başarı izi aynı komutta görüldü. Uygulama teslimi belirgin düştü. GNB Path Switch ve uçtan uca teslimi politika puanlamasında ayrı izlemek gerekiyor.

## 11 Aralık 2026 — Sunum prototipi

- Aşama 1 tamamlandı. A3 ve RSRP/PRB Python oynatımı, gerekçe CSV'si, harici komut çıktısı ve yerleşik A3 kıyası çalışıyor. Beş birim testi ve iki kısa kaynak koşuda her iki politika doğrulandı.
- Aşama 2 sıradaki iş. Önce nedensel özellik/hedef üreticisi ve tek 30 s 21 hücre referans pilotu, ardından kapsama ve maliyet sonuçlarına göre bağımsız üretim. Aşama 3 ve 4 bundan sonra yürütülecek.

## 11 Aralık 2026 — Veri ve model kampanyası

- 30 s referans `results/ml-pilot.72VTb1/reference` dizininde başlatıldı. Kaynak izleme `reference-progress.tsv`, duvar saati ve tepe RSS `reference.time`, süreç çıktısı `reference.log` dosyasında. Tamamlanma için `summary.csv` ve doğrulama çıktıları esas alınır.
- Nedensel Parquet üreticisi ve eğitim betiği oluşturuldu. İki eski kısa 21 hücre kaydının 100/200/500 ms kapsamı yeniden üretildi. Gelecek PHY mutasyon testi ve bağımsız bölme denetimi geçti. Modelleme artefaktları önceki kayıtlarla teknik olarak sınandı.
- `dataset/run-campaign.sh`, referans doğrulamasından sonra dört kısa koşuyla 200 ms ilk model kontrolünü, ardından 12 koşuluk bağımsız kampanyayı ve üç ufkun sonuçlarını üretir. Bu geçici durum güncellemesi kampanyanın başarılı olduğuna dair onay değildir.
- 30 s referans tamamlandı ve iki CSV denetiminden geçti. 2 s sınırında bekleyen handover yoktu. 210.000 aday satırı ve üç ufuk için %100 koşu içi hedef kapsaması elde edildi. Referans pilot eğitim ve test dışında kaldı. Kısa bağımsız kampanya başladı.
- Dört ayrı aileden ilk kısa koşular doğrulandı. Bağımsız tek birleşik test koşusundaki 200 ms teknik karşılaştırma ve model artefaktları `models-smoke` altında. Her ailede üç bağımsız koşu tamamlandığında `models` raporu esas alınır.
- Aşama 2 ve 3 tamamlandı. 30 s referans ve 12 bağımsız kısa koşu doğrulandı. 100/200/500 ms Persistence ve Random Forest sonuçları, grafikler ve yüklenebilir modeller `results/ml-pilot.72VTb1/models` altında. 200 ms temel RF, test MAE ve RMSE için geçici entegrasyon adayı. Uzun bağımsız test ve kapalı çevrim katkısı sonraki doğrulama konuları.

## Aşama 4 — Canlı ikiz

- Dondurulmuş 200 ms modelleri 30 s bağımsız referansta değerlendirildi. Gerçek 150 aday toplu gecikmesi ve hız/zaman kırılımları kaydedildi.
- Canlı Unix bariyeri, gerçek NR/X2 uygulama yolu, ortak eğitim/çalışma özellik üretimi ve Streamlit dijital ikiz sekmesi uygulandı. İki hücreli kontrollü doğrulamada hedef hücre sonraki gözlemde geri geldi ve paket teslimi gözlendi. Dört 21 hücreli kolun sonuçları ayrı karşılaştırılır.
- Aşama 4 pilotu tamamlandı. Son 21 hücre karşılaştırması `live-stage4.Dj8Q0M/comparison-final.json` içinde. Güvenlik kapıları açıkken RF desteğinin 0,8 s koşudaki komutları değiştirmediği doğrulandı. Daha uzun ve çok seed'li kapalı çevrimde RF katkısının ölçülmesi açık.
- Çekirdek protokol laboratuvarı ns-3 deposu dışında kuruldu. PacketRusher v2.0.0/Open5GS 2.8.0~resolute6 ile kayıt, IPv4 PDU, UDP ve dış N2 handover doğrulandı. NGAP PCAP ve GTP-U yol değişimi gözlendi. İlk ikiz entegrasyonu mevcut karar dosyasının ayrı gerçek çekirdek üzerinde tekrar oynatılmasıyla tamamlandı. Ayrıntılar VALIDATION.md içinde.
- SCTP gecikme kökeni iki mevcut PCAP ile incelendi. Yerel Procedure A testleri, kısa eşlenmiş kanal koşuları ve 100/200/500 ms +3 dB karar eşiği analizi tamamlandı. [Bilimsel plan](research/SCIENTIFIC_PLAN.md) SBGH, model karşılaştırması ve uzun koşu bütçesini içerir. Ağır eğitim ve uzun simülasyon başlatılmadı.

## Canlı performans kampanyası

`results/long-live.48JdVu` altında 10 s canlı 21 hücre / 50 UE pilotu başlatıldı. 30 ve 60 s dört politika karşılaştırması, 10 s sonuç ve veri denetiminden sonra sıralı çalışmak üzere bekliyor. 120 ve 300 s desteklenen seçenekler. Eski 0,8 s ham kayıtları ayrı okunarak karşılaştırma grafiği ve protokol korelasyonu üretildi. [Deney sözleşmesi](research/LIVE_PERFORMANCE.md)

İlk esnek TDD pilotu PHY hatasıyla durdu ve bağlı uzun koşular başlamadı. `results/long-live-tdd.anHRQt` ilk tekrarında desen seçeneği hatalı alıntılama nedeniyle etkisiz kaldı. `results/long-live-fixed.3KPDnN` altında düzeltme ve gNB geri okumasıyla sabit TDD 10 s tekrarı başlatıldı. Başarılı koşu ve CSV doğrulaması oluşursa önce izole N2 yeniden oynatması, ardından 30 ve 60 s eşlenmiş çalışmalar sırada. Her koşu ayrı çıktı dizini kullanır.

Sabit TDD 10 s pilotu tamamlandı ve iki CSV denetiminden geçti. İlk 30 s A3 kolu başlatıldı. Aynı kampanyada kalan üç 30 s ve dört 60 s kolu sıraya alındı. İlk 10 s kararından yapılan yeni PacketRusher denemesinde MongoDB geçici dizin disk kotası nedeniyle başlamadı. Hata çıktıları korundu. Proje diskini kullanan kısa soket yolu düzeltmesiyle yeniden oynatma, ns-3 kampanyası bittikten sonra sırada. [Kampanya günlüğü](../../../docs/ARSIV.md) (yerel arşiv: `ns-3-dev/scratch/handover-digital-twin/results/long-live-fixed.3KPDnN/campaign.log`)
