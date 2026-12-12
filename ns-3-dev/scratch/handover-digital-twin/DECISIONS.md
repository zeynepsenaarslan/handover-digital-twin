# Teknik kararlar

## Başlangıç ilişkisi ve karar izleri

`closest` varsayılanı ve bağımsız `score` alternatifi korunuyor. Skor ile zamana bağlı PHY güç ölçümleri farklı hesap yollarından gelir. Eşlenmiş deneyler iki kolda da aynı aday taramasını ve rotaları kullanır. Bu tarama erken handover araştırması içindir.

`RecvMeasurementReport` gNB’ye ulaşan kuantalanmış raporu gösterir. UE içindeki filtre durumunun tam değerleri ve A3 zamanlayıcısı bu izde görünmez. Ham PHY serisinden L3 denklemini yeniden uygulamak bağımsız mühendislik kontrolüdür. RRC olayları aynı IMSI, RNTI, kaynak ve hedef hücre için en yakın önceki raporla eşleştirilir.

## Engel geometrisi ve ek kayıp

`Buildings` koşulu UMi path loss ve 3GPP fading için ortak koşul nesnesi kullanır. Ölçüm CSV’si, aynı deterministik geometrinin düzenli gözlemidir. Varsayılan stokastik UMi koşulu korunur.

Yapay ek yayılım parametresi yalnız kontrollü fiziksel kanal müdahalesi olarak kullanılır. Skaler zincirin sonundaki `MatrixPropagationLossModel` kaybı bir kez uygular. Bina geometrisi ile matris kaybı ayrı koşularda tutulur, böylece deney aynı engelin etkisini iki kere sayamaz. Bina geometrisindeki LOS/NLOS gözlemleri CSV’ye elle eklenmez.

## Yük ve antenler

Yük deneyleri 24 UE, tek yön DL ve sabit paket büyüklüğüyle önce paket aralığını, sonra orta yükte bant genişliğini değiştirir. Yük sınıfını gerçekleşen payda ağırlıklı PRB-sembol oranı tanımlar. Aynı trafik aralığı farklı bant genişliği, UE dağılımı veya kanal koşullarında farklı yük üretebilir.

1×1 izotropik kurulum regresyon için düşük maliyetli referans. 1×1 3GPP yönlü eleman sektör geometrisini, 2×2 dizi yönlülükle birlikte dizi ağırlıklarını sınar. 4×4 ve üzeri diziler için pilot profil gerekir. Kanal matrisindeki anten çifti boyutu ve PRB başına işlemler büyür. Direct Path, konumu bilen ideal bir yönteme dayanır. NLOS hüzme keşfi ve izleme için ayrıca bir politika seçimi gerekir.

## Görselleştirme

