# Handover Digital Twin araştırma envanteri

Durum kesiti 12 Aralık 2026. Bu envanter yerel kod, Git, ham izler, koşu ayarları ve mevcut analizleri esas alır. [Kanıt matrisi](EVIDENCE_MATRIX.md), [deney kataloğu](EXPERIMENT_CATALOG.md), [sunum planı](PRESENTATION_EVIDENCE.md) ve [açık sorular](OPEN_RESEARCH_QUESTIONS.md) ortak çalışma kimliklerini kullanır.

## Kapsam ve provenans

ns-3.48 yerel HEAD `d2add90`, 5G-LENA v5.1 HEAD `cedcead`. İki depo da sığ geçmiş taşıyor. Scratch proje dizini Git tarafından izlenmiyor ve bu yol için commit geçmişi görünmüyor. Proje evrimi bu nedenle [PROGRESS](PROGRESS.md), [DECISIONS](DECISIONS.md), [VALIDATION](VALIDATION.md), [README](README.md), [parametreler](SIMULATION_PARAMETERS.md), çalıştırma girdileri ve izlerle sıralandı. PacketRusher v2.0.0/Open5GS laboratuvarındaki sürümler yerel laboratuvar kayıtlarına dayanıyor. Şu anki kaynak ağacı her eski çalıştırmanın tam kod sürümünü ispatlamıyor.

TÜBİTAK başvurusunun doldurulmuş metni doğrulanamadı. İndirilenler’deki 2026 öneri formu boş şablon. Aşağıdaki **H1** gerçekçi radyo ve senaryo kurulumu, **H2** nedensel RSRP tahmini, **H3** handover/QoS karşılaştırması ve **H4** dijital ikiz/protokol doğrulaması, proje belgelerinden çıkarılan tematik eşlemedir. Resmî iş paketi numarası veya kabul ölçütü anlamına gelmez. Salı sunumu 15 Aralık 2026.

## A — Araştırmanın temel bilimsel bileşenleri

