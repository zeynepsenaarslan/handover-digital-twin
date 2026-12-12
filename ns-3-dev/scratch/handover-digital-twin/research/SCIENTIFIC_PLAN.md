# Bilimsel inceleme ve deney planı

## PacketRusher v2.0.0 ve SCTP gecikmesi

Etiket v2.0.0 kodu ve daha önceki baseline/twin-replay PCAP ve günlükleri salt okunur incelendi. `HandlerHandoverCommand` kaynak bağlamını bulur ve hedef gNB/UE Go kanallarını bağlar. Hedefte `gnb/nas/service/service.go` PDU bağlamını teslim eder, durumu hazır yapar ve `SendHandoverNotify` çağırır. Gönderim `SCTPWrite` üzerinden yapılır. Bu yolda sabit 200 ms bekleme veya radyo zamanlayıcısı saptanmadı. `control/control.go` 100 ms arayla hazır durumu sorgular ve isteğin zaman bütçesini denetler. Bu sorgu protokol gönderim yolundan ayrı, varsayılan istek zaman aşımı 30 s. Hedef RAN kimliğinin sokette hazır görünmesi NGAP bildiriminin hatta çıkmasından önce olabilir. [Komut işleyicisi](https://github.com/HewlettPackard/PacketRusher/blob/v2.0.0/internal/control_test_engine/gnb/ngap/handler.go#L1145) · [Hedef bağlamı](https://github.com/HewlettPackard/PacketRusher/blob/v2.0.0/internal/control_test_engine/gnb/nas/service/service.go#L47) · [Soket sorgusu](https://github.com/HewlettPackard/PacketRusher/blob/v2.0.0/internal/control/control.go)

| PCAP aralığı | Baseline | İkiz tekrarı |
|---|---:|---:|
| HandoverCommand → HandoverNotify | 206,415 ms | 200,367 ms |
| Hedef HandoverRequestAcknowledge DATA TSN 1 → AMF SACK TSN 1 | 207,929 ms | 201,828 ms |
| AMF SACK TSN 1 → hedef HandoverNotify DATA TSN 2 | 53,289 µs | 72,635 µs |

Uygulama günlüğündeki Notify başlatma anı Command ile aynı milisaniye civarında. Yerel SCTP delayed-SACK ayarı 200 ms ve gönderim yolunda SCTP_NODELAY açılması saptanmadı. Paket sırası ve Linux Nagle kuyruk yolu yaklaşık 200 ms'nin SCTP taşıma beklemesi olduğu yorumunu güçlü biçimde destekliyor. Soket seçeneği veya SACK zamanlayıcısı değiştirilerek nedensel A/B yapmadık. HandoverCommand–Notify burada duvar saatiyle emüle N2 yürütme süresidir. Gerçek UE radyo senkronizasyonu, RACH ve RRC yürütme süresi olarak kullanılamaz. [Linux SACK zamanlayıcısı](https://docs.kernel.org/networking/ip-sysctl.html#sack-timeout-integer) · [Linux SCTP gönderim kuyruğu](https://github.com/torvalds/linux/blob/v7.0/net/sctp/outqueue.c)

## Kanal tutarlılığı

Ferreira ve diğerlerinin ön baskı özeti bağımsız 3GPP kanal çekilişleri, 3GPP uzamsal tutarlılık ve sahaya özgü Sionna ışın izlemeyi A3 için kıyaslıyor. Ayrıca gerçek NR RRC sinyalleşmesi ile UMa TR 36.839 mobilite değerlendirmesi bildiriyor. Tam metin ve çalışma konfigürasyonlarının tamamına erişilemedi. Bölüm değerleri özete dayanarak doldurulmadı. CTTC'nin ayrı uygulama açıklaması Procedure A için ns-3 MR2490'ı ve deney örneğini belgeliyor. [Ön baskı](https://papers.ssrn.com/sol3/Delivery.cfm/44ac2e09-b99e-47d8-8ecb-1ff869bc1e09-MECA.pdf?abstractid=7270582&mirid=1) · [CTTC Procedure A açıklaması](https://5g-lena.cttc.es/blog/34/)

- Yerel sürümler ns-3 d2add90/3.48, 5G-LENA cedcead/v5.1. Bizim referans UMi koşusu 3,5 GHz, 21 hücre, 50 UE, 2×2 gNB, 20 ms PHY/grid, 20 ms kanal güncelleme eşiği, 1–20 m/s kullanır. Sionna çalıştırılmıyor ve yerel NR yardımcısında ideal RRC varsayılanı geçerli. Bina seçeneği deterministik LOS/NLOS geometrisi verir. Işınların yansımalarını veya sahaya özgü çokyollu çözümü hesaplamaz.
- `ThreeGppChannelModel` Procedure A ile gecikme, güç, cluster shadowing ve açıları bağlantı hareketine göre ilerletir. Pozitif UpdatePeriod, sorgu anında ve hareket varsa devreye girer. LOS/O2I koşulu değişirse veya pozitif güncelleme modunda son konumdan 1 m sınırı aşılırsa taze parametre üretilebilir. `conditionMs=0` stokastik ilk LOS/NLOS çekilişini bağlantı boyunca saklar. Pozitif condition süresi stokastik yeniden çizim yapabilir. Bunun Procedure A ile aynı şey olduğu varsayılmamalı. Link gölgelemesi yer değiştirmeye bağlı üstel bağıntı kullanır. Doppler, kanal matrisinin güncelleme periyodu sıfırken de spektrum yolunda uygulanır. `channelMs=0` bağımsız kanal çekilişi kontrolü olarak kullanılamaz. [Kanal güncellemesi](https://gitlab.com/nsnam/ns-3-dev/-/blob/d2add90b452d600cfb4859baed8e9ea633519447/src/spectrum/model/three-gpp-channel-model.cc) · [Doppler](https://gitlab.com/nsnam/ns-3-dev/-/blob/d2add90b452d600cfb4859baed8e9ea633519447/src/spectrum/model/three-gpp-spectrum-propagation-loss-model.cc) · [Kanal koşulu](https://gitlab.com/nsnam/ns-3-dev/-/blob/d2add90b452d600cfb4859baed8e9ea633519447/src/propagation/model/channel-condition-model.cc)

Yerel `three-gpp-channel` ve `three-gpp-propagation-loss-model` test paketleri geçti. Procedure A testi LOS/NLOS, 4/30 GHz ve 10/30 km/saat durumlarında cluster evrimini sınadı. Üç yeni kısa deney 1,5 s, 7 hücre, 8 UE, 10–20 m/s, sabit LOS, SRS/A3 kapalı, trafiksiz, aynı rota ve seed ile çalıştı. Yalnız kanal güncelleme eşiği 0/5/20 ms değişti. Aynı konum/bağlantı sırası hash ile doğrulandı. Çıktılar `results/channel-science.llHDLk`.

| Güncelleme | 20 ms medyan / p95 mutlak ΔRSRP | 200 ms medyan / p95 mutlak ΔRSRP |
|---|---:|---:|
| 0 ms | 1,05 / 3,03 dB | 3,67 / 10,64 dB |
| 5 ms | 1,15 / 3,52 dB | 3,76 / 10,99 dB |
| 20 ms | 1,22 / 3,72 dB | 3,77 / 11,10 dB |
| Mevcut 30 s referans | 1,62 / 15,06 dB | 3,70 / 18,53 dB |

Kısa kolda 20/200/500 ms medyan yer değiştirme 0,33/3,35/8,36 m. 20 ms güncelleme kolunun RSRP yarı varyansı gecikmelerle 1,77/15,58/29,14 dB² oldu. Bu, aynı linkte rota boyu zamansal ve mekânsal evrim kanıtı. Mesafe ve zaman bu harekette birlikte değişir. UEs arası eşzamanlı uzamsal korelasyon, saha gerçekliği ve Sionna eşdeğerliği doğrulanmadı. Referans satırı farklı yük, anten ve handover koşullarına sahiptir. Kuyruk farkları tek başına Procedure A etkisi sayılmaz. Sonraki kontrollü doğrulamada aynı anda yakın iki UE'nin sabit gNB bağlantılarında mesafe kümelerine göre path-loss trendi çıkarılmış yarı varyans, LOS/NLOS ayrımı ve sabit rol pencereleri ölçülebilir.

Mevcut bağımsız test tahminleri için 200 ms, +3 dB eşiğinde Persistence doğruluk/precision/recall %90,0/%47,7/%42,0, temel RF %91,2/%62,3/%22,9. Pozitif oran %9,65. RF genel MAE'yi 6,71→6,36 dB iyileştirirken gerçek farkın eşiğe ±3 dB yakın olduğu satırlarda 6,29→7,05 dB kötüleşti. 100/200/500 ms temel RF recall %31,9/%22,9/%5,4. Tek başına accuracy ve MAE karar güvenilirliğini ölçmüyor. Eşik olayı gerçek TTT/A3 sonucu değil, sabit çift gelecekteki RSRP farkını sınıflandırır. RSRP sürekliliğinin tahmin etkisini nedensel ölçmek için eşlenmiş kanal varyantlarıyla aynı bölüm/rota manifesti ve ayrı değerlendirme gerekir.

## SBGH kaynak kodu ve FR1 uyarlama önerisi

Vigo kodunda puan `α × (BW_user / 2 GHz) × min(1, (RSRP_dBm + 100)/20)`. Alt uçta kırpma yok, pozitif adaylar kalır. Frekans normalizasyonu kodda hesaplanır fakat puana girmez. Beta kullanılmaz, ortak pozitif alfa karar sırasını değiştirmez. Kabul koşulu `(n_j+1) R_user < R_gNB`, hızlar 4 bit/s/Hz ile yapılandırılmış bant genişliğinin çarpımı. Bağlı UE varsayılan 100 örnekte bir değerlendirilir, 0,1 s örneklemede 10 s. Diğer koşullar aynı ise hedef puanı mevcut puanın 1,25 katını aşar. Gecikmeli SBGH önceki örnekle, ideal sürüm aynı örnekle çalışır. Sıralı UE yerleştirme kabulü etkiler. Vigo'nun sabit bant genişliği/kapasite tahmini, bizim son 100 ms bitmiş slotlardan hesapladığımız gerçek zamanlayıcı PRB-sembol tahsis oranından farklıdır. Vigo tek UE–gNB izlerini çevrimdışı birleştirir, bizim canlı politika eşzamanlı çok hücreli ns-3'te gerçek NR/X2 işlemini tetikler. [Algoritma dokümanı](https://gti-uvigo.github.io/5g-handover-sim/docs/algorithms/#score-based-greedy-handover-sbgh) · [Proje mimarisi](https://gti-uvigo.github.io/5g-handover-sim/docs/architecture/) · [Puan kaynak kodu](https://raw.githubusercontent.com/gti-uvigo/5g-handover-sim/main/handover-simulator/src/handover_sim/network/scoring.py)

Homojen 20 MHz FR1'de eşit `BW_user` çarpanı sıralamadan çıkar. −80 dBm üzerindeki adaylar eşit doygunluğa ulaşabilir. Öneri önce yayımlanan SBGH'yi çevrimdışı kıyas noktası olarak sabitlemek, sonra ayrı FR1 kolunda ölçülmüş PRB headroom ve hedef SINR’den türetilecek talep maliyeti ile kabul kapısını sınamak. Mevcut A3 ve RSRP+PRB kollarına dokunulmadı. RF sabit çift farkı verir ve mutlak aday gücü ya da bant genişliği vermez. İlk uyarlamada güncel marj + yük terimi üzerinde doğrulamada seçilen sınırlı RF fark bonusu kullanılabilir. RF'nin tek başına eşik aşmaması, güncel minimum RSRP, yaş kontrolü, TTT ve bekleyen geçiş kilidi korunmalı. Test bölmesiyle ağırlık ayarlanmaz.

## RF, XGBoost, GRU karşılaştırma planı

1. Mevcut `campaign.tsv` ve model raporundaki dörder bağımsız train/validation/test grubu dondurulur. 30 s referans bütün bu grupların dışında ek transfer denetimi olarak kalır. Mevcut 48 ağaçlı RF ve Persistence girdileri sabit referans. 100/200/500 ms hedef sabit kaynak S ve aday C için tam zamandaki `RSRP_C(t+h)−RSRP_S(t+h)`. Ortak ufuk tablosunda yalnız üç etiketi de olan satırlar, ufuk içi tablolarda her ufkun kendi geçerli satırları kullanılır.
2. XGBoost için ilk deney aynı temel özelliklerle ayrı üç regresör ve yalnız doğrulama ile erken durdurma. GRU için ilk aday 20 ms adımda geçmiş 120 ms, zaman/eksik maskesi ve aynı sabit hücre kimlikleriyle örnek başına tek GRU. Dizi ham geçmişten yeniden birleştirilir. Önceki anların top-3 rollerine göre hücre kimliği kaydırılmaz. Adil ikinci turda RF ve XGBoost aynı zaman dizisinin düzleştirilmiş girdisini alabilir. Transform, pencere ve model seçimi eğitim/doğrulamada yapılır. Bariyer sonrasındaki veri, koşular arası pencere ve test dönüşümü sızıntısı engellenir.
3. Her ufukta MAE, RMSE, +3 dB sınıf doğruluğu, precision/recall, PR-AUC, eşik çevresi MAE, grup içi top-1/çift sıra, model boyutu. CPU tek iş parçacığı sıcak tek satır ve 150 aday batch p50/p95; özellik hazırlığı ayrı. Eğitim süresi, tepe RSS ve model disk boyutu ayrıca. Eşlenmiş farklar koşu/rota düzeyinde raporlanır. Dört test grubunun güven aralığı sınırlıdır, satır bazlı bootstrap kullanılmaz. Kapalı çevrimde TTT/HO başarısı ayrı bir sonraki deneydir.

## Uzun deney planı ve kaynak projeksiyonu

Yerel `paper.pdf` bulunamadı ve Vigo IEEE tam metnine ulaşılamadı. Kullanıcının belirttiği 300 s burada referans süre adayıdır. Vigo kodunun CLI varsayılanı 10 s; paper süresi bağımsız doğrulanmış sayılmadı. Ölçülen 30 s koşu duvar 26 dk 29,25 s, ham 501 MiB, ZSTD Parquet 26,1 MiB, dış ölçüm tepe RSS 480,5 MiB. Aşağıdaki doğrusal süre/disk hesabı aynı 21 hücre/50 UE, 20 ms kayıt, trafik ve ayarlara bağlıdır.

| Simülasyon süresi | Duvar zamanı | Ham CSV | Parquet | Bellek |
|---|---:|---:|---:|---|
| 30 s | 26:29 | 0,49 GiB | 26 MiB | ölçülen 480,5 MiB |
| 60 s | 52:59 | 0,98 GiB | 52 MiB | ölçülecek |
| 120 s | 1:45:57 | 1,96 GiB | 104 MiB | ölçülecek |
| 300 s | 4:24:53 | 4,89 GiB | 261 MiB | ölçülecek |

Bağlantı matrisi ve topoloji bileşeni sabit boyutla sınırlanır, benzersiz paket dizilerini tutan QoS kümesi trafiğe ve süreye göre büyür. RSS doğrusal uzatılmamalı. 60 s kapısında IPC maliyeti ve ham analiz süresi ve tepe RSS süreç bazında ölçülmeli.

Bilimsel başlangıç önerisi 30 s eşlenmiş bloklar. 1–5, 5–12, 12–20 m/s, hücre sınırını kesen ve hücre içinde kalan rota aileleri, düşük/dengeli/dengesiz yük, açık ve bina engelli koşullar. Başlangıçta 4 senaryo ailesi × 3 bağımsız seed/rota grubu ve her grubun içinde A3/PRB/RF eşlenmiş kolları, tam faktöriyel yerine çeşitliliği dengeleyen önceden yazılmış manifest. Sonra belirsizlik ve olay sayısına göre bağımsız grupları artır. 60 s seçili kollarda kaynak eğrisi ve geçiş kararlılığı, 120/300 s ağır kuyruklar, seyrek RLF/HO ve uzun dönem yük kayması testi. Tek uzun rota çok sayıda bağımlı satır verir. Bağımsız koşular rota ve seed genellemesini ve koşu düzeyinde belirsizliği ölçer. Uzun koşu kuyruk dinamikleri ve seyrek olayları yakalamak için tamamlayıcıdır.
