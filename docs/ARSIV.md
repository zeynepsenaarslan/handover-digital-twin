# Sonuç arşivi ve provenans

Yayın paketi kaynak, Türkçe araştırma belgeleri, seçilmiş gerçek metrik özetleri, senaryo ayarları ve grafikler içerir. Tam CSV, Parquet, eğitilmiş modeller, PCAP ve üçüncü taraf kurulumları özgün yerel arşivden okunur. Konumlar projeye göre verilmiştir.

| Arşiv | Özgün proje köküne göre konum |
|---|---|
| Ham simülasyon, politika ve model | ns-3-dev/scratch/handover-digital-twin/results/ |
| Canlı 10/30 s ve yeni N2 deneyi | ns-3-dev/scratch/handover-digital-twin/results/long-live-fixed.3KPDnN/ |
| RF model ve Parquet | ns-3-dev/scratch/handover-digital-twin/results/ml-pilot.72VTb1/ |
| Önceki N2/N3 PCAP ve UDP | packetrusher-lab/runs/baseline/ ve packetrusher-lab/runs/twin-replay/ |
| Dış bağımlılıklar | packetrusher-lab/{packet,rootfs,pydeps}/ ve ayrı ns-3 kaynak ağacı |

Her koşunun args, seed ve analiz yolları [katalogda](../ns-3-dev/scratch/handover-digital-twin/EXPERIMENT_CATALOG.md). Tam iz gerektiren komutlar DEMO içinde özgün arşiv yoluna çalışır. Özetlerde kişiye özgü mutlak yol önekleri yer tutucuyla değiştirildi; sayı ve eksik alanlar korunuyor. Kısmi denemeler, 60 s hash kapısı ve kota hatası belgelerde görünür. arşive yönlenen bağlantılar bu depo kopyasına alınmayan dosyaları belirtir.
