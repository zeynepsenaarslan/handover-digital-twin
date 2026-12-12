# Handover Digital Twin

ns-3.48 ve 5G-LENA v5.1 üzerinde çalışan, tek ortak BWP kullanan çok hücreli UMi Street Canyon doğrulama senaryosu. Başlangıç değerleri araştırma deneyinin nihai parametreleri olarak sabitlenmez.

Başlangıç koşusu 7 saha, saha başına 1 sektör ve 50 hareketli UE içerir. ISD 200 m, gNB yüksekliği 10 m, UE yüksekliği 1,5 m ve asgari yatay gNB–UE mesafesi 10 m’dir. Numerology 1, gNB/UE gücü 30/23 dBm ve UE hız aralığı 1–20 m/s’dir. Shadow fading ve fast fading etkindir. Varsayılan koşu 10 saniye sürer ve 200 ms PHY penceresi kullanır.

## Derleme ve çalıştırma

Komutları ns-3 kök dizininden çalıştırın. Her koşu boş bir çıktı dizini ister.

```bash
./ns3 build handover-digital-twin -j 2
./ns3 run --no-build "handover-digital-twin --PrintHelp"

results=$(mktemp -d /tmp/hdt-validation.XXXXXX)
for ms in 20 50 200; do
    ./ns3 run --no-build "handover-digital-twin --duration=1 --measurementMs=$ms --output=$results/window-$ms"
done
./ns3 run --no-build "handover-digital-twin --output=$results/baseline-10s"
python3 scratch/handover-digital-twin/verify-output.py "$results"/window-* "$results/baseline-10s"
```

| Kaynak | Sorumluluk |
|---|---|
| `experiment-config.{h,cc}` | Komut satırı ayarları, girdi kontrolü ve koşu parametrelerinin kaydı |
| `topology.{h,cc}` | Altıgen saha koordinatları, sektör azimutları ve UE yörüngeleri |
| `handover-digital-twin.cc` | NR ve EPC kurulumu, ortak BWP, X2, A3, simülasyon döngüsü ve koşu özeti |
| `traffic.{h,cc}` | DL/UL UDP zamanlaması ile akış başına gönderilen ve alınan baytlar |
| `telemetry.{h,cc}` | PHY ve RRC trace abonelikleri, olay CSV’leri ve düzenli zaman görünümü |
| `verify-output.py` | Olay kayıtları, düzenli görünüm, hareket, handover eşleşmesi ve sayaçların çevrimdışı kontrolü |

`--sites`, `--sectors`, `--ues`, `--isd`, `--minSpeed`, `--maxSpeed`, `--duration`, `--traffic`, `--packetIntervalMs`, `--packetSize`, `--trafficStart`, `--frequency`, `--bandwidth`, `--numerology`, anten dizisi boyutları, `--downtilt`, `--seed`, `--run`, `--hysteresis` ve `--tttMs` komut satırından ayarlanabilir. `--handover=0` ölçüm tetiklemeli handover’ı kapatır. Başlangıçta 1×1 izotropik antenler, doğrudan yol hüzmeleme, DL’de UE başına 256 bayt / 20 ms UDP trafik, 3 dB A3 histerezisi ve 256 ms TTT kullanılır. Üç sektörlü sahalarda 3GPP anten elemanı ve 120 derece ayrık azimutlar uygulanır.

## Yerleşim, kanal ve ölçüm

- Altıgen saha ızgarası merkezden dışa doğru oluşturulur. Yedi saha, merkez ile ilk çevre halkasını kapsar. Daha fazla saha veya eksik halka aynı kurulumla çalışır. UE’ler sahalara dengeli dağıtılır ve yatayda parçalı doğrusal rotalar izler. Her doğru parçasının tüm gNB’lere asgari mesafesi analitik olarak kontrol edilir. Çok sektörlü sahada paneller, aynı koordinatta anten sayısını çoğaltmamak için saha merkezinden azimut doğrultusunda 1 m ayrılır. Sınır sahalarında girişim geometrisini etkileyebilen wraparound bu koşularda kapalıdır.
- Tüm gNB ve UE’lere tek 3,5 GHz / 20 MHz BWP’nin spektrum kanalı verilir. Program koşu sonunda her cihazın bu kanalın alıcı listesinde kayıtlı olduğunu kontrol eder. Başlangıç bağlantısı en yakın gNB’ye, sonraki A3 geçişleri X2 üzerinden yapılır.
- `--channelMs=20` Procedure A için kanal parametresi güncelleme eşiğidir. `--conditionMs=0` ilk LOS/NLOS örneğini bağlantı başına saklar. Pozitif koşul eşiği, sonraki sorguda yeni bir rastgele çekilişe yol açar. Bu, yerel modelde fiziksel bir engel geçişi gözlenmeden de durum değişikliğine ve RSRP sıçramasına yol açabilir. `--condition=LOS` veya `NLOS` sabit durum kontrolleri içindir.
- Procedure A, süre aşıldığında ve kanal sorgulandığında mevcut bağlantının küme gecikmelerini, açılarını ve güçlerini günceller. Uçlardan biri son kanal durumu konumundan 1 m’den fazla uzaklaşırsa yeni gerçekleşim üretilir. 20 m/s hızla 20 ms’de nominal hareket 0,4 m’dir. Seyrek kanal sorgularında gerçekleşen adım daha büyük olabilir. Bu deneyde bağlantı bazında Procedure A güncelleme ve yeniden gerçekleşim sayaçları toplanmaz. Yerel UMi path loss kodu 6 GHz altında açık shadowing için 7 dB standart sapma kullanır. Bu, V19.1.0 dış ortam tablosundaki LOS/NLOS değerlerinden farklıdır.
- `--measurementMs` PHY’nin ölçüm penceresini, `--gridMs` düzenli çıktı aralığını kontrol eder. Bunlar kanal ayarlarından bağımsızdır. Ölçüm penceresini değiştirmek A3’e verilen rapor akışını da değiştirir. Aynı seed ve run ile geometri ve sunulan trafik tekrar kurulabilir. Handover kararı değiştiğinde radyo kaynakları ve PHY olay akışı da değişebilir.

