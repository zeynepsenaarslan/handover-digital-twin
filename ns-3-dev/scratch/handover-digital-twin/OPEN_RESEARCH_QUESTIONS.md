# Açık araştırma soruları

[Çalışma envanteri](RESEARCH_INVENTORY.md) · [kanıt matrisi](EVIDENCE_MATRIX.md). Bu liste bilimsel hipotezleri, analiz açıklarını ve ikincil geliştirme seçeneklerini ayırır.

| Öncelik | Soru ve mevcut kanıt | Eksik kanıt / kapanış ölçütü |
|---|---|---|
| 1 · Karşılaştırma denetimi | 30 s rota metin özeti başarısız. 74.950 zaman–UE anahtarı eşit, ölçülen fark yaklaşık 10⁻⁹. | Anahtar/sıra eşitliğini ve koordinat/hız toleransını ayrı kontrol eden, toleransı önceden tanımlı bir denetim. Mevcut hamdan dört kol tablosu ve grafik. İlk aşamada simülasyon tekrarı gerekmez. |
| 1 · RF’nin karar etkisi | 30 s A3/RF komutları aynı. PRB/RF+PRB’de 896 zaman–UE anahtarı farklı. | Aynı gözlemden RF bonusu açık/kapalı karar ve TTT izi; ilk ayrışma ile geri besleme sonrası ayrışmayı ayır. Bağımsız bloklar ve seed/rota düzeyinde etki aralığı. |
| 1 · Hizmet sürekliliği | Enjekte edilmiş Joining timeout UE başarısını paket hizmetinden ayırdı. Normal koşul sonu açığı kuyruk/uçuşu içeriyor. | RLF, yeniden bağlanma ve hizmet boşluğunu UE/gNB/uygulama katmanlarında ayrı tanımla; eşzamanlı canlı trafik, yeterli örnekleme ve son pencere/drain ile kayıp ve sansürü ayır. |
| 1 · Bilimsel kapsam | Tek seed’li 30 s canlı blok ve kısa dört aileli tahmin eğitimi mevcut. | Birden çok bağımsız rota/seed, yük ve bina kolları. 60 s başlamadı; 120/300 s koşucu kabulü var, deney yok. Tablo ve güven aralığı koşu düzeyinde. |
| 2 · Tahmin yeterliliği | 200 ms holdout MAE daha iyi, kısa testte +3 dB recall düşüyor; yaş 20 ms. | Farklı yaş ve hızlar, PR-AUC/kalibrasyon, eşik yakını ve aday sırası. Yaş etkisi için ayrı gözlem penceresi. RF, XGBoost ve GRU aynı hedef/bölme altında; XGBoost/GRU çalıştırılmadı. |
| 2 · Kanal ve anten gerçekçiliği | Procedure A ve iki bağımsız kanal/koşul duyarlılığı, ayrıca bina ve anten pilotları. | Eşzamanlı farklı UE’ler için uzamsal korelasyon, dış saha/ışın izleme doğrulaması, ayrı kalibrasyon profili, gerçekçi SRS/CSI ve beam yönetimi. Esnek TDD çakışmasının kök nedeni açık. |
| 2 · Sinyalleşme ölçümü | N2/N3 replay üç başarılı UE akışı; eski izlerde SACK zamanlaması ~200 ms’yi destekliyor. | SCTP ayarı kontrollü A/B, tekrarlı protokol süre dağılımı; canlı ikiz–lab gözlem ve geri besleme, kimlik ve gecikme sözleşmesi; gerçek RF süresi için ayrı radyo kanıtı. |
| 3 · Dış karşılaştırıcı | Vigo SBGH kodu ve denklemi incelendi; PRB tahsisiyle bant genişliği vekili farkı belgelendi. | Referans SBGH ve ayrı FR1 portu. Başvuru veya soru kümesi gerektirirse ekle; politikaların mevcut sırasını değiştirme. |
| 3 · Provenans | ns-3 ve NR commitleri, args ve ham izler mevcut; scratch commit geçmişi görünmüyor. | Kod/ikili/config/model hash manifesti ve ortam kilidi; doldurulmuş TÜBİTAK metniyle amaç eşleme. paper.pdf ve kanal makalesinin tam deney ayarları doğrulanmadı. |

## Kapsam dışı veya ikincil

Tam OAI/free5GC yığın eşdeğerliği, gerçek saha donanımı, RTC/HIL döngüsü, UMa/RMa saha kalibrasyonu, bağımsız anten optimizasyonu ve NetSimulyzer entegrasyonu bu UMi + tahmin + handover araştırmasını tamamlamak için zorunlu görünmüyor. Native başlangıç seçiminin iyileştirilmesi destekleyici iş. Tam Xn laboratuvarı ve canlı PacketRusher geri beslemesi açık genişletmeler. Mevcut sistem prototipini anlatmak için bunları bitmiş iş olarak kullanma.

### 30 s analiz güncellemesi

Mevcut dört kol için 10⁻⁷ m / m/s toleranslı, tam anahtar eşitliğine dayalı rota denetimi geçti. Dört politika grafikleri ve oran paydaları doğrulandı. İlk RF+PRB ayrışması aynı girdide bonusu kaldırarak yeniden üretildi. Sonraki kararların ağ geri beslemesinden ayrılması ve diğer seed’lere genelleme açık. [Analiz ve ham kayıt bağlantıları](research/PRESENTATION_PILOT_ANALYSIS.md)