| ID ve çalışma | Problem, yöntem ve matematik | Kod ve veri akışı | Önem, sunum ve ilişkiler |
|---|---|---|---|
| A1 · Çok hücreli NR deney düzeneği | Ortak spektrumda girişim, hareket ve gerçek NR geçişini aynı deneyde üretmek. Altıgen ızgara; doğru parçasından gNB’ye en küçük yatay mesafe; aynı BWP üzerinde UMi path loss, gölgeleme ve çokyollu sönüm. | [BuildTopology](topology.cc), [MakeNrHelper ve main](handover-digital-twin.cc), [InstallTraffic](traffic.cc). Konfigürasyon → cells, gerçek PHY, trafik ve RRC izleri. | **Yüksek · ana sunum · H1**. A2–A6 ve B1–B6 için ortak deney zemini. |
| A2 · Nedensel veri seti | t anında S ve C sabitlenir; hedef yₕ = RSRP(C,t+h) − RSRP(S,t+h), h=100/200/500 ms. Yalnız gerçek iki PHY örneği; yaş t−tᵣ; son tamamlanmış PRB slotu karar öncesinde olmalı. Top-3 güncel aday, 20/40/100 ms geçmiş, eksik maskeleri, koşu/rota ayrımı. | [build.py](dataset/build.py) `PhyWindow`, `candidate_features`, `generate`, `route_fingerprint`; [manifest](dataset/campaign.tsv), [grid denetimi](audit-decision-grid.py). PHY/grid/PRB → Parquet ve kapsam özeti. | **Yüksek · ana sunum · H2**. B2 ve B5 ölçüm sözleşmesini destekler; A3 ve A5 aynı özellikleri kullanır. |
| A3 · Persistence ve RF kestirimi | Persistence ŷₕ = güncel fark. RF ŷ = ağaç tahminlerinin ortalaması; temel RSRP/hız, ek model yaş, PRB, yön ve maskeler. MAE, RMSE, işaret, karar eşiği ve aynı IMSI/zaman içindeki aday sırası ayrıştırılır. | [train.py](dataset/train.py) `train`, `metrics`, `ranking`, `latency`, `plot`; [evaluate_holdout.py](dataset/evaluate_holdout.py) `evaluate`. Parquet → 6 model, tahmin Parquet’i, ölçüt ve grafik. | **Yüksek · ana sunum · H2/H3**. Bağımsız 30 s kestirim doğrulaması var. Handover faydası için A6 gerekli. |
| A4 · A3 ve RSRP+PRB politika motoru | `Fₖ=Fₖ₋₁+α(Mₖ−Fₖ₋₁)`, k=4 için α=0,5. A3, filtreli aday−serving farkını histerezisle karşılaştırır. Çok ölçütlü skor +10(uₛ−u꜀), u ağırlıklı PRB oranı; yük kullanılan adayda radyo tabanı −3 dB. Aday başına TTT ve yaş kontrolü. | [Policy.observe/evaluate](decision_engine/policy.py), [replay.py](decision_engine/replay.py). PHY ve PRB → gerekçeli CSV komutları. Canlı model bu motoru çağırır. | **Yüksek · ana sunum · H3**. Yerleşik A3 ile B7 yeniden oynatma doğrulaması; kapalı çevrim A5/A6. |
| A5 · Çift yönlü canlı ikiz ve gerçek NR/X2 | Her 20 ms karar bariyeri. Yayınlanan bayt sınırına kadar nedensel veri, sürümlü soket mesajı, serving/IMSI yeniden kontrolü, gerçek NR/X2 ve sonraki gözlem. RF bonusu clamp(0,25(ŷ₂₀₀−güncel ham fark),0,2 dB); güncel marj ≥1 dB, tahmin ≥histerezis+6,5 dB. | [Twin.update/predict/decide](twin/state.py), [Barrier.observe/run](twin/run.py), [MakeLiveHandover, Controller](external-handover.cc), [parite](twin/audit.py). Grid/PRB/RRC ↔ Python ↔ C++ komut; olay ve süre izleri. | **Yüksek · ana sunum · H3/H4**. B8 harici komut öncülüdür; B9 hizmeti ayrıca sınar. Yerel senkron kapalı çevrim. |
| A6 · Dört politikanın canlı karşılaştırması | Aynı süre/seed/rota/yük/TDD grubu. A3, PRB, RF ve RF+PRB karşılaştırılır. Goodput = benzersiz teslim bitleri / değerlendirme süresi. Ping-pong = ters geçiş ≤1 s; kısa ziyaret ve bitişte sansür ayrı. | [long_campaign.py](research/long_campaign.py), [long_audit.audit](research/long_audit.py), [paired_live.compare](research/paired_live.py). Kurulum ve canlı iz → kol özetleri ve komut farkları. | **Yüksek · ana sunum, pilot etiketiyle · H3/H4**. Dört 30 s kol ölçüldü; otomatik hash kapısı takıldı, sayısal rota denetimi kanıt matrisinde. Tek seed; genelleme ve 60 s açık. |

## B — Bilimsel doğrulama ve deneysel güvenilirlik