## Çıktı sözleşmesi

| Dosya | İçerik |
|---|---|
| `arguments.txt`, `cells.csv` | Etkin seçenekler ile saha, sektör, hücre ID, azimut ve anten koordinatı eşlemesi |
| `measurements.csv` | `NrUePhy::ReportUeMeasurements` olayları. Zaman, IMSI, RNTI, serving ve ölçülen hücre, BWP, RSRP, RSRQ, konum ve hız. Konum ve hız pencere raporunun zamanına aittir. |
| `grid.csv` | 20 ms varsayılan adımla UE × hücre görünümü. `has_report=0` iken ölçüm alanları boştur. Aksi durumda gerçek son rapor, kaynak zamanı, yaşı ve `new_report` bayrağı saklanır. Aynı aralığa birden çok rapor düşerse sonuncusu görünümde, tamamı olay dosyasında bulunur. |
| `connections.csv` | UE RRC bağlantı olayları |
| `handover-start.csv`, `handover-success.csv`, `handover-error.csv` | UE RRC `HandoverStart`, `HandoverEndOk` ve `HandoverEndError` olayları. Son dosya bu UE izinin kapsamındadır. gNB tarafındaki tüm hazırlık ve kabul hatalarını veya tüm radyo bağlantısı hatalarını kapsamaz. |
| `traffic.csv`, `summary.csv` | UDP bayt sayaçları ve koşu özeti. Süre süreç başlatıldıktan itibaren simülasyon kurulumu, çalışma ve çıktı üretimini kapsar. Tepe RAM Linux `getrusage` sürecinin KiB cinsinden değeridir. Neighbor oranı, geçerli PHY rapor satırlarının içindeki neighbor payıdır. |

Tüm zaman damgaları simülasyon zamanıdır ve nanosaniye cinsinden tutulur. Aktif ölçüm akışı gerçek PHY raporlarını kullanır. Telemetri bileşenine SINR, zamanlayıcı PRB tahsisleri ve QoS için ayrı trace tüketicileri eklenebilir. Aynı IMSI/hücre/BWP/zaman anahtarları, ileride Python istemcisi için ölçüm ve kontrol verisinin hangi düğüm ve olaya ait olduğunu belirler.

## Yerel doğrulama sonuçları

ns-3.48 optimized derlemesinde örnekler ve testler açıktı. Derleme için en çok iki iş çalıştırıldı. Aşağıdaki dört koşu sırayla çalıştırıldı. Ham CSV’ler yerel `results/validation.yf51UN/` dizinindedir.

| Koşu | PHY penceresi | Duvar saati | Tepe RAM | PHY raporu | Neighbor raporu | Handover başlangıç / başarı / hata |
|---|---:|---:|---:|---:|---:|---:|
| 1 s | 20 ms | 24,43 s | 179.688 KiB | 17.150 | 14.700 (%85,71) | 10 / 10 / 0 |
| 1 s | 50 ms | 20,35 s | 180.488 KiB | 6.650 | 5.700 (%85,71) | 13 / 13 / 0 |
| 1 s | 200 ms | 20,59 s | 180.204 KiB | 1.400 | 1.200 (%85,71) | 8 / 8 / 0 |
| 10 s | 200 ms | 235,67 s | 207.404 KiB | 17.150 | 14.700 (%85,71) | 41 / 41 / 0 |

Dört koşunun her birinde 50 UE bağlandı ve 50 DL akışı veri aldı. 1 saniyelik koşularda ölçülen konum ve hız bileşenlerinin pencereler arası farkı en fazla yaklaşık 1e-10 oldu. Üç kısa koşunun her birinde 20 ms görünümü 17.150 satır üretti. Bu satırların sırasıyla 16.800, 6.650 ve 1.400’ünde yeni PHY raporu vardı. Neighbor payının aynı çıkması, bu ortak BWP koşularında her raporlama penceresinde her UE için bir serving ve altı neighbor hücre kaydedilmesinden kaynaklandı.

İlk derleme denemesinde `NrSpectrumPhy::GetChannel()` erişimi, metodun `protected` olması nedeniyle derlenmedi. Son sürüm ortak kanalı `SpectrumChannel` alıcı kayıtları üzerinden doğrular. A3 hata dosyası üretildi ve UE hata izine abone olundu. Bu dört koşuda hata olayı gözlenmediği için olaylı hata yolu uçtan uca doğrulanmış sayılmaz.

