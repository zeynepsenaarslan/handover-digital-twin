# Sunum demosu

Komutlar Linux içindir. PROJE değişkeni özgün tam proje ve deney arşivi, YAYIN bağımsız inceleme kopyası, PY ise gereken paketleri içeren Python yorumlayıcısı. Var olan doğrulama çalışmaları esas alındı. Bu paketleme sırasında yeni radyo koşusu başlatılmadı.

```bash
export PROJE="$HOME/projects/handover-digital-twin"
export YAYIN="$PWD"   # Önce bu yayın reposunun köküne geç
export PY=python3     # Gerekirse doğrulanmış sanal ortam yorumlayıcısına ayarla
export HDT="$PROJE/ns-3-dev/scratch/handover-digital-twin"
```

## Streamlit ve kayıt seçimi

Yayın kökünde. Streamlit, pandas, Plotly ve özgün CSV arşivi gerekir. Arayüz tarayıcıda deney, IMSI ve zaman seçimi sunar. combined-low-background ve antenna-2x2, doğrulanan örnek kayıtlardır.

```bash
HDT_RESULTS_ROOT="$HDT/results" "$PY" -m streamlit run \
  "$YAYIN/ns-3-dev/scratch/handover-digital-twin/viewer/app.py" --server.address 127.0.0.1
```

## Eğitilmiş RF ile tahmin

Özgün proje veya yayın kökünden. Eğitimdeki sklearn/NumPy/PyArrow sürümleri ve güvenilir yerel model gerekir. Mevcut holdout değerlendirme yolunu çalıştırır, modeli yeniden eğitmez. Yeni dizinde holdout.json ve 200 ms hata/sıralama ölçümleri oluşur. İlk gösterimde hazır rapor daha hızlı açılır.

```bash
rf_demo=$(mktemp -d)
"$PY" "$HDT/dataset/evaluate_holdout.py" "$HDT/results/ml-pilot.72VTb1/reference-data" \
  "$HDT/results/ml-pilot.72VTb1/models" "$rf_demo/eval"
cat "$rf_demo/eval/holdout.json"
```

## Kısa ns-3 deneyi

Özgün veya bağımsız tam ns-3 ağacının kökünde. Optimize edilmiş handover-digital-twin hedefinin hazır olması gerekir. Mevcut ölçüm-penceresi doğrulamasının 1 s / 20 ms yolu. Yeni dizinde PHY/grid, handover ve trafik özeti beklenir.

```bash
cd "$PROJE/ns-3-dev"
run_demo=$(mktemp -d)
./ns3 run --no-build "handover-digital-twin --duration=1 --measurementMs=20 --output=$run_demo/phy"
"$PY" scratch/handover-digital-twin/verify-output.py "$run_demo/phy"
```

## Protokol ve Wireshark

Yerel PCAP gerekir. Aşağıdaki açma komutu Wireshark kurulu bir masaüstü içindir. Arşivdeki analiz, lab tshark ile daha önce yapıldı. Ekran filtreleri ngap ve gtp; HandoverRequired, Request, Acknowledge, Command, Notify sıralaması ve GTP-U’nun hedef IP yoluna geçişi incelenir.

```bash
wireshark "$PROJE/packetrusher-lab/runs/twin-replay/n2-n3.pcap"
```

## Hazır grafikler

Yayın kökünde. Süre ölçümü yapmadan beyaz arka planlı sunum grafikleri görüntülenebilir. xdg-open Linux masaüstü yardımcısıdır.

```bash
fig="$YAYIN/ns-3-dev/scratch/handover-digital-twin/results/presentation-analysis.Nv541P"
xdg-open "$fig/slayt-02-rsrp.svg"
xdg-open "$fig/politikalar-hizmet.png"
```
