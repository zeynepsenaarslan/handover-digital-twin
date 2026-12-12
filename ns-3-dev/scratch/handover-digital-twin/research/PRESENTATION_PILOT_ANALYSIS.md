# 30 saniyelik canlı pilot · sunum ve karar denetimi

Kaynak, [birleşik senaryo kampanyası](../results/long-live-fixed.3KPDnN). 21 hücre, 50 UE, bina ve dengesiz yük, sabit DL/DL/DL/DL/UL, seed 1. Değerlendirme [2,30) s. Her kolun arguments.txt ve twin-run.json dosyası etkin ayarları saklar. Tek eşlenmiş bloktur.

## 1. İkinci slayt için olay

Dört koldaki 2.877 komut için karar ve planlanan uygulama nanosaniyesi, external-handover-events.csv içindeki gerçek uygulama anıyla bire bir aynı. Kullanılan twinDelayMs=0. Bu deneyde azalan avantajın karar–uygulama gecikmesine bağlanabileceği uygun olay bulunmadı. 20 ms ölçüm yaşı ve milisaniye mertebesindeki handover yürütme süresi ayrı zaman aralıklarıdır.

Alternatif için A3 kolunda karar girdisinde pozitif ham marj olan ve tam +200 ms gerçek PHY örneğinde marjı sıfır veya altına düşen **ilk** komut seçildi. IMSI 21, sabit kaynak 3 / aday 14, karar 1. Her iki karar ölçümü 2,240 s zaman damgalı ve 20 ms yaşında. Ham aday−kaynak farkı **+2,709 dB**. Karar ve uygulama **2,260000000 s**, UE başlangıcı **2,260000161 s**, UE tamamlanması **2,263535713 s**. 2,260 s damgalı başka bir ham PHY çiftinde fark +21,057 dB. Bariyerin kullandığı rapor 2,240 s çifti. 2,460 s’de fark **−10,505 dB**. Bu, gerçekleşmiş handover ve bağlantı geri beslemesi altında ölçülen sabit hücre çiftinin değişimidir.

A3 skoru EWMA filtreli fark üzerinden **>3 dB** koşulunu kullanır. Aday başına TTT 256 ms. 20 ms değerlendirme bariyerleri nedeniyle ilk uygun kontrol 260 ms veya daha sonra olabilir. Ölçüm üst yaşı 20 ms, güncel aday tabanı −120 dBm. Kayıtlardan tekrar elde edilen EWMA kaynak ve aday değerleri sırasıyla −82,815 ve −74,681 dBm. Filtreli fark ve gerçek karar skoru **+8,134 dB**, TTT yaşı **260 ms**. PRB ya da RF terimi bu A3 kararına eklenmedi. Grafikte yalnız gerçek ham PHY değerleri var. Karar skoru grafikten okunmaz.

[SVG](../results/presentation-analysis.Nv541P/slayt-02-rsrp.svg) · [300 DPI PNG](../results/presentation-analysis.Nv541P/slayt-02-rsrp.png) · [Grafik noktaları, karar ve zamanlar](../results/presentation-analysis.Nv541P/plot-evidence.json) · [A3 ham koşu ve ayarlar](../results/long-live-fixed.3KPDnN/30s-a3)

## 2. Akademik politika grafikleri

| Kol | HO | Ping-pong / HO | Kısa / bitişi gözlenen ziyaret | Goodput Mbit/s | Gecikme p50 / p95 ms | Ağ PRB tahsisi |
|---|---:|---:|---:|---:|---:|---:|
| A3 | 649 | 90/649 (%13,87) | 273/600 (%45,50) | 74,775 | 11,064 / 163,217 | %33,68 |
| PRB | 797 | 159/797 (%19,95) | 439/747 (%58,77) | 71,345 | 9,237 / 153,931 | %36,87 |
| RF | 649 | 90/649 (%13,87) | 273/600 (%45,50) | 74,775 | 11,064 / 163,217 | %33,68 |
| RF+PRB | 782 | 156/782 (%19,95) | 422/732 (%57,65) | 71,244 | 9,044 / 153,304 | %36,95 |