10 saniyelik koşuda planlanan en küçük yatay BS–UE mesafesi 10,645 m idi. UDP gönderici ve alıcı toplamları sırasıyla 6.208.000 ve 6.189.568 bayt oldu (%99,70). Bu oran simülasyon durduğu anda alınmış baytların payıdır. Düzenli görünümde 174.650 satır, ham olay dosyasında 17.150 PHY raporu vardır.

Ek 0,8 saniyelik ölçek kontrolünde 7 saha, saha başına 3 sektör ve 6 UE ile 21 hücre kuruldu. 6 UE bağlandı, 12 DL/UL akışının tamamı veri aldı ve 3 handover tamamlandı. İlk üç sektör denemesinde 240 derece azimut `UniformPlanarArray::BearingAngle` sınırını aştı. Azimutları [−π, π] aralığına dönüştürdükten sonra koşu geçti.

LOS/NLOS koşul güncellemesini sınamak için 7 saha, 8 UE, 1 saniye, 20 ms PHY penceresi, 20 ms Procedure A eşiği ve A3 kapalıyken iki koşu yapıldı. Her koşuda aynı IMSI/hücre/BWP için ardışık 20 ms aralıklı 2.688 gerçek RSRP rapor çifti karşılaştırıldı. `conditionMs=0` iken mutlak farkın 95. yüzdeliği 3,75 dB idi ve 20 dB’yi aşan çift yoktu. `conditionMs=20` iken bu değer 23,18 dB oldu ve 172 çift 20 dB’yi aştı. Bunlar bileşik PHY ölçümleridir. Bağlantı başına gerçek LOS/NLOS geçiş anları kaydedilmediğinden her sıçramanın nedeni ayrı ayrı belirlenmedi.

## Bilimsel doğrulama grafikleri

`plot-validation.py` önceki CSV’leri okur ve PNG ile vektör PDF üretir. Python ortamında Matplotlib ve NumPy gerekir. `--imsi` tekrar edilerek RSRP grafiğindeki UE’ler seçilebilir. Varsayılan seçim, en çok handover başlangıcı gözlenen üç UE’dir.

```bash
python3 scratch/handover-digital-twin/plot-validation.py \
    scratch/handover-digital-twin/results/validation.yf51UN \
    /tmp/hdt-figures
```

Topoloji grafiğinde önceki 20 ms grid kayıtları kullanılır. Handover konumları komşu konum örnekleri arasından doğrusal olarak kestirilir. RSRP grafikleri doğrudan 10 saniyelik koşunun ham PHY raporlarını gösterir. Serving örnekleri halkalarla, başlangıç ve tamamlanma zamanları farklı işaretlerle belirtilir. RSRQ dağılımı ham PHY raporlarından, hız dağılımı her IMSI ve zaman için tek grid konumundan, ölçüm yaşı dağılımı ise kaynak raporu olan grid satırlarından hesaplanır.

## DL SINR, PRB tahsisi, QoS ve geçiş analizi

| Yeni dosya | Kaynak, birim ve zaman aralığı |
|---|---|
| `dl-sinr.csv` | UE `NrUePhy::DlDataSinr` olayları. Serving hücrenin DL verisi için CQI yolunda hesaplanan, tahsisli RB’ler üzerinde ortalama doğrusal SINR. Pozitif sonlu değerler ayrıca dB’ye çevrilir. Kayıt olay bazlıdır. |
| `prb-slots.csv` | gNB `NrGnbPhy::SlotDataStats`. Pay, DATA ve MSG3 tahsisleri için gNB’nin rapor ettiği `Σ(aktif RBG × RBG başına PRB × tahsis sembolü)`. Payda, BWP’deki PRB sayısı × (slot sembol sayısı − CTRL sembol sayısı). İki terim de PRB-sembol. DL ve UL aynı slot istatistiğinde toplanır. Bu, PHY tahsis oranıdır. Zaman aralığı numerology 1 için 0,5 ms. Yalnız trace yayımlanan slotlar kaydedilir. Çok slotlu oran, payların toplamının paydaların toplamına bölünmesiyle hesaplanır. |
| `packet-rx.csv` | Uygulama `PacketSink::Rx`. Orijinal `UdpClient` `SeqTsHeader` sıra numarası ve gönderim zamanı paketten okunur. Alım zamanı − gönderim zamanı uygulamadan uygulamaya tek yön gecikmesidir (ns). Kayıt paket başına, tekrarlar ayrı işaretli. |
| `qos.csv` | Her IMSI ve yön için uygulama başlangıcından simülasyon bitimine kadar. Gönderilen paket sayısı `UdpClient::GetTotalTx` başarılı soket gönderim baytının sabit datagram boyutuna bölümüdür. Goodput, benzersiz alınan UDP datagram baytı × 8 / pencere süresi (bit/s). Datagrama SeqTs başlığı dahildir. Teslim edilmeyen paket oranı (başarılı gönderim − benzersiz alım) / başarılı gönderim. Bitişte hâlâ yolda olan paketleri de içerebilir. Ortalama gecikme yalnız benzersiz alımlara dayanır. |
| `handover-duration.csv` | UE `HandoverStart` ve `HandoverEndOk`; IMSI ve hedef hücreyle eşleştirilir. Süre iki UE olayı arasındaki farktır (ns). Başarısız veya eşleşmeyen girişimler ham dosyalarda kalır. |
| `ping-pong.csv` | Aynı UE’nin ardışık eşleşmiş başarılı A→B ve B→A geçişleri, iki tamamlanma arasındaki süre `--pingPongMs` değerine eşit veya daha küçükse yazılır. Varsayılan 1000 ms, 0 algılamayı kapatır. UE handover hatası eşleştirme zincirini keser. |

