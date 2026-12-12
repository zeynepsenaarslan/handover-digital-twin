# Doğrulama sonuçları

Veri dizini `results/channel-load.Ug6rBc/`. Komut satırı girdileri her koşudaki `arguments.txt` içinde. [analyze-short-runs.py](analyze-short-runs.py) aday eşitliğini, rota eşleşmesini, kanal geçişlerini ve ek kaybı kontrol eder. Aynı analizde RRC eşleşmeleri ve PRB ağırlıklı toplamlar `analysis.json` içinde kaydedildi.

## Durağan handover

| Seed | Adayı farklı UE | Closest durağan / hareketli başlangıç | Skor durağan / hareketli başlangıç |
|---:|---:|---:|---:|
| 2 | 9/24 | 6 / 0 | 5 / 0 |
| 3 | 8/24 | 3 / 1 | 1 / 1 |

Dört koşuda 24 UE bağlandı, 24 akış veri aldı ve tüm başlangıçlar başarıya ulaştı. Önceki 50 UE seed 1 koşuları farklı örnek sayısına ve süreye sahipti. O koşulda 7 hücre için durağan olaylar skor yönteminde artmıştı. Sonuçlar yöntem üstünlüğünü kesinleştirmiyor.

Bu olaylar DL UDP uygulamasının 300 ms başlangıcından önce gerçekleşti. 15 ilk durağan olayın tamamı kaynak/IMSI/RNTI/hedef eşleşmeli bir RRC raporundan 161 veya 272 ns sonra başladı. Hedefin raporlanan üstünlüğü 4–40 dB. Ham PHY üzerinden L3 yeniden hesabında A3 eşiği 20 ms civarında sağlandı ve handover başlangıcına kadar yaklaşık 256 ms geçti. Örneğin seed 2 skor kolunda IMSI 13 için 6→1 hedefinin başlangıç skoru farkı −19,64 dB iken ilk PHY farkı +5,84 dB, son PHY farkı +7,02 dB, kuantalanmış RRC farkı +7 dB idi. Durağan UE için radyo ölçüm farkı tek başına hareket gerektirmez. Yerel A3 kaynakları [UE ölçüm süzgeci ve karar](https://gitlab.com/cttc-lena/nr/-/blob/cedceadda17392c90587fb9400eb9b1f8c236713/model/nr-ue-rrc.cc#L3236) ve [RRC alım izi](https://gitlab.com/cttc-lena/nr/-/blob/cedceadda17392c90587fb9400eb9b1f8c236713/model/nr-gnb-rrc.cc#L2318).

## Binalar ve ek zayıflama

7 hücre ve 12 UE ile 2 saniyede 8.400 geometrik durum örneği, iki bağlantıda toplam üç durum geçişi (2 LOS→NLOS ve 1 NLOS→LOS) ve altı başarılı handover gözlendi. Ayrı sabit LOS deneyinde hedef bağlantının ölçülen RSRP medyanı önce/etkin/sonra −81,04/−93,04/−81,04 dBm oldu. Aralık sınırlarını kesen PHY ortalamaları plato hesabına katılmadı.

## Trafik ve anten

PRB kullanımı 0,2 s sonrasındaki gözlenen slotların tahsisli PRB-sembol toplamının kullanılabilir PRB-sembol toplamına bölümüdür. Kontrol sembolleri paydadan çıkarılır. Bu deneyde ilk bağlanan UE sayısı hücre başına 3–4 idi.

| Profil | MHz | Gönderim aralığı | Nominal toplam yük | PRB kullanımı | Hücre aralığı | Bitişte alınan UDP baytı payı |
|---|---:|---:|---:|---:|---:|---:|
| Düşük | 20 | 50 ms | 4,608 Mbit/s | %1,57 | %1,00–2,88 | %99,68 |
| Orta | 20 | 5 ms | 46,08 Mbit/s | %25,79 | %11,01–49,97 | %97,92 |
| Yüksek | 20 | 0,5 ms | 460,8 Mbit/s | %99,96 | %99,69–100 | %58,50 |
| Orta | 10 | 5 ms | 46,08 Mbit/s | %58,19 | %19,67–95,49 | %87,50 |

Gönderim aralığı kısaldığında zamanlayıcı daha çok kaynak kullandı. Aynı toplam sunulan yükte bant genişliği daralınca mevcut PRB havuzu küçüldü ve kullanım yükseldi. Hücreler arasındaki fark, UE sayısının yanında bağlantı kalitesi ve MCS gibi kaynak ihtiyacını etkileyen değişkenlere bağlı olabilir. Bitiş anındaki teslim oranı, hâlâ kuyrukta veya yolda olan paketleri de içerir.

6 derece downtilt’li yönlü anten pilotu 1×1 ve 2×2 için sırasıyla 1,52 ve 1,66 s sürdü. Her iki kolda 3.276 PHY raporu ve 12 veri alan akış vardı. Serving RSRP medyanları −103,35 ve −104,68 dBm. Bu tek kısa koşu dizinin performans sıralamasını veya duvar saati ölçeklemesini genellemek için yeterli değildir.

Varsayılan en yakın hücre yolunun 1 saniyelik regresyonunda önceki PHY, grid, bağlantı, handover ve trafik CSV’leri bayt düzeyinde eşleşti.

## Pilot hazırlığı, 50 UE

Çıktılar `results/pilot-prep.0RSRSf/` içinde. Ölçülen PRB yüzdesi `evaluationStart=0.35` sonrasındaki slotlarda toplam kullanılan PRB-sembol / toplam kullanılabilir PRB-sembol. Trafik teslim oranında, koşu bitiminde uçuşta veya kuyrukta kalan paketler de açıkta görünür.

### Anten karşılaştırması

Her iki koşu 21 hücre, 50 UE, 20 MHz, 0,8 s, 1.200 bayt / 12 ms DL, 3GPP anten elemanı, gNB 6° downtilt ve UE 1×1 kullandı. SRS kapalı, A3 açıktı. Medyanlar değerlendirme dönemine ait.

| Ölçüt | gNB 1×1 | gNB 2×2 |
|---|---:|---:|
| Duvar saati | 48,24 s | 53,63 s |
| Tepe RAM | 243,2 MiB | 245,7 MiB |
| Serving RSRP | −85,45 dBm | −89,81 dBm |
| Neighbor RSRP | −122,47 dBm | −123,65 dBm |
| Serving RSRQ | −11,99 dB | −12,25 dB |
| DL SINR | 20,14 dB | 15,18 dB |
| Ham PHY / neighbor raporu | 40.950 / 39.000 | 40.950 / 39.000 |
| Başlangıç / değerlendirme döneminde HO | 12 / 8 | 16 / 6 |
| Bağlanan UE / veri alan akış | 50 / 50 | 50 / 50 |

Kısa Direct Path koşusundaki fark, başka bir beam yönetimi politikası veya yerleşimle anten dizisinin performansını belirlemez. Bu koşuda UE handover hata izi satır üretmedi. RLF ve kesinti ayrı ölçülmedi.

### 30 saniyelik hacim hesabı

0,8 saniyelik CSV dosya boyutu ve duvar saati 37,5 ile çarpıldı. 21 hücreli 1×1 için **30,2 dakika, 479,4 MiB**, 2×2 için **33,5 dakika, 479,9 MiB**. 7 hücreli orta yük `load-12` için **25,7 dakika, 177,2 MiB**. Kurulum, başlangıç trafiği, kuyruklar ve olay sayısı süre ile tam doğrusal ölçeklenmeyebilir. Bu hesap sıkıştırmasız CSV içindir.

20 ms ızgarada `t=0` hariç ve bitişten önce 1.499 zaman adımı bulunur. 30 saniyede 50 UE × 21 hücre için **1.573.950 grid satırı**, 7 hücre için **524.650 satır**. Nominal hücre-slot sayısı sırasıyla **1.260.000** ve **420.000**, yayımlanmayan slotlar eksik kalır. Ham PHY ve paket satır sayısı olaylara bağlıdır.

### Hedef kapsaması

Kısa koşularda 0,35 s sonrasında ham PHY raporundan 1.100 karar noktası bulundu. Koşu sonu içinde kalan 100 ve 200 ms hedefleri için **850/850** ve **600/600** çift gerçek ölçüm bulundu. 500 ms hedeflerin tamamı 0,8 s sınırını aşar. Önceki 21 hücreli, 2 s `3-score` koşusunun 0,6 s sonrası için tam çift sayıları **3.250**, **3.000**, **2.250**. Bu sayıların her biri kendi ufkunda bitiş öncesi kalan karar sayısına eşittir. Bu kontrol hedef kapsamasını saydı. Eğitim satırı üretmedi.

### Sabit 20 MHz ve 50 UE ile yük kalibrasyonu

| Aday profil | UDP paket aralığı | Nominal toplam DL talebi | Ölçülen PRB | Bitişte alınan UDP baytı | 30 s süre / CSV tahmini |
|---|---:|---:|---:|---:|---:|
| Düşük | 30 ms | 16 Mbit/s | %13,43 | %96,09 | 11,3 dk / 159,6 MiB |
| Orta | 12 ms | 40 Mbit/s | %52,94 | %81,90 | 25,7 dk / 177,2 MiB |
| Yüksek | 7,5 ms | 64 Mbit/s | %81,03 | %71,98 | 39,3 dk / 195,4 MiB |

SRS/A3 kapalı, 7 hücre, 1.200 bayt DL. 40 ms denemesi %9,94, 5 ms %93,52 ve 2,5 ms %95,04 ölçüldü. Yüksek seçenekte 47/50 akış bitişe kadar veri aldı. Oranlar ağ geneli ağırlıklı ölçümdür. Örneğin düşük profilde hücre başına kullanım %3,86–34,72 arasında değişti. PRB başına taşınabilen baytlar ve kullanıcı dağılımı farklı olduğu için talep ile tahsis doğrusal ölçeklenmedi.

Referans ve bina aileleri 5 ms ile sırasıyla %93,52 ve %96,24 ölçtü. Bina ve birleşik koşuda 14.000 LOS durumu örneği, 2.330 NLOS satırı ve 16 durum geçişi vardı. Bu karşılaştırma bir bileşimin çalıştığını doğrular. Kalibrasyon tablosundaki orta ve yüksek ayarları tüm topolojiler için sabitlemez.

Kalibrasyonun ilk `load-30` ve `uneven-low-background` denemeleri, bekleme işleminin alt süreci kapanmadığı için kısmen örtüştü. Çıktılar korundu. Zaman ve RAM karşılaştırmasında yalnız boş dizinlerde sırayla alınan `*-sequential` tekrarları kullanılır.

### Düşük arka planlı dengesiz koşular ve kesinti sonrası denetim

| Seri koşu | Ağ geneli PRB | Hedef hücre 1 / 2 PRB | Diğer hücreler | Veri alan akış | Simülatör süresi |
|---|---:|---:|---:|---:|---:|
| `uneven-low-background-sequential` | %29,30 | %90,60 / %81,34 | %3,83–9,71 | 49/50 | 31,12 s |
| `combined-low-background` | %39,12 | %97,80 / %99,99 | %7,04–26,60 | 48/50 | 43,99 s |

İki koşuda da 50 UE bağlandı ve 13.650 PHY ölçümü kaydedildi. Birleşik koşuda 14.000 geometrik durum örneğinin 2.330’u NLOS. Bitişte alınan UDP bayt payı dengesiz ve birleşik koşu için sırasıyla %60,14 ve %30,97.

7 Aralık 2026’da `verify-output.py` 13 pilot dizininin tamamında geçti. `analysis-final.json` yeniden hesaplanan çıktıyla bayt düzeyinde eşleşti. İlk örtüşen denemeler ile seri tekrarların ölçüm, PRB, trafik ve grid CSV’leri de bayt düzeyinde eşleşti. Üç seri koşunun çıktı zaman damgaları örtüşmüyor. Son birleşik koşunun başlangıç ve bitiş dosyaları farklı günlere ait. 43,99 s değeri simülatör özetinde kayıtlıdır. Bu değer kesinti dahil takvim süresini göstermez. Sonuç dizinlerinde ayrı stdout/stderr log dosyası bulunmadı.

## Kayıt oynatıcısı ve nedensel grid denetimi

Streamlit 1.68.0, Plotly 6.9.0 ve pandas 3.1.2 ile Streamlit AppTest üzerinde deney ve UE seçimi doğrulandı. `combined-low-background` 7 hücre, 39 kare ve LOS/NLOS katmanlarıyla açıldı. `antenna-2x2` 21 hücre, 39 kare ve dolu handover tamamlanma katmanıyla açıldı. Eski `baseline-10s` 167 kareyle açıldı ve eksik isteğe bağlı metrikler boş durum mesajı verdi. Kare sayısı, Plotly kaydırıcı adımları ve oynat/duraklat düğme tanımları kontrol edildi. Gerçek tarayıcıda etkileşim testi yapılmadı.

`audit-decision-grid.py`, mevcut grid satırlarını ham PHY değerleriyle bire bir bağladı. İki kısa pilot koşusunun değerlendirme döneminde olay yaşı 20 ms ve her birinde 1.100 UE-kararı vardı. 100 ve 200 ms için 850 ve 600 tam çift bulundu. 500 ms hedeflerin tümü koşu sonunda sansürlendi. Mevcut 2 s `association.GGpgW0/3-score` koşusunda 3.500 karar için tam çift sayıları 3.250 / 3.000 / 2.250 oldu. Denetim eğitim satırları üretmez.

## Açık çevrim harici handover

`results/research-validation.mE4AUf/` altında kayıtlı. `a3` yerleşik politika referansı, `reference` karar üretimi için NoOp kolu, `external-verified` Python kararlarıyla NoOp + NR/X2 kolu. Üçü de 0,8 s, 2 saha, tek UE, LOS, SRS kapalı ve ideal RRC. A3 ve komutsuz NoOp bu topolojide sıfır handover ve 149/150 UDP teslimi gösterdi.

- Geçerli karar IMSI 2 için hücre 1→2. API'ye veriliş 250 000 000 ns, UE başlangıç 250 000 161 ns, UE başarı 252 035 713 ns. API'den başarıya 2,035713 ms, başlangıçtan başarıya 2,035552 ms. Uygulama ve başarı anlarında UE `CONNECTED_NORMALLY`, başlangıçta `CONNECTED_HANDOVER`. RNTI 1 iki hücrede de görüldü, önce/sonra hücre kimliği farklıdır.
- Başlangıç bağlantısından önce gelen komut, bilinmeyen hedef, serving hedefi (işlem öncesi ve sonrası), bilinmeyen IMSI ve hem X2 hazırlığı sürerken hem UE `CONNECTED_HANDOVER` durumundayken yeniden gelen komut reddedildi. 799 999 999 ns'deki dönüş talebi kabul edildi, 800 ms koşu sınırında `unresolved_at_stop` kaldı.
- Başlangıçtan önceki 100 ms ve başarıdan sonraki 100 ms içinde 20'şer benzersiz teslim. Ortalama teslim gecikmeleri 2,209 ve 2,263 ms. Aradaki yaklaşık 2,04 ms'de paket teslimi gözlenmedi. 5 ms paket aralığı altında bu sonuç tek başına bir hizmet kesintisi göstermez. Tüm harici koşuda 148/150 teslim, 406,0 kbit/s goodput ve ortalama 2,380 ms gecikme. Teslim edilmeyen iki paketi HO'ya nedensel olarak atfetmek mümkün değildir.
- `external-handover-pilot.py audit` karar kökenini, kabul/ret sırasını, UE trace uyumunu ve paket teslimini kontrol etti. `verify-output.py` A3, NoOp ve başarılı harici kolları doğruladı. `external-retry` ilk başarılı koldur. `external-verified` aktif UE handover durumundaki ek ret kontrolünü içerir. İlk `external` denemesi durdurma sırasında çöktü. Finalizer, cihazları Destroy sırasında okumak yerine Run dönüşünde çağrılınca aynı senaryo yeni dizinde tamamlandı. İlk kısmi çıktı korundu.

Ayrı hata enjeksiyonunda önceki kararların ilk beşi ve `--ns3::NrGnbRrc::HandoverJoiningTimeoutDuration=1ms` kullanıldı. `external-joining-timeout` kolunda 251 000 111 ns'de hedef gNB `HandoverFailureJoining` verdi. Aynı komut 256 535 713 ns'de hedef hücrede UE başarı izi de verdi ve RNTI 1→2 oldu. Olaylar aynı karar kimliğiyle ayrı ayrı saklandı. Uygulama teslimi 39/150 ve goodput 107,0 kbit/s düzeyinde kaldı. 39 teslimin tamamı gNB hata izinden önceydi. UE başarı izinden sonra paket teslimi gözlenmedi. Bu sonuç, UE başarı izini tek başına uçtan uca hizmet başarısı saymamak gerektiğini gösterir. 1 ms gNB timer yalnız hata enjeksiyonuna ait. GNB hazırlık reddinin iz kapsamı ve UE `HandoverEndError` üretimi açık araştırma konuları.

## 21 hücreli eşlenmiş anten dizileri

Koşu ayarları için [SIMULATION_PARAMETERS.md](SIMULATION_PARAMETERS.md), model ve kalibrasyon ayrımı için [DECISIONS.md](DECISIONS.md). 1×1 ve 2×2 mevcut `pilot-prep.0RSRSf` sonuçları, 4×4 ve 8×8 seri tamamlanan `research-validation.mE4AUf` sonuçlarıdır. Yeni koşular mevcut CSV doğrulayıcısından geçti. Hepsinde 50 UE bağlandı, 50 akış en az bir paket aldı ve 40.950 PHY raporu kaydedildi. Raporlanan zaman ve RAM tek ölçüm, eski ve yeni koşular ayrı zamanlarda çalıştırıldı.

| gNB | DL SINR medyanı (dB) | UE medyanlarının medyanı (dB) | SINR örneği | Serving RSRP medyanı (dBm) | UDP teslimi (tüm koşu) | Başarılı HO | Süre (s) | Tepe RAM (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1×1 | 20,14 | 25,96 | 2.918 | −85,45 | 2.459 | 20 | 48,24 | 243,2 |
| 2×2 | 15,18 | 22,88 | 3.688 | −89,81 | 2.401 | 22 | 53,63 | 245,7 |
| 4×4 | 20,21 | 25,32 | 3.044 | −86,88 | 2.446 | 23 | 62,05 | 265,3 |
| 8×8 | 28,68 | 33,40 | 2.600 | −87,49 | 2.586 | 20 | 103,51 | 532,6 |

Radyo istatistikleri `t >= 0,35 s` filtresini kullanır. 2×2 ile ham olay medyanı −4,96 dB değişti. Aynı IMSI'nin kendi medyan farkı alındığında 50 UE'nin fark medyanı −0,79 dB, 23 UE iyileşti. İlk serving eşlemesi aynı olmasına rağmen değerlendirmede 1.100 benzersiz UE-zaman çiftinin 273'ünde serving farklıydı. DL SINR izi `NrUePhy::GenerateDlCqiReport` içinde veri alımı sırasında üretilir. Olay medyanı farklı sayıda veri örneği alan UE'leri farklı ağırlıklandırır. Dizi boyutu hüzme, girişim, hücre seçimi ve zamanlama geri beslemesini birlikte değiştirir. Sabit bağlantı kazancı etkisi, bu ağ istatistiklerinden ayrıştırılamaz. 8×8'in yüksek SINR medyanı da tek seed ve tek yük için gözlemdir. Daha büyük pilot için önerilen varsayılan 2×2, 1×1 kontrol ve 4×4 duyarlılık koludur. 8×8 daha yüksek maliyetli ayrı bir kontrol olarak kullanılabilir.

4×4 ve 8×8 için kısa koşu komutu, `N` ve çıktı dizini her çalıştırmada değiştirilir.

```bash
./ns3 run --no-build "handover-digital-twin --sites=7 --sectors=3 --ues=50 --duration=0.8 --evaluationStart=0.35 --measurementMs=20 --trafficStart=0.15 --packetSize=1200 --packetIntervalMs=12 --directional=1 --downtilt=6 --srs=0 --gnbRows=$N --gnbColumns=$N --output=$OUT"
```

## 11 Aralık 2026 — Aşama 1 karar oynatımı

Kaynak `pilot-prep.0RSRSf/antenna-1x1` ve `antenna-2x2`, çıktı `results/replay-stage1.4YfJIP`. Eşleşme IMSI, kaynak ve hedef kimliği aynı olan olaylar için ±20 ms içinde bire bir. A3 için k=4, histerezis 3 dB, TTT 256 ms, yaş sınırı 20 ms. Sonuçlar ilk 0,35 s dahil bütün koşuyu kapsar. JSON değerlendirme dönemi sayılarını ayrı verir.

| Profil | Politika | Karar | Yerleşik A3 | Eşleşen | 0,35 s sonrası yerleşik/eşleşen |
|---|---|---:|---:|---:|---:|
| 1×1 | A3 | 20 | 20 | 20 | 8/8 |
| 2×2 | A3 | 22 | 22 | 20 | 6/6 |
| 1×1 | RSRP + PRB | 21 | 20 | 15 | 8/4 |
| 2×2 | RSRP + PRB | 26 | 22 | 12 | 6/1 |

Her iki A3 koşusunda eşleşen kararların medyanı yerleşik başlangıçtan 1.161 ns önceydi. 2×2 eşleşmeyen erken olayları IMSI 29 ve 68 için farklı hedef seçimi oluşturdu. PRB karşılaştırmasında amaç yerleşik A3'ü aynen çoğaltmak değildir. Bu tablodan QoS kazanımı çıkarılamaz. Beş birim testi geçti. Dört oynatım 0,19–0,28 s ve en çok yaklaşık 21,3 MiB RSS kullandı. Kaynak simülasyonlar tekrarlanmadı.

30 s 2×2 referans için mevcut kısa koşudan projeksiyon yaklaşık 33,5 dk ve 480 MiB sıkıştırmasız CSV. Ölçülen kısa koşu tepe RAM'i 245,7 MiB; uzun pilot bellek zirvesi ayrıca ölçülmeli. 11 Aralık kontrolünde yaklaşık 1,5 GiB RAM kullanılabilir ve çalışma diskinde 156 GiB boştu.

## 11 Aralık 2026 — 30 s referans pilot

`results/ml-pilot.72VTb1/reference` tam koşusu **26 dk 29 s** sürdü. Simülatörün tepe RSS'i **478,2 MiB**, dış zaman ölçümünün tepe RSS'i **480,5 MiB**. Ham çıktı **502 MiB**, Zstandard Parquet ve kapsam özeti **27 MiB**. Bellek ve disk örnekleri `reference-progress.tsv` içinde.

`verify-output.py --disk-index` ve `audit-decision-grid.py --disk-index` geçti. 50 UE bağlı ve hareketli, 50/50 akışta teslim var, 1.573.950 PHY raporu ve 390/390 başarılı çiftlenmiş handover gözlendi. İlk bağlantı en geç 18,036 ms. 2 s öncesi 32 başlangıç ve 32 başarı, sonrası 358 başlangıç ve 358 başarı. Son erken tamamlanma 1,998036 s. Sınırda açık işlem yoktu. Bu koşuda 2 s sınırı kullanılabilir, son erken olayın sınıra yakınlığı diğer seed'lerde ayrı kontrol gerektirir.

70.000 değerlendirme kararında 210.000 aday satırı üretildi. Güncel grid ölçümü yaşı 20 ms ve eksik özellik oranı %0. Kaynağın koşu sınırı dışında kalanlar ayrı tutuldu.

| Ufuk | Tam etiket | Koşu sonuyla sansür | Koşu içi eksik |
|---|---:|---:|---:|
| 100 ms | 209.250 | 750 | 0 |
| 200 ms | 208.500 | 1.500 | 0 |
| 500 ms | 206.250 | 3.750 | 0 |

### Dört aileli bağımsız kısa eğitim kampanyası

Her ailede 1,4 saniyelik üç bağımsız seed/rota koşusu üretildi. 12 koşunun tümü CSV doğrulamasını geçti. Simülasyonlar seri olarak toplam 18 dk 28 s çalıştı, en yüksek dış RSS 253,1 MiB. 12 farklı ilk hareket izi parmak izi ve her bölmede dört bağımsız koşu doğrulandı. Toplam 93.600 aday satırında koşu içi hedef veya özellik eksiği görülmedi. Eğitim, doğrulama ve testte ayrı ayrı 100/200/500 ms için 28.200/25.200/16.200 geçerli etiket var.

Referans koşularında en yüksek hücre PRB oranı koşuya göre %11,19–18,86. Dengesiz ailede bu değer %84,66–93,04, birleşik ailede %87,31–99,34. Binalı ve birleşik koşuların her birinde NLOS kaydedildi. Bu ölçüm bina kutuları ve uygulanan UE talep düzeni için geçerlidir.

| 200 ms, bağımsız test | MAE dB | RMSE dB | İşaret | Aday top-1 | Çift sırası | Tek tahmin medyanı | 4.096 tahmin medyanı |
|---|---:|---:|---:|---:|---:|---:|---:|
| Persistence | 6,713 | 9,147 | %86,44 | %68,68 | %75,49 | 1,89 µs | 0,002 ms |
| RF temel | 6,356 | 8,433 | %87,39 | %69,52 | %76,58 | 3,49 ms | 20,54 ms |
| RF ek | 6,376 | 8,442 | %87,31 | %69,96 | %76,74 | 3,25 ms | 19,56 ms |

Üç ufkun ortak 16.200 test satırında MAE sırasıyla 100/200/500 ms için Persistence 5,68/6,68/8,50 dB, temel RF 5,28/6,29/8,33 dB, ek RF 5,29/6,31/8,44 dB. 500 ms'de Persistence top-1 doğruluğu %63,61, temel RF %62,52. 200 ms temel RF test MAE kazanımı %5,32. Ek özellikler top-1 sıralamada küçük iyileşme verdi fakat MAE/RMSE'de temel RF'yi geçmedi. Gecikmeler tek iş parçacığında ısınmış modelin çağrı süresidir. Persistence toplu çağrısı mevcut fark sütununu okur.

`models/report.json` bölme ve aile bazındaki metrikleri, `models/predictions-*.parquet` test tahminlerini, altı RF dosyası model ve sıralı özellik listesini saklar. Altı modelin yeniden yüklenen çıktısı üç ufuktaki saklanan tahminleri bire bir üretti. 30 s referans kapsam pilotu model eğitimine girmedi. Bu sonuçlar kısa koşulu pilot içindir.

## 11 Aralık 2026 — Aşama 4 bağımsız 30 s değerlendirme

Daha önce hiçbir model bölmesine girmemiş referans pilotun 208.500 etiketli 200 ms aday satırı kullanıldı. Aşağıdaki modeller diskten yüklendi ve yeniden eğitilmedi. 150 aday gecikmesi 100 sıcak toplu çağrının aynı makinedeki Python ölçümüdür.

| Model | MAE (dB) | RMSE (dB) | İşaret | Top-1 | Çift sırası | 150 aday medyan / p95 (ms) |
|---|---:|---:|---:|---:|---:|---:|
| Persistence | 6,871 | 9,367 | %86,56 | %66,52 | %74,69 | 0,002 / 0,002 |
| RF temel | 6,401 | 8,442 | %87,83 | %67,99 | %76,69 | 4,33 / 4,57 |
| RF ek | 6,420 | 8,462 | %87,75 | %68,04 | %76,68 | 4,35 / 5,06 |

Temel RF zaman dilimi MAE'si 2–5/5–10/10–20/20–30 s için 6,39/6,38/6,35/6,47 dB. Hız gruplarında 0–5/5–10/10–15/15–21 m/s için 5,21/5,82/6,67/7,69 dB. Değerlendirilen bütün çiftler 20 ms yaşında. Bu referans ayrı ölçüm yaşlarının etkisini sınamıyor. Ayrıntılı bant ve örnek sayıları `results/ml-pilot.72VTb1/holdout-stage4/holdout.json` içinde.

### İki hücreli canlı kontrol ve eşlenmiş 21 hücre pilotu

Nihai kayıtlar `results/live-stage4.Dj8Q0M/comparison-final.json` içindedir. İki hücreli `controlled-final` koşusunda IMSI 2'nin hedefine dönen komut gözlem 18'de, simülasyon zamanı 360 ms'de üretildi. Hücre 1→2 komutu ek 5 ms ile 365 ms'de uygulandı. NR başlangıcı 365,000161 ms, UE tamamlanması 367,035713 ms. Sonraki bariyerde RRC serving hücre 2 görüldü. Bu UE'ye tamamlanma sonrasında 106 benzersiz paket ulaştı. 38 canlı tahmin kaydedildi. Kontrollü sinyal zayıflamasında geçişi mevcut radyo kanıtı tetikledi. Soket eşinin bulunmadığı 0,12 s koşusunda beş bariyerin tamamı komutsuz kapandı.

| 21 hücreli politika | Tamamlanan / başlatılan | Ping-pong | Goodput (Mbit/s) | Teslim oranı | Paket gecikmesi medyan / p95 (ms) | Hücre PRB aralığı |
|---|---:|---:|---:|---:|---:|---:|
| A3-RSRP | 21/21 | 0 | 32,329 | %84,75 | 2,890 / 132,934 | %4,72–60,37 |
| RSRP + PRB | 23/23 | 1 | 32,866 | %86,16 | 2,833 / 111,956 | %5,29–46,09 |
| RF + RSRP | 21/21 | 0 | 32,329 | %84,75 | 2,890 / 132,934 | %4,72–60,37 |
| RF + RSRP + PRB | 23/23 | 1 | 32,866 | %86,16 | 2,833 / 111,956 | %5,29–46,09 |

Her kolda 39 bariyerin tamamı yanıt aldı ve 5.100 aday satırındaki temel ve ek özellikler ham CSV üzerinden yeniden üretilen çevrimdışı satırlarla bire bir eşleşti. Bütün UE tamamlamalarında sonraki serving gözlemi ve en az bir paket teslimi vardı. İzlenen UE/gNB hata kanıtı görülmedi. Goodput ve gecikme değerlendirme aralığından, teslim oranı bütün akıştan hesaplandı. 23 tamamlamalı kollarda bir ping-pong görüldü. İki RF kolunda üçer seçili aday tahmin katkısı aldı. Komut CSV'leri ilgili tahminsiz kollarla bayt düzeyinde aynı olduğundan bu koşu RF'nin politika çıktısına veya QoS'ye ek katkı göstermedi.

RF+PRB kolunda medyan duvar süreleri gözlem aktarımı 0,197 ms, özellik hazırlama 9,278 ms, 150 aday model çağrısı 5,228 ms, politika 0,886 ms ve komut aktarımı 0,063 ms. Ölçüm yaşı 20 ms. Bu kolda ek simülasyon karar gecikmesi 0 ms, medyan API→HO başlangıcı 161 ns, HO başlangıç→UE tamamlanma 2,036 ms. Kontrollü kolda 5 ms ek gecikmenin ayrıca uygulandığı görüldü. Kısa ve tek seed'li sonuçlar uzun dönem hizmet sürekliliğini değerlendirmez.

İlk denemelerde sandbox soket erişimini engelledi, ardından model yüklemesi sırasında bariyer zaman aşımı kısmi CSV satırı okunmasına yol açtı. Yerel soket erişimiyle, modelin önceden yüklenmesi ve yayımlanan bayt sınırlarıyla sorun giderildi. İlk RF+PRB kolunda ölçüm zamanı filtresi, rapor aralığı ile karar zamanındaki yaşı karıştırdı. Kaynak zamanına göre EWMA düzeltildi, kontrollü ve RF+PRB kolları yeni klasörlerde tekrarlandı. İlk çıktılar korundu. Üç yeni birim testi ve Streamlit AppTest geçti.

## 11 Aralık 2026 — Ayrı PacketRusher/Open5GS laboratuvarı

Laboratuvar ns-3 deposunun yanındaki `../packetrusher-lab` dizinindedir. Ubuntu 26.04.1, x86_64, Linux 7.0.0-30 üzerinde PacketRusher v2.0.0 hazır ikilisi, Open5GS 2.8.0~resolute6 PPA paketlerinden çıkarılan ikililer ve MongoDB 8.0.40 kullanıldı. 2 gNB, 1 UE, IPv4 PDU ve PacketRusher userspace backend. Bağımsız kullanıcı/ağ ad alanları, iki veth çifti ve laboratuvara özgü TUN ile çalıştı. Host paket yönetimine paket kurulmadı. Sysctl yalnız ağ ad alanındaki IPv4 forwarding için değiştirildi ve deney süreçleri kapatıldı.

UE 1, gNB `000008` üzerinde kayıt ve PDU 1 ile 10.45.0.2 aldı. Python Unix soketinden N2 komutu gönderdi. Ardından `000009` üzerinde aynı UE IP ve PDU gözlendi. PCAP sırası HandoverRequired, HandoverRequest, HandoverRequestAcknowledge, HandoverCommand ve HandoverNotify. N3 DL hedefi 198.51.100.2'den 198.51.100.3'e, UL kaynağı da aynı yönde değişti. İki koşuda TEID değeri her yön için geçiş boyunca aynı kaldı. Yol değişimi IP ve TEID birlikte izlenerek doğrulandı.

| Ölçüm | Temel | İkiz komutu tekrar oynatma |
|---|---:|---:|
| N2 hazırlık (ms) | 3,966 | 4,091 |
| Hedef N2 kaynak tahsisi (ms) | 0,337 | 0,451 |
| HandoverCommand → HandoverNotify (ms) | 206,415 | 200,367 |
| HandoverNotify → ilk hedef DL GTP-U (ms) | 7,081 | 5,815 |
| Son kaynak DL → ilk hedef DL GTP-U (ms) | 10,254 | 10,177 |
| UDP gönderim/yanıt | 225/225 | 232/232 |
| Hedef DL geçişindeki UDP alım aralığı (ms) | 10,155 | 10,153 |
| UDP medyan RTT (ms) | 1,199 | 1,210 |
| En uzun UDP yanıt aralığı, tüm gözlem (ms) | 55,790 | 12,337 |
| Open5GS + MongoDB + PacketRusher toplam örneklenmiş tepe RSS (MiB) | 402,4 | 402,1 |
| PacketRusher örneklenmiş tepe RSS (MiB) | 19,4 | 19,6 |
| Toplam örneklenmiş süreç CPU (çekirdek-saniye) | 0,78 | 0,82 |

UDP nominal aralığı 10 ms. Ölçülen akışta kayıp gözlenmedi. Alt örnekleme aralığındaki kesinti hakkında sonuç vermez. Başlangıç ve son süreç CPU örnekleri 200 ms periyotludur, kısa ömürlü kenar işlemleri kaçabilir ve toplam RSS ortak sayfaları iki kere sayabilir. Soket turu 101–102 ms civarında iken NGAP HandoverNotify daha sonra görüldü. Soket `ready` durumu tamamlanma zaman damgası yerine kullanılmadı. Protokol zamanları Ethernet PCAP'ten çıktı. İlk ortak-ad-alanı denemesinde kayıt/PDU başarılı, UDP doğrulaması başarısızdı. Ayrı RAN/çekirdek/veri ağı ile düzeldi. `tcpdump` küresel kullanıcıya yetki düşüremediği için son koşularda izole veth üzerinde Python AF_PACKET kullanıldı.

İkinci koşu mevcut ns-3 kontrollü ikiz komutunun IMSI 2, hücre 1→2 bilgisini açık eşlemeyle PacketRusher UE 1, gNB 000008→000009 olarak uyguladı. Hedef ve PDU durumu gerçek soket yanıtından geri okundu. Canlı RF ölçümü ve canlı ikiz karar döngüsü bu köprüde çalıştırılmadı. Ham kanıt `runs/{baseline,twin-replay}/n2-n3.pcap`, `udp-live.tsv`, `cpu-rss.tsv`, `result.json` ve `analysis.json` dosyalarındadır.

## 11 Aralık 2026 — Kanal sürekliliği ve SCTP zaman incelemesi

Önceki PacketRusher koşuları salt okunur incelendi. Hedef SACK sonrası Notify DATA 53–73 µs içinde hatta çıktı. Yerel ns-3 kanal/propagation test paketleri ve 0/5/20 ms kanal eşiğine sahip üç kısa eşlenmiş LOS koşusu geçti. Analiz [bilimsel planda](research/SCIENTIFIC_PLAN.md) ve ham özet `results/channel-science.llHDLk/analysis.json` içinde.

## Canlı performans araçlarının yeniden oynatma kontrolü

0,8 s eşlenmiş dört politika izi yeni analiz araçlarıyla doğrulandı. A3 ve RF 21'er, PRB ve RF+PRB 23'er başarılı handover üretti. Her RF kolunda üç seçili komuta pozitif skor katkısı vardı. Aynı politika çiftinde karar zamanı, IMSI ve hedef hücre değişmedi. Eski PacketRusher kaydı özgün komut SHA-256 özetiyle eşleşti. Tek kontrollü komut için N2 hazırlık 4,091 ms, Command–Notify 200,367 ms, Notify–ilk hedef DL 5,815 ms ve UDP teslimi 232/232. Bunlar kısa deney ve protokol yeniden oynatma ölçümleridir. [Kampanya çıktıları](results/long-live.48JdVu)

İlk 10 s birleşik profil varsayılan esnek TDD ile simülasyon zamanı 4,140428564 s'de `NrSpectrumPhy::StartRxUlCtrl` içinde `Cannot RX UL CTRL while TX` hatasıyla durdu. Duvar süresi 6:27,49, azami RSS 183.164 KiB, kısmi çıktı yaklaşık 91 MiB. Tamponda kalmamış olaylar 34 uygulama ile 33 başlangıç ve başarı içeriyor. Kesilen koşudan tam oran veya karşılaştırma üretilmedi. İlk tekrar istenen deseni uygulamadı. Sarmalayıcının hedef dizesinde tek tırnaklar değişmez karakter olarak kaldı. İki kısmi PRB izi bire bir aynı ve her ikisi de aynı noktada durdu. Ayrı argv ile küçük yerel koşuda `DL|DL|DL|DL|UL|` geri okuması doğrulandı. [İlk koşu hata günlüğü](../../../docs/ARSIV.md) (yerel arşiv: `ns-3-dev/scratch/handover-digital-twin/results/long-live.48JdVu/10s-a3.runner.log`)

### Tamamlanan 10 saniyelik canlı A3 pilotu

- 50 UE bağlı ve 50 akış paket aldı. 523.950 PHY raporunun 499.001'i komşu hücreye ait. 499 IPC bariyeri başarılı. 190 uygulama, başlangıç ve bitiş bire bir eşleşti. Kayıtlı UE/gNB hata kanıtı sıfır.
- [2,10) s aralığında 16 ping-pong, 63 tamamlanmış en fazla 1 s hücre ziyareti ve bitişte 20 sağdan sansürlü ziyaret. 20 UE, 36 en yakın saha sınırı geçti. 592 geometrik LOS/NLOS değişimi gözlendi.
- Goodput 76,162 Mbit/s. Benzersiz paket gecikmesi medyanı 11,26 ms ve p95 164,26 ms. Toplam 103.090 paketin 25.456'sı bitişe kadar alınmadı. Bu sayaçta kuyruk ve uçuşta kalan paketler vardır. Hücre başına en yüksek tahsis oranı %73,44.
- Ölçüm yaşı medyanı 20 ms simülasyon zamanı. Monoton duvar saati medyanları gözlem aktarımı 0,189 ms, özellik hazırlama 9,843 ms, karar 0,900 ms ve kontrol aktarımı 0,058 ms. Karar–uygulama simülasyon farkı 0 ms ve UE başlangıcı–tamamlama medyanı 3,536 ms. A3 RF çıkarımı yapmaz.
- Dış koşucu 11:08,37, GNU time azami RSS 210.920 KiB, simülatör kendi tepe RSS kaydı 191.048 KiB, koşu dosyaları toplamı 226.711.915 bayt. Düz orantılı tahmin kol başına 30 s için 33:25 ve 0,63 GiB, 60 s için 1:06:50 ve 1,27 GiB, 120 s için 2:13:40 ve 2,53 GiB, 300 s için 5:34:11 ve 6,33 GiB. Dört 30 s ve dört 60 s kolu yaklaşık 6 saat 41 dakika ve 7,6 GiB. RF ve farklı trafik tepkilerinin maliyeti bu tahmini değiştirebilir.
- Pilot karar 8 için yeni laboratuvar girişimi, N2 başlamadan MongoDB'nin `/tmp` disk kotası hatasıyla kapandı. Önceden başarılı kontrollü N2 yeniden oynatmasının kanıtı ayrı korunuyor. [Pilot denetimi](results/long-live-fixed.3KPDnN/10s-a3/validated.json) · [MongoDB günlüğü](../../../docs/ARSIV.md) (yerel arşiv: `ns-3-dev/scratch/handover-digital-twin/results/long-live-fixed.3KPDnN/protocol-pilot/mongo.out`)