Ping-pong oranı iki tamamlanması da değerlendirmede olan, aynı UE için doğrudan ters yönlü dönüş (≤1 s) / bütün değerlendirme HO tamamlanmaları. Bu, tamamlanma başına olay sıklığıdır ve risk tahmini olarak kullanılmamalı. Kısa ziyaret oranında payda aynı UE için ardışık, hedef–kaynak uyumlu iki tamamlanmanın oluşturduğu **girişi ve çıkışı görülen** ziyaretler. Pay o kümede ≤1 s kalanlar. Sondaki çıkışı gözlenmeyen son ziyaretler ile ilk geçişten önceki başlangıç oturumu paydada yer almaz. Her ters geçiş bağımsız olarak handover-duration.csv’den çıkarıldı ve ping-pong.csv ile eşleşti. [Olay üretim kodu](../telemetry.cc)

Goodput [2,30) s aralığındaki benzersiz alınan baytlar üzerinden. Gecikme aynı teslimlerin tRx−tTx değerlerinden. Ağ PRB tahsisi gözlenen slotlarda Σkullanılan/Σmevcut PRB-sembol. Duvar süresi GNU time, RSS azami tek süreç ölçüsü. Gözlenmeyen slotlar sıfır tahsis olarak doldurulmaz.

- HO ve oranlar [SVG](../results/presentation-analysis.Nv541P/politikalar-handover.svg) · [PNG](../results/presentation-analysis.Nv541P/politikalar-handover.png)
- Goodput/gecikme [SVG](../results/presentation-analysis.Nv541P/politikalar-hizmet.svg) · [PNG](../results/presentation-analysis.Nv541P/politikalar-hizmet.png)
- PRB/süre/RSS [SVG](../results/presentation-analysis.Nv541P/politikalar-kaynak.svg) · [PNG](../results/presentation-analysis.Nv541P/politikalar-kaynak.png)

Rota denetimi, hücre 1/BWP 0 konum kopyasını seçer ve yinelenmeyen (zaman, IMSI) anahtarlarının kapsamını ve sırasını tam eşit ister. Üç konum ve üç hız bileşeninde sonlu değer ve fiziksel birimli mutlak tolerans kullanır. Önerilen tolerans **10⁻⁷ m / 10⁻⁷ m/s**. Bu, 20 ms’de en düşük 10 m/s nominal hızın 0,2 m adımına göre 2 milyon kat daha küçük bir konum toleransıdır. Hız toleransının tek adımdaki etkisi 2×10⁻⁹ m. Eşik, CSV gösterim farklarını tolere ederken fiziksel rota farklarını sıkı biçimde sınırlar. 74.950 anahtar bütün kollar için eşit. Azami x/y farkı 1,00005×10⁻⁹ m, z ve hız farkları 0. Eski kampanya hash kapısına müdahale edilmedi.

## 3. Politika sabitleri ve RF etkisi

Yük oranları 0–1 aralığında. 10 katsayısı, 10 yüzde puanı yük farkına **1 dB skor eşdeğeri** verir. Bu, erken çevrimdışı motorun sabiti ve canlı deneyin devraldığı pilot ağırlıktır. Belgelerde neden tam 10 seçildiğini gösteren ağırlık taraması veya veri uyumu bulunmadı. 0,25 katsayısı öngörü–güncel farkın dörtte birini alır, 2 dB sınırı RF katkısını 3 dB histerezisten küçük tutar, ham +1 dB kapısı güncel pozitif radyo kanıtı ister, histerezis+6,5 dB koşulu 9,5 dB tahmin eşiği verir. 6,5 değeri kodda ihtiyat marjı olarak geçer. Belge bu değerleri pilot mühendislik korumaları olarak kaydediyor. 0,25, 1, 2 veya 6,5 için belgelenmiş optimizasyon, kalibre edilmiş tahmin aralığı veya MAE’ye bağlanan bir türetim yok. PRB terimi kullanılırsa ek filtreli radyo tabanı −3 dB. [Politika](../decision_engine/policy.py) · [İkiz sabitleri](../twin/state.py) · [Karar geçmişi](../DECISIONS.md)