Ölçüm yoksa olay satırı üretilmez. Sıfır paydalı kullanım veya kayıp oranı, hesaplanamayan dB ve alım yokken ortalama gecikme boş bırakılır. Geçerli bir pencerede hiç alınan bayt olmaması ölçülmüş sıfır goodput’tur. Kanal güncelleme eşikleri, LOS/NLOS önbelleği ve Procedure A kapsamı önceki kurulumla aynıdır.

### Tek ve üç sektörlü kısa karşılaştırmayı tekrarlama

```bash
./ns3 build handover-digital-twin -j 2
results=$(mktemp -d /tmp/hdt-telemetry.XXXXXX)
for sectors in 1 3; do
    ./ns3 run --no-build "handover-digital-twin --duration=1 --ues=50 --sectors=$sectors --measurementMs=20 --srs=0 --output=$results/sectors-$sectors"
done
python3 scratch/handover-digital-twin/verify-output.py "$results"/sectors-*
```


Yerel karşılaştırmanın ilk 21 hücreli SRS açık koşusu 0,316428568 s’de `NrSpectrumPhy::StartRxSrs` içinde `Cannot RX SRS while TX` hatası verdi. Tek sektörlü önceki koşunun varsayılanını korumak için SRS varsayılan olarak açık bırakıldı. `--srs=0`, yerel NR zamanlayıcısında `EnableSrsInUlSlots` ve `EnableSrsInFSlots` özniteliklerini kapatır. Bu ayar iki sektör sayısı için aynı verilir. SRS’li yoğun sektör kurulumundaki eşzamanlı gönderim ve alım sorunu bu çalışma kapsamında model düzeyinde çözülmedi.

### Gözlem aşamasının ölçülen sonuçları

`results/telemetry.c8xMLJ/` kısa koşuları aynı 1 s süre, 50 UE, 20 ms PHY penceresi, UDP yapılandırması, seed ve run ile sırayla çalıştırıldı. SRS kapalı karşılaştırmada UE’ler oluşturma sırasıyla eşlendiğinde 2.450 konum örneğinin tamamı 1e-7 m toleransta eşleşti.

| Ölçüt | 7 hücre | 21 hücre |
|---|---:|---:|
| Duvar saati | 17,76 s | 29,96 s |
| Tepe RAM | 174,7 MiB | 245,1 MiB |
| Gerçek PHY raporu | 17.150 | 51.450 |
| Neighbor PHY raporu | 14.700 | 49.000 |
| DL SINR olayı | 2.399 | 2.493 |
| PRB slot olayı | 13.993 | 41.979 |
| Payda ağırlıklı PRB kullanımı | %2,79 | %1,13 |
| Bağlanan UE / veri alan DL akışı | 50 / 50 | 50 / 50 |
| Handover başlangıç / başarı / hata | 12 / 12 / 0 | 23 / 23 / 0 |
| Ping-pong (eşik 1.000 ms) | 1 | 1 |
| Alınan UDP baytlarının koşu sonundaki payı | %99,20 | %97,31 |
| Medyan uygulama paket gecikmesi | 2,591 ms | 2,579 ms |

İki SRS kapalı koşuda da ilk 0,5 ms’de hücre başına bir slot kaydı eksikti. Yerel PHY, `DoStartSlot` çağrılmadığı durumlarda bu trace’i üretmeyebilir. Eksik slotları kullanım paydasına eklemedik. İki koşuda toplam sunulan yük aynı olduğu için hücre başına kaynak kullanımı değişimi, yük veya kapasite için genellenebilir bir sonuç vermez.

SRS açık tek sektörlü regresyon koşusunda önceki 20 ms deneyinin `measurements.csv`, `grid.csv`, bağlantı, handover ve trafik CSV’leri bayt düzeyinde eşleşti. Ayrıca 7 hücre ve 8 UE ile 3 saniyelik, 0 dB histerezis ve 0 ms TTT kullanan bir duyarlılık koşusunda 16 DL/UL akışının tamamı veri aldı. 32 tamamlanmış geçiş ve 19 ping-pong eşlemesi ham olay dökümünden bağımsız olarak doğrulandı. Bu ayarlar duyarlılık kontrolüne özgüdür. Yeni koşularda gerçek handover hata satırı üretilmedi ve uzun süreli kanal davranışı yeniden ölçülmedi.

Önceki 10 s koşusundan grafiğe alınan IMSI’ler 19, 7 ve 21. Serving ve neighbor RSRQ medyanları sırasıyla −11,17 ve −41,20 dB. UE hız medyanı 9,92 m/s, mevcut raporların grid üzerindeki yaş medyanı 90 ms. Önceki 1 s koşularında 20, 50 ve 200 ms PHY pencerelerinin düzenli görünümde yeni rapor payları sırasıyla %97,96, %38,78 ve %8,16.

## Başlangıç hücre seçimi

