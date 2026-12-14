# 100 ms XGBoost ve RF eşlenmiş GuardedTwin deneyi

Bu sonuçlar tek seedli, 21 hücreli, 50 UE'li ve 30 saniyelik araştırma pilotuna aittir. Değerlendirme aralığı 2–30 saniyedir. 100 ms uygulama gecikmesi simülasyon saatindedir.

| Ölçüt | A3 | RF+PRB | Guarded RF | Guarded XGBoost |
|---|---:|---:|---:|---:|
| Başlatılan / tamamlanan HO | 640 / 640 | 749 / 749 | 629 / 629 | 629 / 629 |
| Hata izi | 0 | 0 | 0 | 0 |
| Ping-pong / tamamlanan HO | 90 / %14,06 | 120 / %16,02 | 78 / %12,40 | 78 / %12,40 |
| Goodput, Mbit/s | 71,516 | 71,630 | 72,841 | 72,841 |
| Ortalama / P95 paket gecikmesi, ms | 45,175 / 164,116 | 41,820 / 159,578 | 46,670 / 164,275 | 46,670 / 164,275 |
| Koşu sonu teslim oranı | %70,47 | %70,57 | %71,70 | %71,70 |
| Hücre başına ortalama / en yüksek PRB-sembol kullanımı | %32,10 / %69,55 | %35,63 / %64,85 | %34,40 / %68,61 | %34,40 / %68,61 |
| Tahmin vetosu | — | — | 0 | 0 |
| İkiz işlem duvar süresi p50, ms | 11,398 | 18,409 | 19,114 | 13,636 |

PRB değerleri değerlendirme penceresindeki her hücrenin kullanılan/kullanılabilir PRB-sembol oranlarının eşit ağırlıklı ortalaması ve maksimumudur. Teslim oranı koşu sonu oranıdır ve o anda kuyrukta veya uçuşta kalan paketleri içerir. Hata izi sıfırı mevcut trace kapsamıyla sınırlıdır. RF ve XGBoost GuardedTwin arasında tabloda ağ metriklerinin tamamında bağıl fark %0'dır. İkiz işlem süresi medyanı %28,66 daha düşük ölçüldü. Duvar saatleri farklı anlarda ölçüldü ve sistem yükünden etkilenir.

75.000'e yakın rota kontrolünde 74.950 anahtar eşleşti. En büyük koordinat ve hız farkı 0 idi. Handover başlangıcı, başarısı, hata izi, komut, bağlantı, paket alım ve PRB slot CSV dosyalarının RF/XGBoost SHA-256 değerleri ayrı ayrı eşleşti. Aynı rota ve koşul altında iki kolda 688 aday önerisinin 675'inde tahmin vardı, tahmin üst sınırı sıfırın altına inmedi. 55 ters geçiş ertelemesi oldu. Tahmin mekanizması iki koşuda da karar değiştirmedi, ağ performansında model üstünlüğü çıkarılamaz.

Kayıtlı RF durumlarında 675 eşleşen tam özellikli öneri üzerinde RF ve XGBoost tahminlerinin ortalama mutlak farkı 1,895 dB oldu. İki modelin de kendi kalibrasyonuyla risk kapısı 0 kez tetiklendi. Bu analiz aynı gözlenen ağ durumları üzerinde karşıolgusaldır. 32 ölçümlü medyan tekli/toplu 150 aday çıkarım süresi RF için 4,011/4,633 ms, XGBoost için 0,175/0,322 ms idi.

XGBoost 100 ms modeli aynı eğitim/validasyon gruplarıyla eğitildi, 28.200 doğrulama artık değeri üzerinden tek taraflı %95 üst hata sınırı 11,180 dB hesaplandı. Erken durdurma ve kalibrasyon doğrulama bölümünü yeniden kullanıyor. Kısa canlı kontrolde 14 özellik sırası ve 100 ms ufku eşleşti, 6.450 canlı tahmin yeniden hesaplamayla bire bir eşleşti, 24/24 karar önerisine tahmin ulaştı. Eksik zorunlu özellikli adaylar canlı tahminden çıkarılır.

Tam koşuda bağımsız kayıt denetimi 50/50 bağlı ve hareketli UE, 50/50 veri alan akış, 1.573.950 PHY ve grid satırı, 1.499.004 komşu raporu, 629 eşleşmiş HO ve 78 ping-pong bildirdi. `/usr/bin/time` geçen duvar saatini 1:48:56, CPU kullanıcı süresini 2.226,33 s ve en yüksek RSS'yi 316.044 KiB bildirdi. ns-3 summary `wall_seconds=2226.31` ve kendi tepe RSS'si 296.384 KiB kaydetti. Bu iki süre farklı kaynak sayaçlarıdır.

Kaynaklar: [karşılaştırma JSON](comparison.json), [aynı durum analizi](same-state-comparison.json), [kısa doğrulama](smoke-check.json), [XGBoost modeli](xgboost-100.pkl), [kalibrasyon](calibration-100.json), [ham XGBoost koşusu](guard-30s), [ham RF koşusu](../guarded-experiment-01/pilot-30s-guard-100), [grafik SVG](karsilastirma.svg), [grafik PNG](karsilastirma.png), [kaynak tüketimi](guard-30s.resources).