| [2,30) s aday-gözlemi | RF | RF+PRB |
|---|---:|---:|
| Sonlu model tahmini | 209.997 | 209.985 |
| Reddedilen, toplam | 208.269 | 208.181 |
| Aday RSRP tabanı | 482 | 466 |
| Güncel ham marj kapısı | 171.679 | 170.526 |
| Tahmin kapısı | 36.108 | 37.189 |
| Bonus hesaplanan | 1.728 | 1.804 |
| Pozitif / sıfır | 430 / 1.298 | 497 / 1.307 |
| 2 dB’ye ulaşan | 4 | 16 |
| Skoru 3 dB eşiği üstüne çıkaran | 0 | 10 |
| Pozitif bonuslu seçili komut | 24 | 27 |
| Tek aday bonusu kaldırılınca komut çıktısı değişen aday | 0 | 2 |
| O andaki tüm bonuslar kaldırılınca komut çıktısı değişen UE-bariyeri | 0 | 1 |

Kapı nedenleri kod sırasına göre ilk redde aittir. Her iki kolda model tahmini eksikliği ve UE durumu kaynaklı ek ret sıfır. Son iki satır aynı filtre/TTT geçmişinde yalnız o bariyerin bonusunu kaldırır. Bir bariyerde iki adayın tekil kaldırılması sonucu değiştirebilir. Bu nedenle iki satır farklı sayım birimlerine sahip. Gölge politikada ise bonus bütün kayıt boyunca kapalı ve TTT ayrı ilerler. Gözlenen ağ ve serving geçmişi dondurulur. Dört politika komut dizisi üretim koduyla tekrar oynatılarak arşivdeki komutlarla eşleştirildi. A3/RF 649 komutta aynı. RF’de pozitif katkılar eşik, TTT veya hedef seçimi üzerinden komutu değiştirmedi.

**İlk PRB/RF+PRB ayrışması 14,600 s, IMSI 30, kaynak 8, aday 9.** Her iki kol IMSI 28 için aynı komutu verdi. Ek IMSI 30 komutunda filtreli marj **7,924 dB**, ham marj **4,579 dB**, 200 ms tahmin **10,093 dB**. Kaynak/aday yükü **%15,52/%70,93**. PRB dahil RF’siz aday 9 skoru **2,383 dB**, RF bonusu **1,379 dB**, toplam **3,762 dB**, geçerli TTT **260 ms**. O anda aday 9’un bonusunu kaldırınca komut çıkmadı. Bonus kapalı gölge ve gerçek PRB kolunda aday 4 **3,048 dB** skorda ve **60 ms** TTT geçmişiyle bekledi. Ek komut 14,600 s’de uygulandı, 14,603535713 s’de tamamlandı. Sonraki gerçek PRB kolu bu UE’yi 14,880 s’de 8→11, RF+PRB 14,900 s’de 9→11 yönlendirdi. İlk fark aynı gözlem üzerindeki bonus etkisiyle doğrulanır. Daha sonraki hareketler değişen serving, radyo ve yük geri beslemesini içerir. İki kolun toplam eylem farkları doğrudan RF’ye atfedilemez.

[Karar denetimi JSON](../results/presentation-analysis.Nv541P/bonus-audit-final.json) · [PRB hamı ve ayarlar](../results/long-live-fixed.3KPDnN/30s-prb) · [RF+PRB hamı ve ayarlar](../results/long-live-fixed.3KPDnN/30s-rf-prb)

## Yeniden üretim

Proje dizininden, matplotlib ve numpy kurulu deney Python yorumlayıcısıyla. Yeni boş çıktı dizini kullanılır.

```bash
out=$(mktemp -d results/presentation-analysis.XXXXXX)
python research/plot_presentation_pilot.py results/long-live-fixed.3KPDnN "$out"
python research/audit_policy_bonus.py results/long-live-fixed.3KPDnN \
  "$out/bonus-audit.json" --slide "$out/plot-evidence.json"
```