`--association=closest` varsayılanı mevcut `NrHelper::AttachToClosestGnb` çağrısını kullanır. `score` ve `matched-closest` modları bağlanmadan önce aynı aday taramasını yapar. İlki en yüksek skoru, ikincisi en yakın hücreyi seçer. Ortak ön tarama bağlantı koşullarının, kanal önbelleğinin ve rastgele sayı tüketiminin başlangıçta eşlenmesini sağlar. Tarama yalnızca başlangıçta yapılır. Hareket sırasındaki RSRP, önceki gibi PHY ölçüm izinden gelir.

Bağımsız aday skorları yerel `NrInitialAssociation::GetCellRsrps()` ile tüm gNB’ler geçici olarak 30 dBm’deyken hesaplanır. Sonra her gNB için `gerçek Tx dBm − 30 dBm` eklenir ve gerçek PHY güçleri geri yüklenir. Bu, sabit PRB güç dağılımında PSD’nin verici gücüyle doğrusal ölçeklenmesini kullanır ve ham uygulamadaki dBm sayısının ikinci kez çarpılmasını ortak bir sabite indirger. Sütunlar dB cinsinden karşılaştırmalı seçim skorudur. Mutlak RSRP kalibrasyonu yapılmamıştır. `initial-candidates.csv` her IMSI ve aday hücre için mesafe, Tx gücü, referans skoru, düzeltilmiş skor ve seçim bayraklarını saklar.

`--associationAudit=1` doğal yardımcı ile hücre başına sıfırlanan hesap yolunu, ters aday sırasını ve ilk hücre için 30, 40, 0 ve −5 dBm değerlerini kontrollü dener. `--association=native-audit` gerçek `AttachToMaxRsrpGnb` çağrısını da çalıştırır. Bu tanılama modları normal üretim koşusuna eklenmez. `--firstGnbPowerOffsetDb` aday gücünü deneyin geri kalanında da değiştirmek gerektiğinde kullanılabilir.

```bash
./ns3 build handover-digital-twin -j 2
result=$(mktemp -d /tmp/hdt-association.XXXXXX)
./ns3 run --no-build "handover-digital-twin --sites=2 --ues=1 --duration=0.25 --traffic=none --stationarySeconds=0.2 --condition=LOS --shadowing=0 --association=native-audit --associationAudit=1 --output=$result/audit"
for sectors in 1 3; do
    for policy in matched-closest score; do
        ./ns3 run --no-build "handover-digital-twin --duration=2 --stationarySeconds=0.6 --measurementMs=20 --sectors=$sectors --srs=0 --association=$policy --output=$result/$sectors-$policy"
    done
done
python3 scratch/handover-digital-twin/verify-association.py "$result" --audit "$result/audit"
```

Handover, başlangıç olayının zamanına göre durağan `[0, 0.6)` veya hareketli `[0.6, 2)` döneme atanır. Hareket başladıktan sonraki olaylar tek başına hareketin nedensel etkisini ölçmez.

### Başlangıç seçiminin doğrulama sonuçları

Tam koşu çıktıları `results/association.GGpgW0/` altında. `audit/` ilk tanılama denemesinin kısmi çıktısıdır. Gecikmeli native çağrı, ömrü biten UE kapsayıcısının iterator’ına erişti ve durdu. Düzeltme ana simülasyonun UE kapsayıcısını zamanlanmış çağrı boyunca yaşamda tutar. Başarılı tekrarlar `audit-native/`, `audit-native-low-power/` ve `audit-low-power/` altında.

Kontrollü iki hücreli ve sabit LOS koşusunda, `GetCellRsrps()` pozitif güçlerde adayların ters sırada taranmasıyla aynı sonucu verdi. Doğal `FindAssociatedGnb()` yolunda 30/30 dBm iken aday sırası bir hücrenin skorunu 3,335 dB değiştirdi. Bunun nedeni `ComputeMaxRsrp()` içindeki ortak maksimumun hücre başına sıfırlanmaması. 30→40 dBm artışında yerel ham skor 11,249 dB değişti. Doğrusal PSD artışı 10 dB, fazlalık `10 log10(40/30)`. 0 ve −5 dBm’de ham bağımsız hesap ilk hücreyi listeden çıkardı. Ortak referans hesabı −5 dBm için sonlu skor üretti ve gerçek bağlantı ikinci hücreye kuruldu.

| Hücre | Yöntem | Durağan başlangıç | Hareketli başlangıç | Başarı / hata | Süre | Tepe RAM |
|---:|---|---:|---:|---:|---:|---:|
| 7 | Eşlenmiş closest | 13 | 12 | 25 / 0 | 37,11 s | 178,5 MiB |
| 7 | Skor | 15 | 8 | 23 / 0 | 38,95 s | 178,6 MiB |
| 21 | Eşlenmiş closest | 16 | 12 | 28 / 0 | 55,43 s | 251,8 MiB |
| 21 | Skor | 12 | 18 | 30 / 0 | 56,53 s | 253,0 MiB |

Tüm koşularda 50 UE bağlandı, 50 DL akışı veri aldı. Aday skorları her çiftte bire bir eşleşti. En yakın ve en yüksek skorlu aday 7 hücrede 14/50, 21 hücrede 23/50 UE için ayrıştı. Skor tabanlı seçim durağan dönemde 7 hücrede iki ek olay, 21 hücrede dört daha az olay üretti. Bağlantı sonrası PHY raporları trafik, girişim ve serving rolünden etkilendiği için başlangıç skoru ile aynı nicelik değildir. Sonuçlar tek eşlenmiş seed/run çiftine aittir.