NetSimulyzer bağımsız gözlem katmanı olarak değerlendiriliyor. v1.0.17 sürümündeki açık uyumluluk referansı ns-3.47. 3.48 derleme ve çalışma testi açık. Geometri ve ağ doğrulaması yerel CSV ve mevcut çevrimdışı grafiklerle devam eder. [NetSimulyzer sürüm notu](https://github.com/usnistgov/NetSimulyzer-ns3-module/releases/tag/v1.0.17)

## Pilot değerlendirme sınırı

`evaluationStart`, çevrimdışı değerlendirme başlangıcını simülasyon saniyesi olarak kaydeder. Simülasyonun zamanlayıcısı, hareketlilik, kanal ve RRC bu sınırda sıfırlanmaz. Ham olaylar ilk andan itibaren kalır. Handover istatistiği başlangıç olayıyla sınıflandırılır. Sınırdan önce başlayan ve sonra tamamlanan geçişler başlangıç dönemine aittir. Sınırda hâlâ geçişte olan UE’ler için temiz bir bağlantı başlangıcı gereken analizde ilk kararlı duruma kadar maske kullanılır. `stationarySeconds` bağımsız fiziksel ayardır. Başlangıç sınırı geniş koşular için kısa bir ön ölçümle, bağlantı ve erken geçişlerin yatışmasına göre seçilmeli.

## Senaryo aileleri

| Aile | Ayar bileşimi |
|---|---|
| Referans | `condition=Default`, ortak `packetIntervalMs` |
| Bina | `condition=Buildings`, `buildingsFile`, ortak paket aralığı |
| Dengesiz | `condition=Default`, `trafficDemandFile`, listede olmayan UE için ortak paket aralığı |
| Bina ve dengesiz | `condition=Buildings`, `buildingsFile`, `trafficDemandFile` |

Talep CSV’si `ue_index,interval_ms` sütunlarını kullanır. UE dizini sıfır tabanlıdır. Akış talebi UE ile taşınır, handover sonrasında hedef hücreye gider. Hücreye sabit dış yük istenirse ayrı bir deney tanımı gerekir. `traffic-demand.csv` koşuda kullanılan UE dizini, IMSI, yön, başlangıç, aralık, paket boyutu ve nominal hızı yeniden üretilebilir biçimde saklar.

## Olay kapsamı

UE `HandoverStart`, `HandoverEndOk`, `HandoverEndError` bağlıdır. Son iz, UE’nin handover sırasındaki bazı başarısızlık yollarını, örneğin hedefe rastgele erişim hatasını verir. X2 hazırlık reddi, kaynak/hedef gNB bekleme zaman aşımı, preamble olmaması ve bütün RLF’ler bu CSV’den sayılamaz. Yerelde gNB `HandoverFailureNoPreamble`, `HandoverFailureMaxRach`, `HandoverFailureLeaving`, `HandoverFailureJoining` ve çeşitli X2 işleme yolları mevcut. Bu pilotta gNB hata izleri bağlanmadı.

UE `RadioLinkFailure`, `RadioLinkFailureCause`, `StateTransition` ve `PhySyncDetection` mevcut. Sebep izi CONNECTED_PHY_PROBLEM yoluna bağlıdır. gNB `NotifyConnectionRelease` normal eski context temizliğinde de çalışabileceğinden RLF veya kullanıcı kesintisi olarak doğrudan sayılamaz. Bu proje şu anda ilk ve tekrar `ConnectionEstablished` olaylarını kaydediyor. Kesintinin UE RRC seviyesinde başlangıcı ve yeniden bağlantı süresi için ayrı durum makinesi ve izler gerekli. `packet-rx.csv` ile veri teslim boşluğu gözlenebilir. Kaynak paket göndermediğinde veya kuyruk varken salt alım boşluğu radyo kesintisi kanıtı sayılmaz. QoS bitiş açığı, yolda kalan paketleri ve gerçek kaybı birlikte içerir.

## Veri seti sözleşmesi taslağı

| Dosya | Koşu kimliği dışında anahtar veya zaman alanı |
|---|---|
| `cells.csv` | `cell`, site/sektör ve konum eşlemesi |
| `measurements.csv` | `time_ns, imsi, measured_cell, bwp`. Servis hücresi o andaki bağlamdır. |
| `grid.csv` | Aynı çift anahtarı ve düzenli `time_ns`. `report_time_ns` kaynak olayı, `age_ns=time_ns-report_time_ns`. |
| `los-state.csv` | `time_ns, imsi, cell`. Geometrik örnek ve tek BWP varsayımı. |
| `dl-sinr.csv` | `time_ns, imsi, serving_cell, bwp`. Olay bazında, aynı zaman/UE için birden fazla ölçüm olabilir. |
| `prb-slots.csv` | `time_ns, cell, bwp` ve slot. Oran için önce pay ve paydaları topla. |
| `rrc-measurements.csv` | `time_ns, imsi, serving_cell, rnti, measurement_id, measured_cell`. RRC rapor anı ve kuantalanmış değer. |
| `handover-*.csv`, `connections.csv` | IMSI ve zaman, olay türüne göre kaynak/hedef. RNTI hücreye bağlıdır ve değişebilir. |
| `packet-rx.csv`, `qos.csv` | Pakette IMSI/yön/sequence ve Tx/Rx zamanları, QoS’de IMSI/yön ve toplama penceresi. |
| `traffic-demand.csv` | IMSI/yön, UE oluşturma dizini ve etkin trafik girdisi. |

Özellikler karar anı `t` itibarıyla mevcut olaylardan, geriye dönük zaman birleştirmesiyle alınır. `has_report=0` eksikliği, `new_report=0` geçmiş raporun taşındığını belirtir. SINR veya LOS raporu bulunmayan anlarda boşluk maskelenir. RRC kuantalanmış değeri PHY ile aynı ölçüm kabul edilmez.

RSRP hedefi için `t` anında servis hücresi S ve aday C dondurulur. `h=100/200/500 ms` için `Y=P_C(t+h)-P_S(t+h)` dB cinsinden, yalnız iki gerçek PHY raporu da tam hedef anında mevcutsa hesaplanır. İstenirse başlangıç farkı çıkarılarak değişim hedefi türetilir. Gelecekte farklı bir hücreye bağlanmış UE için S ve C kimlikleri korunur. Aday seçimine gelecek verisi girmez. Hedef anında rapor yoksa veya zaman koşu sonunu aşıyorsa hedef boştur. Farklı zaman toleransı kullanılacaksa önce sürümü ve sınırı sabitle. Olay sınıflandırmasında `(t,t+h]` aralığındaki başarı/başarısızlık farklı hedeftir. RLF kaydedilmeyen koşularda RLF label üretme. Train/test bölmesi zaman satırıyla değil, koşu ve seed/rota gruplarıyla yapılır.

Paketin gecikmesi ancak `rx_time_ns` anında bilinir. PRB izi gerçekleşen RF doluluğu ölçümü yerine slot başında bilinen tahsisi verir. Tamamlanan geçmiş slotu özellik olarak kullanırken slot bitişi esas alınır. Aynı zaman damgasına sahip olaylarda CSV sıra düzeni dosyalar arasında ortak bir toplam sıra sağlamaz. Aynı-an politikası analizde sabitlenmeli ve satır indisleri zaman yerine kullanılmamalı.

Pilot 20 ms görünümünde değerlendirilen tüm satırların kaynak raporu 20 ms yaşındaydı. Aynı zaman damgasındaki grid olayı PHY raporundan önce çalışabildiği için `new_report=1` ile yaş 20 ms birlikte görülebilir. Karar zamanı grid seçilirse hedef ufku grid zamanından ölçülür, kaynak rapor zamanından ölçülmez.

Kesinti sonrası en son tamamlanan değerlendirmede kaynak CSV’ler ve yeniden üretilebilir son JSON esas alındı. Örtüşen ilk koşular karşılaştırmalı süre/RAM hesabının dışında tutulur. 30 s pilotta hata ile sonlanan, süre sonunda hâlâ açık ve başarıyla kapanmış olaylar ayrı durumlar olarak tutulmalı.

## Karar anı için nedensel birleştirme

Belirleyici anahtar `run_id, imsi, bwp, t_ns`. Aday satırı için `candidate_cell` eklenir ve `serving_cell_at_t` ayrı tutulur. Birleştirme bölümleri koşu, IMSI, BWP ve ölçülen hücredir. PHY raporu için gridin `report_time_ns` alanından ham satıra bağlanılır. `age_ns=t_ns-report_time_ns` ve `new_report` ayrı özelliklerdir. Eş zamanlı olay sırası bilinmeyen kaynaklarda güvenli kural `available_at_ns < t_ns`. Kaynağın karar öncesi yayımlandığı açıkça kaydedilmişse `<=` kullanılabilir. Mevcut grid, simülatörün karar anındaki görünümünü doğrudan taşır.

- RSRP ve RSRQ için kaynak zamanını ve o zamanki `serving_at_report` alanını koru. Handover sonrası önceki serving ölçümünü yeni serving ölçümü olarak yeniden etiketleme.
- SINR sorgusu o andaki serving hücre ve BWP ile sınırlı. PRB için bitmiş slotların pay ve paydalarını ayrı topla. LOS/NLOS için yalnız geometrik gözlem bulunan koşuda geçmiş örneği ve yaşını kullan. QoS paket gecikmeleri yalnız alım anından sonra bilinir. Tüm koşu QoS özetini özellik olarak birleştirme.
- Gözlem yoksa boş değer ve maske. Taşınan gözleme yaş ekle. Yaş eşiklerini, özellik penceresini ve aday politikalarını karşılaştırmadan önce sabitle. RNTI değişebildiği için UE kimliği olarak IMSI kullan.
- t anında mevcut ölçümlerle aday C ve serving S belirlenir. 100/200/500 ms için `P(C,t+h)-P(S,t+h)`, aynı iki hücreye ait tam hedef anındaki iki ham PHY örneğinden üretilir. Hedef anına kadar handover olsa da hücre çifti sabit kalır. Ham çift yoksa eksik, koşu sonu aşılırsa sansürlü. Geleceğe bakarak aday seçilmez ve taşınmış ölçüm hedef yerine kullanılmaz. Olay hedefleri ayrı tutulur ve mevcut hata/RLF iz kapsamına bağlıdır.
- Eğitim ve değerlendirme grupları seed/rota/koşu ailesi bazında ayrılır. Aynı eşlenmiş rotanın varyantları bölmeler arasında dağılmaz. Ölçekleme ve doldurma parametreleri yalnız eğitim bölümünden belirlenir.

30 s pilot için geçici aday ilk **2 s başlangıç**, ardından **[2,30) değerlendirme**. Önceki kısa koşularda ilk düzeltici olaylar 0,3 s çevresinde görüldü. 2 s, bağlantı, A3 zamanlayıcısı ve trafik yerleşimi için kısa deneydeki 0,35 s sınırından daha geniş pay bırakır. İlk pilotta bağlantı zamanları, handover ve yük zaman serileriyle sınır kontrol edilmeli. Başlangıçta başlayan handover ayrı sınıflandırılır. Bütün ufuklar için ortak karar kümesi istenirse `t < 29.5 s`; ufuk bazında analizde her ufuk kendi bitiş sınırını kullanır.

## Python hedefiyle gerçek handover yolu

Yerel `NrHelper::HandoverRequest(delay, ueDev, sourceGnbDev, targetCellId)` veya hedef cihaz overload’u kullanılabilir. `delay`, çağrı anından itibaren bağıl ns-3 süresidir. Yürütme anında yardımcı UE’nin RNTI’sini okur. Kaynak cihazı çağrıda verilen cihaz olarak tutar. Bu yüzden Python kararından sonra kaynak değişmiş olabileceği için, kaynak çözümleme ve doğrulama simülasyon olayının içinde yapılmalıdır.

Bağdaştırıcı, IMSI’den UE’yi, UE RRC `GetCellId/GetRnti/GetState` üzerinden güncel kaynağı çözer. Hedef hücrenin varlığını, kaynaktan farklı olduğunu, X2/EPC yapılandırmasını ve UE ile kaynak `NrUeManager` durumlarının `CONNECTED_NORMALLY` olduğunu kontrol eder. RNTI geçerli olmalı ve kaynak yöneticisinin IMSI’si eşleşmeli. Geçiş sürerken komut engellenir. Yürütme aynı simülasyon olayında doğrudan `NrGnbRrc::SendHandoverRequest(rnti,targetCellId)` üzerinden yapılabilir. Buradan `NrUeManager::PrepareHandover` ve gerçek X2 hazırlık işlemi yürür. İstek, tamamlanma garantisi vermez. UE HO izleri ve gNB hazırlık/ret/zaman aşımı izleri istek kimliğiyle ilişkilendirilmelidir.

İlk entegrasyon adayı Python’un zaman damgalı hedef CSV’sini üretmesi ve C++ olay bağdaştırıcısının bunu işlemesi. Kapalı döngü gerekiyorsa gözlem/karar alışverişi aynı simülasyon olay sınırında yapılır. Python dış thread’i doğrudan simülatör nesnelerine dokunmaz. Yerel yapılandırmada `NS3_PYTHON_BINDINGS=OFF`. cppyy ile doğrudan NR çağrısı ayrıca derleme ve çalışma doğrulaması ister. Bu aşamada çağrı yolu kaynak koddan incelendi ve harici denetleyici çalıştırılmadı. A3 referans koşusu ayrı kalır. Harici kola geçildiğinde mevcut NoOp algoritma seçeneği A3 ile aynı anda hedef seçilmesini önler.

## Oynatma araçları

Yerel ns-3.48 ağacında NetAnim modülü ve kütüphanesi mevcut. `AnimationInterface` simülasyon esnasında XML yazar. Mevcut CSV’ler bu XML biçiminde değildir. 5G-LENA LOS, PRB ve handover katmanları için ayrıca eşleme veya yeniden izleme gerekir. NetSimulyzer v1.0.17 açıkça ns-3.47 uyumluluğunu bildirir. Yerel ns-3.48 ve NR görselleştirme katmanı doğrulanmadı. Python oynatıcı her iki araçtan bağımsızdır. [NetSimulyzer sürüm notu](https://github.com/usnistgov/NetSimulyzer-ns3-module/releases/tag/v1.0.17)

Gelecekteki RSRP o koşuda uygulanmış bağlantı ve hüzme politikası altında gözlenir. Gelecekte serving rolü değişen satır korunabilir ve ayrı bir maske ile işaretlenebilir. Bu gözlem farklı bir harici politikanın karşıolgusal RSRP ölçümü olarak yorumlanmaz.

NoOp ile A3 kararının kaldırılması, A3’e ait RRC ölçüm raporlarının aynı biçimde üretileceği varsayımını da kaldırır. İlk harici politika mevcut ham PHY ölçümlerini kullanabilir. L3 filtreli A3 raporlarını harici kararın girdisi yapmak istenirse ölçüm yapılandırması ve karar tetiklemesi ayrı olarak ele alınmalıdır.

## 3GPP anten modeli ve deney tercihi

Referans, yerel `38901-j10.docx` ve [ETSI TR 138 901 V19.1.0](https://www.etsi.org/deliver/etsi_TR/138900_138999/138901/19.01.00_60/tr_138901v190100p.pdf). §7.3 dizi/panel geometrisini, port eşlemeyi ve polarizasyonu tanımlar. Bir panelde M dikey, N yatay konum ve P polarizasyon vardır. Tablo 7.3-1'de dış ortam elemanı tepe kazancı 8 dBi, yatay ve dikey 3 dB açıklığı 65°, bastırma sınırı 30 dB. Port, bir veya daha fazla elemanın ağırlıklı birleşimini temsil edebilir. P=2 seçimi bir konumda iki ortogonal polarizasyon sağlar. Katman sayısı uçların portları, kanal rankı ve precoder/zamanlayıcı ayarları ile sınırlıdır.

- Tablo 7.8-1 büyük ölçek doğrulamasında UMi için 6 GHz'de 20 MHz ve 44 dBm, sektör azimutları 30°/150°/270°, dikey 10×1 tek polarizasyonlu λ/2 dizi ve bir CRS portu kullanır. Elektriksel 102° zenit, yatayın 12° altına karşılık gelir. Fast fading kaldırılır. Başlıca çıktılar coupling loss ve geometry dağılımlarıdır.
- Tablo 7.8-2 fast fading ile 6 GHz UMi, 20 MHz ve 44 dBm varsayımlarını kullanır. Konfigürasyon 1'de iki yatay panelin her birinde 4×4 ve ±45° çift polarizasyon, panel/polarizasyon başına bir CRS portu vardır. Konfigürasyon 2 tek panel, 2×2 tek polarizasyon ve eleman başına port kullanır. UE tek konumda çift polarizasyonlu ve izotropiktir. RSRP port 0'a göre bağlanma, coupling loss, gürültüsüz wideband SIR, yayılım açı/gecikme istatistikleri ve tekil değer dağılımları kullanılır. 7 GHz ek kalibrasyonu Tablo 7.8-2A'da 8×16 çift polarizasyonlu, eleman başına portlu gNB örneği verir.
- Yerel [cttc-nr-3gpp-calibration.cc](https://gitlab.com/cttc-lena/nr/-/blob/cedceadda17392c90587fb9400eb9b1f8c236713/examples/3gpp-outdoor-calibration/cttc-nr-3gpp-calibration.cc) esasen RP-180524 sistem seviyesi senaryolarını kurar. DenseA UMa 4 GHz, 10 MHz, 41 dBm ve 4×8, DenseAmimo 8×8 çift polarizasyonlu 45° eğimli gNB ve 1×2 çift polarizasyonlu UE kullanır. [NR kurulum kodu](https://gitlab.com/cttc-lena/nr/-/blob/cedceadda17392c90587fb9400eb9b1f8c236713/examples/3gpp-outdoor-calibration/cttc-nr-3gpp-calibration-utils-v2.cc) aralık, eleman deseni, port, tilt, ideal/gerçekçi hüzmeleme ve seçilebilir MIMO PMI ayarlarını gösterir. Yerel V1 yolu LTE karşılaştırması içindir. Örnek kaynak koddan incelendi. Ölçülen yerel UMi koşularına bu profillerin kalibrasyon sonucu atfedilmez.
- [UniformPlanarArray](https://gitlab.com/nsnam/ns-3-dev/-/blob/d2add90b452d600cfb4859baed8e9ea633519447/src/antenna/model/uniform-planar-array.cc) alan hesabında bearing ve downtilt ile koordinat dönüşümü yapar. Dizi aralığı varsayılan λ/2, 3,5 GHz'de yaklaşık 4,28 cm. Eleman sayısı M×N×P, port sayısı dikey port × yatay port × P. Port bölmeleri ilgili boyutu tam bölmelidir. [ThreeGppAntennaModel](https://gitlab.com/nsnam/ns-3-dev/-/blob/d2add90b452d600cfb4859baed8e9ea633519447/src/antenna/model/three-gpp-antenna-model.cc) dış ortam eleman desenini uygular. Projede tek polarizasyon, tek port, 1×1 izotropik UE, PMI kurulumu olmadan tek katman ve 6° fiziksel eleman/panel yönelimi kullanıldı. 6° UMi için proje tercihi. Standarttaki elektriksel tilt DFT ağırlığıyla uygulanan farklı bir işlemdir.
- `NrGnbPhy::TxPower` dBm cinsinden PHY gücüdür; `NrPhy` bunu spektral güç yoğunluğu hesabına geçirir. [DirectPath vektörü](https://gitlab.com/cttc-lena/nr/-/blob/cedceadda17392c90587fb9400eb9b1f8c236713/model/beamforming-vector.cc) genliği port başına 1/√N ile normalize eder. Aynı 30 dBm altında, eleman tepesinde ve fazlar ideal birleştiğinde tek polarizasyonlu bir port için 1/4/16/64 elemanın teorik ek yön kazancı 0/6,0/12,0/18,1 dB'dir. İdeal tepe EIRP hesabı sırasıyla 38/44/50/56,1 dBm. Bunlar ölçülen saha EIRP'si, regülasyon iddiası veya bağlantı SINR garantisi değildir. Sabit toplam güç deneyiyle sabit EIRP deneyi farklı hipotezleri test eder.
- [DirectPath](https://gitlab.com/cttc-lena/nr/-/blob/cedceadda17392c90587fb9400eb9b1f8c236713/model/ideal-beamforming-algorithm.cc) gNB ve UE konumlarından fazları hesaplar; [IdealBeamformingHelper](https://gitlab.com/cttc-lena/nr/-/blob/cedceadda17392c90587fb9400eb9b1f8c236713/helper/ideal-beamforming-helper.cc) varsayılan 100 ms periyot kullanır. 1×1'de eleman desenine ek olarak faz dizisi yönlülüğü oluşmaz. Daha büyük dizide özellikle NLOS'ta geometriye doğrultulan hüzmenin güçlü yansımayı yakalaması garanti edilemez. SRS kapalıyken bu ideal yol çalışır. SRS tabanlı `RealisticBeamformingHelper` kanal kalitesi callback'leri ve UL sounding gideri gerektirir. SRS kapalı sonuçlar CSI edinme hatasını, SRS kaynak rekabetini ve gerçekçi hüzme takibini ölçmez. Yoğun 21 hücre koşusunda önceki SRS açık çakışması açık.
- Önerilen kontrollü karşılaştırma tek katmanda kalır. 1×1 yönlü kontrol, 2×2 küçük dizi, 4×4 genişletilmiş duyarlılık, 8×8 ise hesaplama maliyeti ve artan geometri hassasiyeti için üst sınırdır. Anten ölçümü her politika kolunda aynı profil ile yapılmalı. Azimut, tilt, güç ve polarizasyon değişiklikleri ayrı hipotezlerdir. Kalibrasyon iddiası için önce standardın doğru profilinde referans CDF'ler ve ölçüm tanımı ile uyum gösterilmelidir.

## Harici kontrol sözleşmesi

`--handover=0 --handoverDecisions=PATH` yalnızca NoOp ile çalışır. `time_ns,imsi,target_cell` sütunları mutlak simülasyon nanosaniyesi, IMSI ve NR hücre kimliğidir. Aynı zamanlı kararlar dosya sırasıyla değerlendirilir. Yazım veya koşu süresi dışı zaman girdileri koşu başlamadan hata verir. Kabul anında UE ve gNB RRC bağlamı, RNTI ve IMSI eşleşmesi, hedef ile serving farkı ve bekleyen komut denetlenir. Gerçek API çağrısı `NrHelper::HandoverRequest(NanoSeconds(0), ...)` ile C++ simülatör iş parçacığındadır.

- `external-handover-decisions.csv` karar kimliğiyle girdi kopyası, `external-handover-events.csv` kabul/ret, UE başlangıç ve başarı, UE/gNB hata kanıtları ile gözlem sınırını içerir. Bir satırdaki `ue_cell`, `ue_rnti` ve `ue_state` olay anının RRC görünümüdür. Kaynak ve hedef ile logdaki trace hücresi ayrı tutulur. Süreler API kuyruğuna kabul anı ve UE başlangıcından hesaplanan ayrı sayaçlardır.
- Hata izleri aynı komut için birden fazla kanıt verebilir. gNB hata kanıtından sonra bağdaştırıcı UE sonucu gelene veya koşu bitene kadar yeni komutları kilitler. Gözlenen UE tamamlama, hedef gNB Path Switch ile kaynak bağlam temizliğinin başlı başına kanıtı değildir. Mevcut gNB izleri her hazırlık reddini kapsamıyor. Sonuna kadar gözlenmeyen sonuç `unresolved_at_stop` olarak kalır.
- Paketi `packet-rx.csv` üzerinde IMSI, yön ve Rx zamanı ile, koşu düzeyi QoS'yi `qos.csv` üzerinde IMSI ve yön ile birleştir. HO penceresinde sıfır teslim, tek başına kesinti kanıtı değildir. Gönderim aralığı kısa HO süresinden daha uzun olabilir. Koşu sonuna kadar teslim edilmeyen paketler kesin radyo kaybı olarak sınıflandırılmaz.
- Önerilen çift yönlü yapı yerel ayrı süreçler ve sürümlü mesaj zarfı kullanır. C++ sabit simülasyon karar bariyerinde nedensel gözlem paketi yayınlar. Python `run_id,observation_id,decision_id,time_ns,imsi,target_cell` döndürür. Aynı bariyerde doğrulanmış komutlar simülatör iş parçacığında kuyruğa alınır. Unix domain socket uygun ilk taşıyıcıdır. Tek bir simülasyon olayına komut karakteri, zaman ufku, sıra/tekrar denetimi ve zaman aşımında no-command davranışı bağlanır. Duvar saati gecikmesi ayrıca kaydedilir. Hata ayıklama için iki yönlü mesajlar dosyaya saklanır ve aynı girdiler çevrimdışı yeniden oynatılır. Bu aşamada koşan uygulama tek yönlü açık çevrim dosya deneyidir.

## Çevrimdışı politika ve değerlendirme

- `decision_engine/policy.py` yalnız zamanlı ölçüm ve yük verisiyle çalışır. `replay.py` BWP 0 PHY raporlarını zaman gruplarıyla okur. Aynı zamanlı PHY grubu yayımlandıktan sonra politika çalışır. RSRP doğrusal bir zaman filtresiyle dBm cinsinden güncellenir: α = 0,5^(k/4), k=4 varsayılan. Ölçüm yaşı üst sınırı varsayılan bir PHY periyodu. Eksik/geçersiz rapor yeni ölçüm sayılmaz. Yaşı aşan veri filtreyi ve ilgili TTT koşulunu keser.
- A3 için filtrelenmiş aday RSRP ile serving RSRP farkı histerezisi kesin olarak aşmalıdır. TTT aday başına tutulur ve süresi dolduğunda ayrı zamanlayıcıyla güncel gözlem yaşı denetlenir. Ölçümle aynı anda dolan zamanlayıcıda önce ölçüm işlenir. Birden fazla süresi dolan aday arasından en yüksek skor, eşitlikte en küçük hücre kimliği seçilir.
- Çok ölçütlü skor RSRP farkı + 10 × (serving PRB oranı − aday PRB oranı); radyo tabanı −3 dB. PRB oranı, son 100 ms içindeki slotların tahsis/toplam PRB-sembol toplamlarından hesaplanır. Slot bitişinin rapor zamanından önce olması zorunlu. TTT bitişinde son ölçüm anının PRB görünümü kullanılır. Eksik PRB, sıfır yük olarak doldurulmaz.
- Serving hücre kaynak kaydın PHY bağlamından gelir. Yeni karar bir sonraki gözlemi değiştirmez. Her gözlenen serving dönemi için en çok bir komut çıkar. Yerleşik A3 ile kıyas ham karar düzeyindedir. RRC kuantalama, rapor sırası ve gNB seçim davranışı tam olarak emüle edilmez. Kararlar ancak kapalı çevrimde güncel UE ve gNB bağlamıyla değerlendirilir.

## 30 saniyelik veri pilotu sırası

Önce 21 hücre / 50 UE referans, sonra bina, dengesiz yük ve birleşik aile. Referans 30 s pilotun ilk 2 s başlangıç ve kalan 28 s değerlendirme kesitinde 100/200/500 ms tam PHY hedeflerinin kapsamasını, aday sayısını, boş alan oranını, süreyi ve kaynak kullanımını ölç. Önce kapsama ve veri sözleşmesini doğrula. Daha sonra aile başına bağımsız seed/run ve rota grupları üret. Aynı seed ve rota ile eşlenen aileler aynı bölümde kalır. Eğitim, doğrulama ve test için koşu listeleri çıktı öncesi kaydedilir. Pilot, test bölmesine taşınmaz. Bölme büyüklüğü ölçülen kapsama ve hesap maliyetine göre belirlenir.

### Uygulanan veri sözleşmesi ve kısa eğitim kampanyası

- `dataset/build.py` grid zamanında gözlenmiş, yaşı bir PHY penceresini aşmayan serving ve en çok üç neighbor hücreyi kullanır. Adaylar güncel RSRP ve eşitlikte hücre kimliğiyle sıralanır. 20/40/100 ms geçmiş özellikleri aynı sabit kaynak ve aday kimliğine bağlanır. Eksiklik ve güncel rapor yaşı kaydedilir. Hareket yönü yatay hızın kosinüs/sinüs bileşenlerinden gelir. PRB için `slot_end < t` korunur.
- Gelecek PHY blokları yalnız hedef etiketinde kullanılır. Hedef tam `t+h` anındaki gerçek aday−serving farkıdır. Eksik ve koşu sonuyla sansürlenmiş hedefler boş kalır ve ayrı sayılır. İlk pilot eğitim bölmelerinden ayrıdır.
- 30 s koşunun 12 varyantı kısa koşudan yaklaşık 6,7 saat olarak projekte edildi. Bu nedenle ilk eğitim kampanyasında dört ailede 1,4 s uzunluk ve 0,35 s değerlendirme başlangıcı seçildi. Nihai bilimsel örneklem yerine pilot model karşılaştırması amaçlanır. Her ailede üç ayrı seed bulunur ve her bölmede bir koşu vardır. Aynı seed/run veya aynı ilk hareket görüntüsü bölmeler arasında bölünemez.
- Persistence `delta_rsrp` değerini taşır. Temel RF mevcut ve geçmiş RSRP ile hızı, genişletilmiş RF ayrıca PRB, yaş, yön ve eksiklik göstergelerini kullanır. Doldurma yalnız eğitimde öğrenilir. RSRP farkı işaret doğruluğunda sıfır ayrı işarettir. Sıralama en az iki etiketli aday içeren aynı karar gruplarında top-1 ve sıralı çift doğruluğu olarak raporlanır. Ufuk karşılaştırmasında tüm ufukların ortak etiketli alt kümesinin MAE'si ayrıca saklanır.

## Canlı dijital ikiz ve politika deneyi

- Unix domain socket oturumu her koşuda özel geçici dizinde açılır. Protokol sürümü, monoton gözlem kimliği, simülasyon zamanı, iki yayın sınırı ve tüm UE'ler için RRC serving/bağlı/bekleyen bilgisi bariyerde gönderilir. Aynı makinedeki append-only grid ve PRB CSV'lerinden yalnız gönderilen bayt sınırına kadar okunur. Python geleceğe ait ölçüm veya hedef dosyası açmaz. Kaynak hücre komutta geri taşınır ve gerçek uygulama anında yeniden doğrulanır. Aynı bariyerde bir IMSI için birden çok komut, yanlış sürüm/zaman/kimlik, uzun veya geç yanıt uygulanmaz. Yokluk veya zaman aşımında bariyer komutsuz kapanır. C++ gerçek handover için mevcut NR/X2 denetleyicisini kullanır.
- Eğitim ve çalışma aynı aday özellik fonksiyonunu kullanır. 20 ms grid ölçüm görünümünü, PRB için son 100 ms'yi, adaylar için ilk üç anlık RSRP sırasını taşır. Hareket, eksiklik ve kaynak yaşları saklanır. Model tam bulunan sözleşme özellikleriyle bir bariyerde tek toplu çağrı alır. Eksik özellik veya güvenilirlik kapısı nedeniyle RF katkısı yoksa güncel ölçüm kararı geçerlidir.
- Ortak karar skoru filtreli RSRP farkıyla başlar. PRB politikasında oranlar 0–1 düzeyinde normalleştirilir ve skor 10 × (serving oranı − aday oranı) kadar değişir. İki yük gözleminden biri yoksa yük terimi düşer. Yük kullanılan hedefte filtreli RSRP farkı en az −3 dB olmalı. Güncel hedef RSRP tabanı −120 dBm. A3'te PRB veya RF eklenmez. Dört canlı politika aynı EWMA k=4 ve aday başına 3 dB/256 ms varsayılan histerezis/TTT kullanır. TTT değerlendirmesi 20 ms bariyere yuvarlanır. Bekleyen veya bağlı olmayan UE'nin TTT dizisi kesilir.
- RF katkısı yalnız adayın güncel ham marjı en az +1 dB ve 200 ms tahmini histerezis +6,5 dB üzerindeyse kullanılır. Katkı `clamp(0,25 × (tahmin − güncel ham fark), 0, 2 dB)`. Bu sabit değerler pilot mühendislik korumasıdır ve test verisinde optimize edilmedi. 2 dB sınırı tahminin tek başına 3 dB eşiğini aşmasına izin vermez. RF çıkışı kalibre edilmiş belirsizlik dağılımı olarak yorumlanmaz.
- Duvar saati nanosaniyeleri aynı yerel monoton saatten ölçülür. Veri aktarımı ve Python işleme gecikmeleri kendiliğinden ns-3 zamanını ilerletmez. `twinDelayMs` açık deneysel karar gecikmesidir ve varsayılanı sıfırdır. NR/X2 hazırlık, başlatma ve tamamlama gecikmeleri mevcut yolda bir kez uygulanır. Duvar süresi, simülasyondaki uygulanma ve HO süreleri ayrı gösterilir.

## PacketRusher gerçek çekirdek doğrulaması

PacketRusher/Open5GS deneyleri bağımsız kardeş dizinde ve geçici kullanıcı/ağ ad alanlarında çalışır. ns-3 kodu, Python ikiz kaynakları ve önceki ölçümler bu deney tarafından yazılmaz. Mevcut ikiz komutundan PacketRusher UE/gNB eşlemesi açıkça yapılır. IPC sonucu, NGAP zamanları ve ilk hedef GTP-U ayrı kanıtlardır. İlk yeniden oynatma dosya köprüsüyle doğrulandı. Canlı iki yönlü ikiz kararı sonraki ayrı entegrasyon aşamasıdır.

## Kanal ve politika bilimsel incelemesi

PacketRusher N2 Command–Notify aralığında baskın yaklaşık 200 ms bileşen, eski PCAP'lerde hedef SCTP veri onayı ile ilişkili taşıma beklemesi olarak ayrıştırıldı. Kanal Procedure A doğrulaması mevcut test ve eşlenmiş kısa deneylere dayanıyor. Vigo SBGH ayrı karşılaştırıcı olarak planlandı. RF/XGBoost/GRU ortak tahmin ve rota sözleşmesi ile 30–300 s bütçe [bilimsel planda](research/SCIENTIFIC_PLAN.md).

## Uzun canlı politika deneyleri

Sıralı koşucu politika dışında aynı girdileri kullanır ve süre grubu içinde rotayı grid özetiyle karşılaştırır. Geometrik saha sınırı sayımı ve gerçek handover sayımı ayrı tutulur. ns-3 komut kimliğini PacketRusher N2/N3 kanıtlarıyla ilişkilendiren sözleşme simülasyon nanosaniyesi, monoton süreç zamanı ve Unix PCAP zamanını ayrı alanlarda saklar. [Deney sözleşmesi](research/LIVE_PERFORMANCE.md)

Esnek TDD altında aynı hücreye ait UL kontrolü alıcının TX durumunda geldiğinde PHY koşuyu durdurdu. Senaryo düzeyindeki `tddPattern` alanı PHY fabrikasına uygulanır ve her gNB BWP 0 için geri okunur. Canlı koşucu parametreleri ns-3 sarmalayıcısına ayrı argümanlar olarak geçirir. Dört politika ancak başarılı pilotla aynı desen altında karşılaştırılır. Sabit desen DL kapasitesi ve HARQ zamanlamasını değiştirebilir. Bir başarılı koşu, hatanın kök nedenini tek başına doğrulamaz.
