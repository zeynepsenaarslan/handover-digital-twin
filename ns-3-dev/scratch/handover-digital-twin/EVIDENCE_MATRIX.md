# Kanıt matrisi

[Envanter](RESEARCH_INVENTORY.md) yöntem ve bileşenleri, [deney kataloğu](EXPERIMENT_CATALOG.md) parametreleri verir. D denetlenmiş ölçüm, P pilot kapsamı, K kaynak incelemesi. Ham koşu dizinlerindeki arguments.txt yapılandırmanın birincil kaydıdır.

| ID | Durum ve sayısal kanıt | Ham veri → analiz → çıktı |
|---|---|---|
| A1/B2 | D. 7 hücre/50 UE 10 s: 41/41 HO, %99,70 bitişte bayt teslimi. 1 s PHY 20/50/200 ms: 17.150/6.650/1.400 rapor; aynı 20 ms gridde yeni rapor %97,96/%38,78/%8,16. 21 hücre/50 UE 1 s: 51.450 ölçüm, 23/23 HO. | [Temel/pencere hamı](results/validation.yf51UN), [telemetri](results/telemetry.c8xMLJ), [doğrulayıcı](verify-output.py), [çizim](plot-validation.py), [pencere grafiği](results/validation.yf51UN/figures/measurement-windows.pdf). |
| A2 | D/P. 30 s bağımsız referans: 1.573.950 PHY, 70.000 karar ve 210.000 aday; 100/200/500 ms için 209.250/208.500/206.250 tam etiket, koşu içi eksik 0. 12 kısa koşuda 93.600 aday; her bölmede 28.200/25.200/16.200 geçerli etiket. | [Ham](results/ml-pilot.72VTb1/reference), [kapsam](results/ml-pilot.72VTb1/reference-data/coverage.json), [bölme](dataset/campaign.tsv), [veri üretimi](dataset/build.py), [grid denetimi](audit-decision-grid.py). |
| A3/B6 | D/P. 200 ms kısa test MAE/RMSE Persistence 6,713/9,147, RF 6,356/8,433 dB. Uzun holdout 6,871/9,367 → 6,401/8,442 dB. İşaret %86,56 → %87,83; top-1 %66,52 → %67,99. 150 aday RF p50/p95 4,33/4,57 ms. Kısa test +3 dB recall %42,0 → %22,9 ve precision %47,7 → %62,3. | [Tahmin ve model](results/ml-pilot.72VTb1/models), [holdout](results/ml-pilot.72VTb1/holdout-stage4/holdout.json), [train](dataset/train.py), [holdout kodu](dataset/evaluate_holdout.py), [eşik denetimi](research/channel_audit.py), [ufuk grafiği](results/ml-pilot.72VTb1/models/horizon-comparison.png). |
| A4/B7 | D/P. Yerleşik A3 eşleşmesi 1×1 20/20 ve 2×2 20/22; 0,35 s sonrası 8/8 ve 6/6. PRB varyantı 15/20 ve 12/22. | [Ham anten izleri](results/pilot-prep.0RSRSf), [replay özeti](../../../docs/ARSIV.md) (yerel arşiv: `ns-3-dev/scratch/handover-digital-twin/results/replay-stage1.4YfJIP`), [replay kodu](decision_engine/replay.py), [tablo](VALIDATION.md#11-aralık-2026--aşama-1-karar-oynatımı). |
| A5 | D/P. Kontrollü IMSI 2 için 360 ms karar, 365 ms uygulama, 367,035713 ms tamamlanma, sonraki bariyerde hücre 2, sonrasında 106 paket. 21 hücreli dört kısa kolda 39 IPC bariyeri ve 5.100 özellik satırı paritesi. 10 s canlı A3 499 bariyer ve 190/190 HO. | [Kontrollü ham](results/live-stage4.Dj8Q0M/controlled-final), [karşılaştırma](results/live-stage4.Dj8Q0M/comparison-final.json), [denetim](twin/audit.py), [10 s ham](results/long-live-fixed.3KPDnN/10s-a3), [komut zinciri](results/long-live-fixed.3KPDnN/control-path-decision-8.json). |
| A6 | P. 0,8 s A3/RF 21/21, PRB/RF+PRB 23/23 HO. Çiftlerin komutları aynı. Dört 30 s kol tamamlandı; aşağıdaki ayrı denetim otomatik özet sınırını gösterir. | [Kısa eşleme](../../../docs/ARSIV.md) (yerel arşiv: `ns-3-dev/scratch/handover-digital-twin/results/long-live.48JdVu/historical/paired-historical.json`), [grafik](results/long-live.48JdVu/historical/paired-historical.pdf), [30 s ham](results/long-live-fixed.3KPDnN), [analiz](research/long_audit.py), [eşleme kodu](research/paired_live.py). |
| B1 | D/P/K. Koşul yeniden çekilişinde 20 ms mutlak ΔRSRP p95 3,75 → 23,18 dB; >20 dB 0 → 172/2.688. Sabit LOS kanal eşiği 0/5/20 ms ile 20 ms p95 3,03/3,52/3,72 ve 200 ms p95 10,64/10,99/11,10 dB. | [Koşul hamı](results/validation.yf51UN), [Procedure A ham ve analiz](results/channel-science.llHDLk), [analiz](research/channel_audit.py), [yarı varyans tablosu](research/SCIENTIFIC_PLAN.md#kanal-tutarlılığı). |
| B3 | D/P. Native çalışma yolunda aday sırası eşit güçte 3,335 dB fark; 30→40 dBm artışında ham skor 11,249 dB. Closest ve bağımsız skor 7/21 hücrede 14/50, 23/50 UE’de ayrıştı. Durağan HO 13→15 ve 16→12; seed 2/3 küçük deneyde 6→5 ve 3→1. | [Güç/seçim hamı](results/association.GGpgW0), [çok seed hamı](results/channel-load.Ug6rBc), [seçim doğrulayıcı](verify-association.py), [RRC/PHY analizi](analyze-short-runs.py), [tablo](VALIDATION.md#durağan-handover). |
| B4 | D/P. 7 hücre/12 UE/2 s bina: 8.400 örnek, 3 geçiş. Ayrı 12 dB Matrix kontrolünde medyan −81,04/−93,04/−81,04 dBm. 24 UE düşük/orta/yüksek PRB %1,57/%25,79/%99,96; orta 10 MHz %58,19. 50 UE/20 MHz 30/12/7,5 ms ile %13,43/%52,94/%81,03. Dengesiz/birleşik hedef hücre 1/2 %90,60/%81,34 ve %97,80/%99,99. | [Bina/zayıflama ham](results/channel-load.Ug6rBc), [pilot ham ve son analiz](results/pilot-prep.0RSRSf/analysis-final.json), [bina CSV](validation-buildings.csv), [pilot analiz](analyze-pilot-prep.py), [yük tablosu](VALIDATION.md#sabit-20-mhz-ve-50-ue-ile-yük-kalibrasyonu). |
| B5 | D/P. 1×1/2×2/4×4/8×8 SINR medyanı 20,14/15,18/20,21/28,68 dB; RSS 243,2/245,7/265,3/532,6 MiB. 2×2–1×1 UE bazlı medyan farkı −0,79 dB, 23/50 iyileşti. | [1×1/2×2 ham](results/pilot-prep.0RSRSf), [4×4/8×8 ham](results/research-validation.mE4AUf), [analiz](analyze-pilot-prep.py), [tablo](VALIDATION.md#21-hücreli-eşlenmiş-anten-dizileri). |
| B8 | D/P. CSV komutu API→UE 2,035713 ms ve 148/150 UDP. Joining-timeout: gNB hatası ve ardından UE başarı izi, 39/150 UDP, hata sonrası teslim yok. Eksik peer 5/5 komutsuz bariyer. | [Açık çevrim hamı](results/research-validation.mE4AUf), [denetim](external-handover-pilot.py), [no-peer](results/live-stage4.Dj8Q0M/no-peer), [zaman tablosu](VALIDATION.md#açık-çevrim-harici-handover). |
| B9 | D/P. Başlangıç ve eski replay UDP 225/225 ve 232/232. Yeni replay karar 8, IMSI 45, 12→1, t=2,260 s; lab UE 1, 000008→000009, etkin PDU ve hedef GTP-U. UDP 230/230; N2 hazırlık 2,717 ms; Command→Notify 201,698 ms; Notify→hedef DL 10,537 ms. Eski PCAP’lerde SACK→Notify 53,289/72,635 µs. | [Yeni korelasyon](results/long-live-fixed.3KPDnN/protocol-replay-retry.json), [PCAP](../../../docs/ARSIV.md) (yerel arşiv: `ns-3-dev/scratch/handover-digital-twin/results/long-live-fixed.3KPDnN/protocol-replay-retry/n2-n3.pcap`), [UDP](../../../docs/ARSIV.md) (yerel arşiv: `ns-3-dev/scratch/handover-digital-twin/results/long-live-fixed.3KPDnN/protocol-replay-retry/udp-live.tsv`), [analiz](../../../packetrusher-lab/analyze.py), [protokol grafiği](results/long-live-fixed.3KPDnN/protocol-replay-retry.pdf). |
| C1–C3 | D/K. AppTest’te 7/21 hücre ve 39 kare; eski 10 s 167 kare. 30 s bağımsız referans yaklaşık 502 MiB ham → 27 MiB veri ürünü. | [Viewer](viewer), [Parquet kodu](dataset/build.py), [kayıt oynatıcı doğrulaması](VALIDATION.md#kayıt-oynatıcısı-ve-nedensel-grid-denetimi), [bilimsel plan](research/SCIENTIFIC_PLAN.md). |
| D1–D3 | D. İki esnek koşu 4,140428564 s’de kesildi. Sabit TDD 10 s 11:08,37, GNU time 210.920 KiB, 226.711.915 bayt. | [Esnek hata](../../../docs/ARSIV.md) (yerel arşiv: `ns-3-dev/scratch/handover-digital-twin/results/long-live.48JdVu/10s-a3.runner.log`), [başarılı kaynak kaydı](../../../docs/ARSIV.md) (yerel arşiv: `ns-3-dev/scratch/handover-digital-twin/results/long-live-fixed.3KPDnN/10s-a3.resources`), [TDD readback](results/long-live-fixed.3KPDnN/10s-a3/tdd-pattern.csv). |

## 30 saniyelik canlı pilot

[2,30) s değerlendirmesi. Dört kolda 80 geometrik saha değişimi ve sıfır kayıtlı UE/gNB HO hata kanıtı var. Teslim açığı 312.430 gönderim üzerinden ve bütün koşuya ait; kuyruk ve uçuş dahil.

| Kol | Başarılı HO | Ping-pong | ≤1 s ziyaret | Goodput Mbit/s | Paket p95 ms | Tepe hücre PRB | Bitişte teslim edilmemiş |
|---|---:|---:|---:|---:|---:|---:|---:|
| [A3](results/long-live-fixed.3KPDnN/30s-a3/validated.json) | 649 | 90 | 273 | 74,775 | 163,217 | %68,43 | 82.763 |
| [PRB](results/long-live-fixed.3KPDnN/30s-prb/validated.json) | 797 | 159 | 439 | 71,345 | 153,931 | %68,47 | 92.767 |
| [RF](results/long-live-fixed.3KPDnN/30s-rf/validated.json) | 649 | 90 | 273 | 74,775 | 163,217 | %68,43 | 82.763 |
| [RF+PRB](results/long-live-fixed.3KPDnN/30s-rf-prb/validated.json) | 782 | 156 | 422 | 71,244 | 153,304 | %68,61 | 93.062 |

Her ham grid.csv için measured_cell=1 satırlarını süzüp (time_ns,imsi) ve (x_m,y_m,vx_mps,vy_mps) sırasıyla karşılaştırdım. 74.950 anahtar aynı sıra ve kapsamda. A3–RF konum/hız dizgeleri aynı. A3’ye göre PRB 1.651, RF+PRB 1.696 satırda metin farkı gösterdi. Bileşen azami mutlak farkı 1,00005×10⁻⁹ m veya m/s. Sayısal sonuç, farklı fiziksel rota yorumunu desteklemiyor. Farkın üretim mekanizması ayrıca izlenmedi. Katı SHA kapısı başarısız kaldı ve 60 s başlamadı. [Kampanya günlüğü](../../../docs/ARSIV.md) (yerel arşiv: `ns-3-dev/scratch/handover-digital-twin/results/long-live-fixed.3KPDnN/campaign.log`)

Ham twin-commands.csv için (time_ns,imsi) → (source_cell,target_cell) sözlükleri, birleşimin her anahtarında karşılaştırıldı. A3–RF **0**, PRB–RF+PRB **896** farklı anahtar. Bir zaman kayması iki satır oluşturabilir; ilk ayrışmadan sonra ağ geri beslemesi ölçümleri de etkiler. Canlı RF toplu çıkarım medyan/p95 sırasıyla **5,305/7,872 ms** ve **5,253/7,969 ms**. Kol grafikleri ilgili koşu klasörlerinde performance.pdf. Dört kolun tek grafik dosyası henüz üretilmedi.

### Rota ve komut denetimini arşivden yeniden hesaplama

Proje dizininden çalıştırılır. Ham dosyalar salt okunur açılır.

```python
import csv
from itertools import zip_longest
from pathlib import Path

root = Path("results/long-live-fixed.3KPDnN")

def trace(arm, file):
    with (root / f"30s-{arm}" / file).open(newline="") as stream:
        yield from csv.DictReader(stream)

def route(arm):
    for row in trace(arm, "grid.csv"):
        if row["measured_cell"] == "1":
            yield (row["time_ns"], row["imsi"]), tuple(
                row[k] for k in ("x_m", "y_m", "vx_mps", "vy_mps"))

def commands(arm):
    return {(r["time_ns"], r["imsi"]): (r["source_cell"], r["target_cell"])
            for r in trace(arm, "twin-commands.csv")}

for arm in ("prb", "rf", "rf-prb"):
    count = differences = 0
    maximum = 0.0
    for base, other in zip_longest(route("a3"), route(arm)):
        assert base is not None and other is not None and base[0] == other[0]
        count += 1
        differences += base[1] != other[1]
        maximum = max(maximum, *(abs(float(a)-float(b)) for a,b in zip(base[1], other[1])))
    print(arm, count, differences, maximum)

for baseline, forecast in (("a3", "rf"), ("prb", "rf-prb")):
    base, other = commands(baseline), commands(forecast)
    print(baseline, forecast, sum(base.get(k) != other.get(k) for k in base.keys() | other.keys()))
```

30 s GNU time duvar süresi ve tepe RSS, A3 **32:32,07 / 319.492 KiB**, PRB **33:20,24 / 316.456 KiB**, RF **32:08,53 / 319.704 KiB**, RF+PRB **33:20,76 / 316.896 KiB**. Bunlar her kolun dış koşucu ölçümü. Ayrı profil olan offline 30 s referansın süre ve bellek sonuçlarıyla birleşik ortalama alınmaz. [Kaynak dosyaları](results/long-live-fixed.3KPDnN)

### Sunum grafikleri ve aynı gözlemde RF denetimi

Dört kollu sunum grafikleri, tam anahtar eşitliğiyle sayısal rota kontrolü ve RF bonusunun aynı gözlem üzerinde kaldırılması tamamlandı. [Ham veri ve kod zinciri](research/PRESENTATION_PILOT_ANALYSIS.md)