### LOS/NLOS modelleme incelemesi

- Yerel `NrChannelHelper`, `UMi / Buildings / ThreeGpp` ile UMi path loss ve ThreeGpp fast fading nesnelerine aynı `BuildingsChannelConditionModel` nesnesini bağlar. Düğümlere `BuildingsHelper::Install` ile bina bilgisi gerekir. Dış ortamda doğru parçası bir bina kutusuna değdiğinde NLOS oluşur. Bu geometri boyunca tutarlı bir durum verir ve kutu sınırında keskin geçiş oluşturabilir. Model bir yansıma veya kırınım çözücüsü içermez. Küçük çalışma zamanı kontrolü LOS→NLOS→LOS için yaklaşık 85,49→104,64→85,49 dB path loss üretti ve her durumda kanal matrisi oluştu. Test düzeneğinde LOS ile NLOS konumlarının geometrik mesafesi de değişir.
- UMi’nin `Default` modeli pozitif `conditionMs` ile yeniden çekiliş yapar. Procedure A, aynı durumdaki kanal parametrelerini ilerletir. Uzamsal korelasyonlu rastgele LOS alanı gereken bir deney için `ChannelConditionModel` türetip aynı nesneyi path loss ve fading’e vermek mümkündür. Korelasyon alanı ve sınır geçişleri ayrıca doğrulanmalı. Bina denetimi en kötü durumda sorgu başına bina sayısıyla doğrusal büyür. Alan modeli örnekleme/önbellek gerektirir. Hazır sabit durum/yeniden örnekleme en düşük maliyetli referans olarak kalır.
- `SpectrumChannel::Gain` birleşik skaler yayılım kazancını verir. Saf path loss ve shadowing yerel 3GPP modelinde ayrı hesaplanıyor, fakat halka açık ayrı trace bulunmuyor. Gerçekleşimi olduğu anda kaydetmek için bu hesap yolunda yerel izleme gerekir. Ek `CalcRxPower` çağrısı shadowing ve koşul önbelleğini değiştirebilir. LOS/O2I ve açı tabanlı blockage için mevcut `ThreeGppChannelModel::GetParams()` önbelleği okunabilir. Blockage vektörü küme başına dB cinsindedir. Veri yoksa boş bırakılmalı.
- Kontrollü ek kayıp için `MatrixPropagationLossModel`, skaler UMi modelinin zincirinin sonuna bir kez bağlanabilir. `DefaultLoss=0` ve zamanlanmış `SetLoss` ile bağlantıya seçilen aralıklarda sabit ek dB uygulanır. Aynı engel LOS/NLOS, yerleşik blockage ve bu ek kayıp üzerinden tekrar temsil edilmemeli. Bağımsız kontrol `[10,20)` ms aralığında 12 dB ek kaybı uyguladı ve 5/15/25 ms örneklerinde 0/12/0 dB ölçtü. Bu kontrol referans ağın varsayılan kanalını değiştirmedi.
- NetSimulyzer modülünün yayımlanan v1.0.17 sürüm notu ns-3.47 uyumluluğunu belirtiyor. Yerel 3.48 derlemesi ve 5G-LENA v5.1 bağdaştırması bu aşamada denenmedi. Binalar `BuildingConfigurationHelper`, serving/neighbor çizgileri `LogicalLinkHelper`, RSRP `XYSeries`, LOS/NLOS ve handover olayları durum/olay izleriyle gösterilebilir. Renkler ve çizgi değişimleri için NR trace bağdaştırıcısı gerekir. Kayıt sıklığı ve bağlantı sayısı JSON boyutunu belirleyeceğinden seçilmiş UE’lerle sınamak daha düşük maliyetlidir.

Eski `closest` çağrısı yeni ikiliyle 1 saniye boyunca yeniden denendi. Önceki 20 ms referans koşusundaki ölçüm, grid, bağlantı, üç handover olay dosyası ve trafik dosyaları bayt düzeyinde eşleşti.

## Proje hafızası

- [AGENTS.md](AGENTS.md) çalışma kuralları
- [DECISIONS.md](DECISIONS.md) yöntem ve kapsam kararları
- [SIMULATION_PARAMETERS.md](SIMULATION_PARAMETERS.md) referans ve geçici deney ayarları
- [VALIDATION.md](VALIDATION.md) ölçülen kısa deney sonuçları
- [PROGRESS.md](PROGRESS.md) tamamlanan işler ve açık araştırma konuları

## Pilot veri hazırlığı

`--evaluationStart` değerlendirme sınırını saniye cinsinden `arguments.txt` içine kaydeder. İlk bağlantı, kanal ve trafik simülasyonu bu sınırdan önce normal çalışır. Ham olayların tümü saklanır.

UE başına trafik aralığını değiştirmek için `--trafficDemandFile` kullanın. Dosya başlığı `ue_index,interval_ms`. Dizinler sıfır tabanlıdır ve yalnız listedeki UE’ler için ortak `--packetIntervalMs` değerini geçersiz kılar. Etkin akışlar `traffic-demand.csv` içine kaydedilir.

