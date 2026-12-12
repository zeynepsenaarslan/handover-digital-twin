# Canva sunum bağlantıları

Kaynak commit: `2cd0b7c61b32f9087dadd277a02736e7dc521428`.

[Private GitHub deposu](https://github.com/zeynepsenaarslan/handover-digital-twin). Bağlantılar repo erişimi olan GitHub oturumunda açılır.

## 1. Ana repo ve sistem mimarisi

Mermaid ve bileşen tablosu. [Mimari](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/README.md)

## 2. Denklem–kaynak kod eşleştirmesi

Uygulanan ve teorik denklemlerin açıklaması. [Denklem haritası](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/EQUATION_CODE_MAP.md)

## 3. İkinci sayfadaki denklemler

1. **ΔR(t) = RSRP_c(t) − RSRP_s(t).** Ham PHY farkı. [Doğrudan kod](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/dataset/build.py#L65-L79)
2. **tₑ = t_d + τ.** Karar ile uygulama arasındaki deneysel simülasyon gecikmesi. [Doğrudan kod](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/external-handover.cc#L493-L508)
3. **ΔR(t_d) > H.** A3’te filtreli farkın histerezis ile karşılaştırılması. [Doğrudan kod](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/decision_engine/policy.py#L68-L86)
4. **ΔR(tₑ) ≤ H.** Teorik problem tanımı. Bağlantı uygulama zamanlamasına gider; bu eşitsizlik kodda bir kapı olarak uygulanmıyor. [Doğrudan kod](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/external-handover.cc#L498-L508)
5. **c* = argmax_c RSRP_c(t).** A3 için TTT’yi tamamlayan adaylar arasındaki seçime karşılık gelir. PRB/RF kolları bileşik skor kullanır. [Doğrudan kod](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/decision_engine/policy.py#L75-L88)
6. **L_c(t) = kullanılan / kullanılabilir PRB-sembol.** Son 100 ms bitmiş slotlarda oran. [Doğrudan kod](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/twin/state.py#L65-L74)
7. **L_c(t) ∈ [0,1].** Oran, kullanılan miktar kapasiteyi aşmadığında bu aralıktadır. Kod kırpmaz. [Doğrudan kod](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/quality-metrics.cc#L125-L133)

## 4. Simülasyon ve ağ topolojisi

Ana senaryo ve altıgen saha / UE hareketi. [Senaryo](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/handover-digital-twin.cc#L136-L181) · [BuildTopology](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/topology.cc#L71-L181)

## 5. Radyo kanal modellemesi

UMi/ThreeGpp fabrikaları ve bina koşulları. [Kanal kurulumu](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/handover-digital-twin.cc#L169-L178) · [Yayılım ortamı](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/radio-environment.cc#L134-L185)

## 6. Ölçüm ve veri işleme

PHY raporu, grid ve nedensel özellik. [Telemetri](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/telemetry.cc#L83-L150) · [Özellik ve hedef](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/dataset/build.py#L94-L174)

## 7. Hücre yükü hesaplaması

Son tamamlanmış slotlardan PRB-sembol payı. [Canlı PRB](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/twin/state.py#L60-L74) · [Slot izi](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/quality-metrics.cc#L116-L133)

## 8. Dijital ikiz durum senkronizasyonu

Zamanlı Unix soketi bariyeri ve CSV bayt sınırı. [Barrier.observe](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/twin/run.py#L64-L103)

## 9. Dinamik ağ durumu

UE konumu, serving, yük, ölçüm ve tahmin. [Twin.update](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/twin/state.py#L60-L130)

## 10. Random Forest eğitimi ve tahmini

Eğitim bölmesi ve toplu canlı çıkarım. [Eğitim](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/dataset/train.py#L147-L177) · [Tahmin](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/twin/state.py#L132-L145)

## 11. Handover karar mekanizması

A3, PRB, TTT ve RF güvenlik kapıları. [Uygunluk ve seçim](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/decision_engine/policy.py#L68-L94) · [RF katkısı](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/twin/state.py#L147-L187)

## 12. Kararların ns-3 ortamına geri beslenmesi

Komut zamanlama, RRC kontrolü ve gerçek NR/X2 çağrısı. [Zamanlama](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/external-handover.cc#L493-L508) · [Uygulama](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/external-handover.cc#L112-L162)

## 13. Performans değerlendirmesi

Handover, ping-pong, goodput, gecikme ve PRB. [Ham ölçüm hesabı](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/research/plot_presentation_pilot.py#L35-L73)

## 14. PacketRusher ve Open5GS protokol doğrulaması

Kayıtlı kararın açık çevrim tekrarı, NGAP ve GTP-U. [Laboratuvar](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/packetrusher-lab/README.md) · [Sinyalleşme metrikleri](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/packetrusher-lab/analyze.py#L71-L83)

## 15. Streamlit görselleştirme

Arşiv koşusu ve UE seçimi, zamanlı oynatma. [Streamlit](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/viewer/app.py#L13-L55)

## 16. Deney sonuçları ve grafikler

Doğrulanmış sayılar, slayt görseli ve politika karşılaştırması. [Kanıt matrisi](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/EVIDENCE_MATRIX.md) · [Grafikler ve veri kaynakları](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/research/PRESENTATION_PILOT_ANALYSIS.md) · [Slayt 2 grafiği](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/ns-3-dev/scratch/handover-digital-twin/results/presentation-analysis.Nv541P/slayt-02-rsrp.svg)

## 17. Sunum rehberi

Soru bazında doğrudan kaynak erişimi. [Sunum rehberi](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/SUNUM_REHBERI.md)

## 18. Canlı demo rehberi

Doğrulanmış deney ve oynatma komutları. [Demo](https://github.com/zeynepsenaarslan/handover-digital-twin/blob/2cd0b7c61b32f9087dadd277a02736e7dc521428/DEMO.md)
