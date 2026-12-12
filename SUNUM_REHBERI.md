# Sunum sırasında hızlı erişim

## İkinci sayfadaki denklemlerin kaynak kodları

Ham fark, gecikme, A3 ve PRB uygulama durumları ayrı. Uygulama-anı eşik kaybı teorik karşılaştırma. [Aç](EQUATION_CODE_MAP.md)

## Üçüncü sayfadaki sistem mimarisinin bileşenleri

Simülatör–ikiz canlı döngüsü ve ayrı protokol tekrar yolu. [Aç](README.md)

## Random Forest modeli nerede eğitiliyor?

Train, eğitim bölmesindeki geçerli hedeflerde RandomForestRegressor çağırır. [Aç](ns-3-dev/scratch/handover-digital-twin/dataset/train.py#L147-L177)

## Random Forest modelinin gerçek girdi değişkenleri nelerdir?

BASE hız, güncel serving/aday ve fark, 20/40/100 ms geçmiş ve 20 ms değişim. EXTRA yaş, yön, PRB ve maskeler. [Aç](ns-3-dev/scratch/handover-digital-twin/dataset/build.py#L17-L23)

## Hücre yükü nerede hesaplanıyor?

Bitmiş slotların tahsis ve kapasitesi 100 ms pencerede ayrı toplanır. [Aç](ns-3-dev/scratch/handover-digital-twin/twin/state.py#L65-L74)

## Hücre yükü tahmin modeline mi, karar mekanizmasına mı veriliyor?

Temel canlı RF’de yük özellik değildir. Genişletilmiş RF deneyinde EXTRA içinde; PRB politikalarında doğrudan skor terimi. [Aç](ns-3-dev/scratch/handover-digital-twin/decision_engine/policy.py#L68-L77)

## Handover kararı nerede oluşturuluyor?

Aday uygunluğu, TTT ve maksimum skor uygulanır. [Aç](ns-3-dev/scratch/handover-digital-twin/decision_engine/policy.py#L73-L94)

## Handover kararı nerede uygulanıyor?

Controller::Apply gerçek NR HO isteğini yollar. [Aç](ns-3-dev/scratch/handover-digital-twin/external-handover.cc#L112-L162)

## Dijital ikiz nasıl güncelleniyor?

Bariyer RRC durumu ve yayımlanmış ölçümlerle Twin.update çalışır. [Aç](ns-3-dev/scratch/handover-digital-twin/twin/run.py#L58-L93)

## Gecikme mekanizması nerede tanımlanıyor?

twinDelayMs zamanlayıcıya iletilir. now+delay uygulama zamanıdır. [Aç](ns-3-dev/scratch/handover-digital-twin/external-handover.cc#L493-L507)

## Performans metrikleri nerede hesaplanıyor?

Tamamlanma, paket, goodput, gecikme ve PRB ham izlerden. [Aç](ns-3-dev/scratch/handover-digital-twin/research/plot_presentation_pilot.py#L35-L73)

## Çekirdek ağ sinyalleşmesi nasıl doğrulanıyor?

PCAP NGAP farkları, hedef GTP-U ve UDP sırası birlikte incelenir. [Aç](packetrusher-lab/analyze.py#L71-L83)

## Deney sonuçları ve grafikler nerede?

Tabloların yanında gerçek ham kaynak ve grafik zinciri var. [Aç](ns-3-dev/scratch/handover-digital-twin/EVIDENCE_MATRIX.md)

## Streamlit arayüzü nasıl açılıyor?

HDT_RESULTS_ROOT özgün arşivi gösterir. Komut demo rehberinde. [Aç](ns-3-dev/scratch/handover-digital-twin/viewer/app.py#L13-L27)

## Wireshark ile protokol kayıtları nasıl inceleniyor?

ngap ve gtp ekran filtreleri kullanılır, dosya yolu demo rehberinde. [Aç](DEMO.md#protokol-ve-wireshark)