- Referans için ortak paket aralığı, bina ailesi için ayrıca `--condition=Buildings --buildingsFile=...` kullanılır.
- Dengesiz aileye `--trafficDemandFile=...` eklenir. Bina ve dengesiz birleşimi iki seçenek birlikte verilerek kurulur.
- [VALIDATION.md](VALIDATION.md) kısa koşu sonuçlarını ve 30 saniyelik projeksiyonları içerir. [DECISIONS.md](DECISIONS.md) veri anahtarı, ölçüm yaşı ve hedef sözleşmesi taslağını içerir.

## Kayıt oynatıcı

Python ortamını açın, bağımlılıkları yükleyin ve ns-3 kökünden uygulamayı başlatın.

```bash
python3 -m venv .venv-hdt-viewer
source .venv-hdt-viewer/bin/activate
python -m pip install -r scratch/handover-digital-twin/viewer/requirements.txt
python -m streamlit run scratch/handover-digital-twin/viewer/app.py --server.address 127.0.0.1
```

Terminaldeki yerel adresi açın. Sol menüden deney, UE ve PRB grafiği için hücre seçin. `pilot-prep.0RSRSf/combined-low-background` bina ve LOS/NLOS için, `pilot-prep.0RSRSf/antenna-2x2` 21 hücre ile handover için örnek. Ağ sekmesindeki kaydırıcı ve Oynat/Duraklat düğmeleri konum karelerini değiştirir. Radyo grafikleri seçili UE’nin tüm koşudaki ham raporlarını, yük sekmesi hücre PRB geçmişini ve seçili UE’nin QoS ölçümlerini gösterir. Farklı bir sonuç kökü için çalıştırmadan önce `HDT_RESULTS_ROOT` ayarlanabilir.

Oynatıcı kayıtlı verileri okur ve simülasyon başlatmaz. Bağlantılar griddeki serving hücreden, LOS/NLOS son geometrik örnekten, handover konumu önceki son kayıtlı UE konumundan alınır. Plotly uzun koşularda yaklaşık 200 konum karesi ile son konumu gösterir. Ölçüm grafiklerinde bu kare azaltımı uygulanmaz. PRB renkleri gözlenen, bitmiş 20 ms BWP 0 tahsis pencerelerine dayanır. Eksik LOS/NLOS veya PRB gri, olmayan ölçümler boş gösterilir.

[DECISIONS.md](DECISIONS.md) nedensel birleştirme ve harici handover tasarımını, [VALIDATION.md](VALIDATION.md) kayıt denetimini içerir.

## Açık çevrim harici handover

A3 normal çalıştırmada varsayılan olarak etkindir. Bu küçük doğrulama ayrı bir NoOp kolunda Python karar dosyasının gerçek NR/X2 geçişine dönüşmesini sınar. ns-3 kökünden aşağıdaki komutları sırayla çalıştırın.

```bash
./ns3 build handover-digital-twin -j 2
p=$(mktemp -d /tmp/hdt-external.XXXXXX)
base="--sites=2 --ues=1 --condition=LOS --duration=0.8 --measurementMs=20 --trafficStart=0.05 --packetIntervalMs=5 --srs=0"
./ns3 run --no-build "handover-digital-twin $base --output=$p/a3"
./ns3 run --no-build "handover-digital-twin $base --handover=0 --output=$p/reference"
python3 scratch/handover-digital-twin/external-handover-pilot.py generate "$p/reference" "$p/decisions.csv"
./ns3 run --no-build "handover-digital-twin $base --handover=0 --handoverDecisions=$p/decisions.csv --output=$p/external"
python3 scratch/handover-digital-twin/external-handover-pilot.py audit "$p/external"
```

Karar dosyasında `time_ns,imsi,target_cell` başlığı kullanılır. Durum izleri `external-handover-events.csv` ve özgün RRC olay kayıtlarında, paket teslimi ile QoS mevcut `packet-rx.csv`, `qos.csv` ve `traffic.csv` çıktılarında bulunur. [DECISIONS.md](DECISIONS.md) anten modellemesini, kontrol protokolünü ve ilerideki çift yönlü bağlantı tasarımını açıklar.

## Aşama 1 — Çevrimdışı karar motoru

ns-3 kökünden, yeni bir çıktı dizini kullanarak çalıştırın. Python standart kütüphanesi yeterli.

```bash
project=scratch/handover-digital-twin
run="$project/results/pilot-prep.0RSRSf/antenna-2x2"
out=$(mktemp -d /tmp/hdt-replay.XXXXXX)
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s "$project/decision_engine" -v
PYTHONDONTWRITEBYTECODE=1 python3 "$project/decision_engine/replay.py" "$run" "$out/a3"
PYTHONDONTWRITEBYTECODE=1 python3 "$project/decision_engine/replay.py" "$run" "$out/rsrp-prb" --policy rsrp-prb
```

`evidence.csv` karar ve bekleme gerekçelerini, kaynak/hedef RSRP ve yaşlarını, PRB ve TTT kanıtını kaydeder. `matched.csv` yerleşik A3 ile eşleşen olayları, `summary.json` ayarları ve metrikleri gösterir. `external-decisions.csv` hem başlangıç hem değerlendirme aşamasındaki kararları mevcut bağdaştırıcı biçiminde verir. Serving bağlamı kaynak koşudan gelir ve farklı politika simülatörde çalıştırıldığında değişebilir. [DECISIONS.md](DECISIONS.md) değerlendirme sınırlarını tanımlar.