| ID ve çalışma | Problem, yöntem ve matematik | Kod, girdi ve çıktı | Önem, sunum ve ilişkiler |
|---|---|---|---|
| B1 · 38.901, UMi ve Procedure A | LOS/NLOS ayrı path-loss dalları ve kırılma mesafesi; gölgelemede exp(−Δd/dcorr); Doppler fazı izdüşen hıza ve f꜀/c’ye bağlı; güncelleme, koşul çekilişi ve Doppler ayrımı. 0/5/20 ms aynı rota; γ(h)=½ ortalama(ΔRSRP²). | [Kanal](https://gitlab.com/nsnam/ns-3-dev/-/blob/d2add90b452d600cfb4859baed8e9ea633519447/src/spectrum/model/three-gpp-channel-model.cc) `ThreeGppChannelModel`, [yayılım](https://gitlab.com/nsnam/ns-3-dev/-/blob/d2add90b452d600cfb4859baed8e9ea633519447/src/propagation/model/three-gpp-propagation-loss-model.cc), [koşul](https://gitlab.com/nsnam/ns-3-dev/-/blob/d2add90b452d600cfb4859baed8e9ea633519447/src/propagation/model/channel-condition-model.cc), [continuity](research/channel_audit.py). RSRP/grid → fark istatistikleri; yerel model testleri. | **Yüksek · yöntem slaydı · H1/H2**. RSRP sürekliliğini sınar. Release 19 bütünü ve saha kalibrasyonu açık. [ETSI §7.3–7.8](https://www.etsi.org/deliver/etsi_TR/138900_138999/138901/19.01.00_60/tr_138901v190100p.pdf) · [CTTC Procedure A](https://5g-lena.cttc.es/blog/34/) |
| B2 · PHY pencere ve QoS izleri | Gerçek PHY ile 20 ms kayıt ızgarası ayrılır. PRB = Σused/Σavailable. Paket gecikmesi tRx−tTx, SINR dB = 10 log₁₀(SINR). Ham/geçmiş raporlar ayrı kalır. | [Telemetry.OnMeasurement/WriteGrid](telemetry.cc), [QualityMetrics.OnSinr/OnSlot/OnPacket](quality-metrics.cc), [verify-output](verify-output.py). 20/50/200 ms ve 7/21 hücre denetimi. | **Yüksek · yöntem/ek · H1/H2/H3**. A2 ve A6 için ölçüm ve birim doğrulaması. Tam RLF kapsamı açık. |
| B3 · Başlangıç hücre seçimi ve durağan handover | En yakın ile hücre başına bağımsız skor. Doğrusal PSD ve dBm ayrımı, aday başına maksimum sıfırlama, aday sırası ve güç değişimi. Durağan A3 olayları ham PHY/RRC ile eşleştirilir. | [Scan/Audit/AttachInitial](initial-selection.cc), [verify-association](verify-association.py), [analyze-short-runs](analyze-short-runs.py). Aday skorları, RRC ölçümleri ve olaylar. | **Orta · yedek slayt · H1/H3**. A4’te başlangıç/evaluasyon ayrımını gerekçelendirir. Başlangıç skoru mutlak PHY RSRP değildir. |
| B4 · Bina, kontrollü zayıflama ve trafik yükü | Doğru parçası–bina kutusu ile koşul; ortak model hem path loss hem fading. Ayrı deneyde zamanlanmış Matrix kaybı dB olarak bir kez. Nominal sunulan yük N·8L/T, gerçek tahsis Σused/Σavailable. | [InstallBuildings/ConfigureEnvironment/SampleLos](radio-environment.cc), [DemandIntervals](traffic.cc), [analyze-pilot-prep](analyze-pilot-prep.py). Bina ve trafik CSV’leri → LOS, PHY, slot ve paket izleri. | **Yüksek · yöntem ve sonuç · H1/H3**. Dört aileyi A2/A6’ya sağlar. Yük eşikleri senaryo bağımlı. |
| B5 · Anten, sektör ve Direct Path | Tek polarizasyon, tek port/katman; ideal normlanmış dizi ağırlığı 1/√N. Sabit PHY gücünde uyumlu ideal tepe dizi kazancı 10log₁₀N dB. 1×1/2×2/4×4/8×8 eşlenmiş kısa ölçüm ve kaynak maliyeti. | [ConfigureSectors](handover-digital-twin.cc), [beamforming-vector](https://gitlab.com/cttc-lena/nr/-/blob/cedceadda17392c90587fb9400eb9b1f8c236713/model/beamforming-vector.cc), [kalibrasyon örneği](https://gitlab.com/cttc-lena/nr/-/blob/cedceadda17392c90587fb9400eb9b1f8c236713/examples/3gpp-outdoor-calibration/cttc-nr-3gpp-calibration.cc). SINR, RSRP, QoS ve RSS. | **Orta · yedek · H1**. 2×2 geçici profil. SRS kapalı, konum bilgili ideal hüzme; 3GPP kalibrasyon profilleri ve sonuçları ayrı. |
| B6 · Modelin karar eşiğinde denetimi | +3 dB etiketinde doğruluk, precision, recall; eşik çevresi ±3 dB MAE. Hız ve zaman grupları; ölçüm yaşı sabit olduğu için yaş etkisi ayrıştırılamaz. | [channel_audit.forecast](research/channel_audit.py), [evaluate_holdout.evaluate](dataset/evaluate_holdout.py). Mevcut tahminler → eşik ve transfer özeti. | **Yüksek · ana sunum · H2/H3**. A3’te MAE kazanımının politika üstünlüğüne dönüşme koşullarını sınırlar. |
| B7 · Yerleşik A3’e karşı offline replay | IMSI+S+C ve ±20 ms bire bir eşleştirme. A3 olay uyumu ile PRB politikasının davranış farkı ayrı. | [replay.py](decision_engine/replay.py), [test_replay](decision_engine/test_replay.py), yerleşik A3 ham izleri. | **Orta · yöntem/ek · H3**. A4’ü sınar; replay geçmiş sonraki radyo durumunu değiştirmez. |
| B8 · Açık çevrim NR/X2, hata enjeksiyonu ve canlı güvenlik | CSV/API komutu; geçersiz hedef, hazır olmayan UE, bekleyen komut, taşma ve eksik peer kontrolleri. gNB Joining timeout ile UE başarı ve paket teslimi tutarlılık testi. Aşamalar Δt ile ayrılır. | [ScheduleExternalHandovers/Controller](external-handover.cc), [external-handover-pilot.py](external-handover-pilot.py), [test_twin](twin/test_twin.py). Karar, gNB/UE olayları, paket izleri. | **Yüksek · ana sunum · H3/H4**. UE başarı işaretinin hizmet tesliminden ayrılması kanıtlandı. A5’in öncülü. |
| B9 · PacketRusher/Open5GS ve SCTP | Kontrollü N2 ve N3 PCAP; hazırlık Command−Required, emüle yürütme Notify−Command, yol geçişi hedef GTP-U. Komut şeması ns-3 simülasyon zamanı ile laboratuvar monoton/Unix saatini ayırır. SCTP’de SACK ve sonraki DATA sırası ölçülür. | [replay_protocol](research/replay_protocol.py), [protocol_correlation](research/protocol_correlation.py), kardeş laboratuvarda [lab-final](../../../packetrusher-lab/lab-final.py) ve [analyze](../../../packetrusher-lab/analyze.py). Karar özeti, PCAP, UDP ve kaynak ölçümü. | **Yüksek · ana sunum · H4**. Ayrı emüle çekirdek doğrulaması; radyo simülatörü ve canlı saha döngüsü ayrıdır. |

## C — Destekleyici teknik çalışmalar

- **C1 · Streamlit kayıt oynatıcısı.** Geometri, UE, zaman, LOS, PRB, RSRP, RSRQ, SINR ve QoS’yi mevcut gözlemlerden birleştirir. Plotly katmanları ve kareleri olay ve grid zamanına göre hazırlanır. 7/21 hücre ve 39 kare, eski 10 s koşuda 167 kare AppTest ile açıldı. A5 için ikiz değerlendirme ekranı eklendi. Orta önem, H4, demo veya yedek. [viewer/replay.py](viewer/replay.py) · [viewer/app.py](viewer/app.py) · [Doğrulama](VALIDATION.md#kayıt-oynatıcısı-ve-nedensel-grid-denetimi)
- **C2 · Literatür ve dış karşılaştırıcılar.** 38.901 kalibrasyon profilleri, Procedure A/literatür, SBGH ve görselleştirme aracı uygunluğu araştırıldı. Vigo puanı normalize kullanıcı bant genişliği × kırpılmış RSRP terimine dayanır; homojen FR1’de eşit BW çarpanı sıralamadan çıkar. PRB, gerçekleşen zamanlayıcı tahsisidir. SBGH entegrasyon ve performans deneyleri E kategorisinde. Orta önem, H1/H3, yöntem kaynağı. [Bilimsel plan](research/SCIENTIFIC_PLAN.md) · [Vigo algoritma dokümanı](https://gti-uvigo.github.io/5g-handover-sim/docs/algorithms/)
- **C3 · Veri ve grafik denetim araçları.** SQLite disk indeksli PHY eşleme, Parquet/ZSTD, akış bazlı CSV doğrulama, model grafikleri ve komut/PCAP zaman çizgileri. 30 s referansta yaklaşık 502 MiB CSV → 27 MiB veri ürünü. Orta önem, H2/H4, yöntem ve yeniden üretim. [phy_index.py](dataset/phy_index.py) · [plot-validation.py](plot-validation.py) · [plot_protocol_flow.py](research/plot_protocol_flow.py)

## D — Altyapı, hata giderme ve geçici geliştirme

- **D1 · Senaryo ve ölçüm regresyonları.** Protected API yerine ortak kanalın alıcı kayıtları, sektör azimutunu [−π,π] aralığına sarma, 21 hücrede SRS kapalı kontrolü, bağlantı kapsayıcısı ömrü, finalizer’ın Run sonuna alınması. Ham regresyon CSV eşleşmeleri ve başarısız denemeler korunuyor. Düşük doğrudan bilimsel önem; H1/H3 güvenilirliğini sağlar. [README](README.md#yerel-doğrulama-sonuçları) · [Doğrulama](VALIDATION.md)
- **D2 · IPC ve uzun koşu güvenilirliği.** Modeli önceden yükleme, watermark, kaynak zamanlı EWMA, seri koşu, TDD argv/readback, kısa Unix soket adı ve MongoDB verisinin proje diski. Esnek TDD 4,140428564 s’de kesildi; 21 gNB’de doğrulanmış sabit desenle 10 s ve dört 30 s tamamlandı. Satır metni SHA kapısı sayısal rota farklarından dolayı durdu. Orta önem; H3/H4, sunumda yalnız yöntem sınırlaması. [long_campaign.py](research/long_campaign.py) · [Kampanya sözleşmesi](research/LIVE_PERFORMANCE.md)
- **D3 · Proje hafızası ve hesap bütçesi.** Yapılandırma, karar, doğrulama ve ilerleme dosyaları; seri çalıştırma ve kaynak kullanımının kaydı. Gerçek ölçüm ile doğrusal 60/120/300 s bütçe tahmini ayrı. Düşük doğrudan bilimsel önem, H1–H4 destek. [Parametreler](SIMULATION_PARAMETERS.md) · [İlerleme](PROGRESS.md)

## E — Tamamlanmamış veya doğrulanmamış çalışmalar

Çok seed/rota üzerinde politika etkisi, 60/120/300 s canlı sonuçları, gerçek RLF ve kesinti dağılımı, SBGH FR1 uygulaması, XGBoost/GRU deneyi, saha/ışın izleme kalibrasyonu ve canlı PacketRusher geri beslemesi açık. OAI, free5GC deneysel eşdeğerliği, 5G-SA birincil simülatör entegrasyonu ve NetSimulyzer 3.48 bağdaştırması mevcut araştırma zincirinin zorunlu parçası olarak uygulanmadı. [Açık sorular](OPEN_RESEARCH_QUESTIONS.md)

## Sistem mimarisi ve bağımlılıklar

```mermaid
flowchart TD
  A[UMi topoloji, bina ve trafik girdileri] --> B[ns-3 / 5G-LENA ortak spektrum ve NR]
  B --> C[Ham PHY, RRC, slot ve paket izleri]
  C --> D[Nedensel özellikler ve sabit hücre çifti etiketleri]
  D --> E[Persistence ve Random Forest]
  B -->|20 ms bariyer ve yayımlanan gözlemler| F[Python ikiz ve dört politika]
  E --> F
  F -->|IMSI, kaynak, hedef ve karar kimliği| B
  C --> G[Denetim, metrikler ve Streamlit]
  F --> G
  F -->|Kayıtlı kararın açık çevrim tekrarı| H[İzole PacketRusher / Open5GS]
  H -->|N2/N3 PCAP ve UDP| G
```

| Üretici | Tüketici | Bağımlılık ve doğrulama |
|---|---|---|
| A1 + B1/B4/B5 | B2, A2, A5 | Ortak BWP, ölçüm ve güncelleme periyotları, zamana bağlı gerçek radyo. |
| B2 | A2, A4, A6, C1 | IMSI/hücre/BWP ve zaman sözleşmesi, ayrı ham ve grid izleri. |
| A2 | A3 ve A5 | Ortak özellik fonksiyonu; gelecek PHY yalnız etiket üretiminde. |
| A3 + A4 + B8 | A5 | 200 ms model, politika motoru, doğrulanmış NR/X2 API. |
| A5 + B2 | A6 | Kapalı çevrim geri besleme, aynı deney girdileri, QoS/HO kanıtı. |
| A5 kayıtları | B9 | Açık rol eşlemesi, karar kimliği ve ayrı saat alanları. |
| A2/A3/A5/A6/B9 | C1/C3 ve sunum | İzlenebilir grafikler ve sonuçların kapsam etiketi. |

## Araştırma değerlendirmesi

Katkılar proje düzeyinde doğrulanmış yöntem ve prototip katkılarıdır. Sabit çift için nedensel veri üretimi ve çevrimiçi–çevrimdışı özellik paritesi, bağımsız 30 s kestirim doğrulaması, ölçüme tepki veren gerçek NR/X2 kapalı çevrimi ve kayıtlı kararın izlenebilir N2/N3 laboratuvar doğrulaması gösterildi. Deneysel olarak PHY pencerenin veri tazeliğini, kanal güncellemelerinin RSRP değişkenliğini, yükün PRB’ye etkisini, tahminin Persistence karşısındaki hatasını ve belirli eşlenmiş blokta politika sonuçlarını cevaplayabiliyoruz. Bina, anten, PRB ve RF bonusu çalışıyor. Genellenebilir ağ veya hizmet faydaları henüz ölçülmedi.

Arşivdeki pencere deneyleri, güç denetimi, hata enjeksiyonu, nedensel veri denetimi, holdout, ikiz paritesi ve başarılı N2 yeniden oynatmaları sunum için tekrar gerektirmez. İlk çıktıların yerine geçenler ve korunacak benzersiz sonuçlar deney kataloğunda işaretlendi. RF etkisinin çoklu seed güven aralığı, 30 s politika grafiği, RLF/kesinti ve farklı ölçüm yaşları için ayrıştırılmış grafikler eksik. [Sunum planı](PRESENTATION_EVIDENCE.md)

### Standart ve kaynak kapsamı

Yerel propagation model dokümanı TR 38.901 **V15.0.0** kaynağını listeliyor. Kanal modelinde daha sonra eklenen Procedure A ayrıca kod ve test yolundan doğrulandı. Bu nedenle tüm yerel zincire tek bir Release 19 uyumluluk etiketi verilmez. UMa ve RMa incelemesi kaynak ve kalibrasyon karşılaştırması düzeyinde kaldı; bu envanterin ölçülen politika kolları UMi. 38.901 tablo ve model ilişkilerinin ayrıntısı proje hafızasında. [Yerel propagation dokümanı](https://gitlab.com/nsnam/ns-3-dev/-/blob/d2add90b452d600cfb4859baed8e9ea633519447/src/propagation/doc/propagation.rst) · [Anten kararları](DECISIONS.md#3gpp-anten-modeli-ve-deney-tercihi) · [ETSI V19.1.0](https://www.etsi.org/deliver/etsi_TR/138900_138999/138901/19.01.00_60/tr_138901v190100p.pdf)