## Aşama 2 ve 3 — Veri seti ve tahmin

Python 3.14 ile doğrulanan bağımlılıklar `dataset/requirements.txt` içindedir. Mevcut ham koşuyu Parquet'e çevirmek için ns-3 kökünde aşağıdaki komutları kullanın.

```bash
project=scratch/handover-digital-twin
python3 -m venv /tmp/hdt-ml-venv
/tmp/hdt-ml-venv/bin/pip install -r "$project/dataset/requirements.txt"
PYTHONDONTWRITEBYTECODE=1 /tmp/hdt-ml-venv/bin/python "$project/dataset/build.py" \
  PATH_TO_COMPLETED_RUN NEW_DATASET_DIR --family reference --split pilot
```

`examples.parquet` aday satırlarını, `coverage.json` ise özellik sözleşmesini, hedef kapsamını ve koşu grubunu içerir. Eğitim komutuna yalnızca farklı gruplardaki `train`, `validation`, `test` veri dizinlerini verin.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/hdt-ml-venv/bin/python \
  "$project/dataset/train.py" NEW_MODEL_DIR TRAIN_DATA VALIDATION_DATA TEST_DATA
```

`dataset/run-campaign.sh` başarılı 30 s referans koşusunu denetleyip `dataset/campaign.tsv` listesindeki kısa bağımsız koşuları sırayla çalıştırır. Her ham klasör saklanır. Modelin ve grafiklerin adları `report.json` ile birlikte model çıktı dizininde bulunur.

30 s referans pilotu ve bağımsız kısa kampanyayı yeniden çalıştırmak için yeni sonuç kökü açın. Komutlar seri çalışır.

```bash
project=scratch/handover-digital-twin
out=$(mktemp -d "$project/results/ml-pilot.XXXXXX")
/usr/bin/time -v -o "$out/reference.time" ./ns3 run --no-build \
  "handover-digital-twin --sites=7 --sectors=3 --ues=50 --duration=30 --evaluationStart=2 --measurementMs=20 --gridMs=20 --trafficStart=0.15 --packetSize=1200 --packetIntervalMs=12 --directional=1 --downtilt=6 --srs=0 --gnbRows=2 --gnbColumns=2 --output=$out/reference" \
  > "$out/reference.log" 2>&1
bash "$project/dataset/run-campaign.sh" "$out" /tmp/hdt-ml-venv/bin/python
```

## Aşama 4 — Canlı dijital ikiz

Python ve ns-3 süreçleri yerel Unix soketinde 20 ms simülasyon bariyerleriyle eşleşir. Artımlı grid ve PRB CSV'lerinin tamamlanmış bayt sınırları soket mesajında iletilir. Aşağıdaki örnek, kontrollü iki hücre koşusunda servis bağlantısına ek zayıflama uygulayıp gerçek NR/X2 geçişini tetikler.

```bash
project=scratch/handover-digital-twin
./ns3 build handover-digital-twin -j 2
out=$(mktemp -d "$project/results/live-stage4.XXXXXX")
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  /tmp/hdt-ml-venv/bin/python "$project/twin/run.py" "$out/controlled" --policy rf-prb \
  --scenario '--sites=2 --ues=1 --condition=LOS --duration=0.9 --evaluationStart=0.16 --trafficStart=0.05 --packetIntervalMs=5 --srs=0 --tttMs=80 --attenuationUe=0 --attenuationGnb=0 --attenuationDb=35 --attenuationStart=0.24 --attenuationEnd=0.8 --twinDelayMs=5'
```

`a3`, `prb`, `rf` ve `rf-prb` politika seçenekleri aynı çalışma yolunu kullanır. `twin/audit.py` ile zamanlama, QoS, geçiş ve özellik uyumu denetlenir. Streamlit arayüzünde canlı deney klasörünü ve IMSI'yi seçip **Dijital ikiz** sekmesini açın. Aday seçimi güncel/tahmini farkı ve yükü gösterir. Karar ve NR olay tabloları aynı koşunun ölçülmüş kayıtlarına dayanır.

## Ayrı PacketRusher laboratuvarı

Bu komutlar ns-3 kökünden başlayan bağımsız laboratuvarı kullanır. Her çalıştırma yeni bir koşu klasörü ister.

```bash
cd ../packetrusher-lab
export PYTHONPATH="$PWD/pydeps"
export PYTHONDONTWRITEBYTECODE=1
unshare -Urn python3 lab-final.py runs/NEW_RUN
python3 analyze.py runs/NEW_RUN
```

Mevcut kontrollü ikiz kararını kullanmak için `lab-final.py` komutuna ikinci argüman olarak `../ns-3-dev/scratch/handover-digital-twin/results/live-stage4.Dj8Q0M/controlled-final/twin-commands.csv` verilir. Yayımlanan hazır sonuçlar `runs/baseline` ve `runs/twin-replay` altındadır.

## Canlı politika performans deneyleri

Sıralı 10/30/60 s kampanyası, rota doğrulaması, metrikler ve kayıtlı PacketRusher komut köprüsü [deney kılavuzunda](research/LIVE_PERFORMANCE.md).
