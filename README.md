# Handover Digital Twin

ns-3.48 / 5G-LENA v5.1 üzerinde 5G NR handover araştırma prototipi. Aynı ölçüm sözleşmesi çevrimdışı veri üretiminde ve canlı Python ikizinde kullanılır. Ana kestirim hedefi sabit kaynak–aday çifti için 200 ms sonraki RSRP farkıdır. Ayrı laboratuvar kayıtlı kararları PacketRusher/Open5GS üzerinde yeniden uygular.

```mermaid
flowchart LR
  C[Senaryo ve topoloji] --> NR[UMi, anten, hareket, trafik ve NR]
  NR --> M[PHY, PRB, RRC ve paket izleri]
  M --> D[Nedensel veri seti]
  D --> RF[Random Forest]
  M --> T[Python ikiz durumu]
  RF --> T
  T --> P[A3 / PRB / RF / RF+PRB]
  P -->|Canlı Unix soketi| NR
  P -->|Kayıtlı komut ve açık çevrim tekrar| L[PacketRusher / Open5GS]
  NR -->|Sonraki serving gözlemi| T
  M --> V[Analiz ve Streamlit]
  L -->|NGAP, GTP-U ve UDP kanıtı| V
```

| Bileşen | Kaynak | Teknik açıklama |
|---|---|---|
| Senaryo, topoloji, anten, hareket | [main](ns-3-dev/scratch/handover-digital-twin/handover-digital-twin.cc), [topoloji](ns-3-dev/scratch/handover-digital-twin/topology.cc) | [Simülasyon](docs/SIMULASYON.md) |
| Kanal, başlangıç ilişkisi, trafik | [kanal](ns-3-dev/scratch/handover-digital-twin/radio-environment.cc), [ilişki](ns-3-dev/scratch/handover-digital-twin/initial-selection.cc), [trafik](ns-3-dev/scratch/handover-digital-twin/traffic.cc) | [Simülasyon](docs/SIMULASYON.md) |
| PHY/RRC, PRB, QoS | [telemetri](ns-3-dev/scratch/handover-digital-twin/telemetry.cc), [kalite](ns-3-dev/scratch/handover-digital-twin/quality-metrics.cc) | [Denklem haritası](EQUATION_CODE_MAP.md) |
| Veri ve RF | [üretim](ns-3-dev/scratch/handover-digital-twin/dataset/build.py), [eğitim](ns-3-dev/scratch/handover-digital-twin/dataset/train.py) | [Veri ve model](docs/VERI_MODEL.md) |
| Politika ve canlı ikiz | [politika](ns-3-dev/scratch/handover-digital-twin/decision_engine/policy.py), [ikiz](ns-3-dev/scratch/handover-digital-twin/twin/state.py), [uygulama](ns-3-dev/scratch/handover-digital-twin/external-handover.cc) | [Canlı kontrol](docs/IKIZ.md) |
| Laboratuvar | [senaryo](packetrusher-lab/lab-final.py), [PCAP analizi](packetrusher-lab/analyze.py) | [Protokol](packetrusher-lab/README.md) |
| Performans ve arayüz | [analiz](ns-3-dev/scratch/handover-digital-twin/research), [Streamlit](ns-3-dev/scratch/handover-digital-twin/viewer/app.py) | [Analiz ve görselleştirme](docs/ANALIZ.md) |

10 saniyelik canlı pilotta 190/190 HO tamamlandı. Dört 30 saniyelik kol ölçüldü. A3/RF 649’ar tamamlanma ve aynı komut dizisini verdi, PRB ve RF+PRB 797/782 tamamlanma verdi. Bağımsız 30 s kestirim denetiminde 200 ms MAE 6,871→6,401 dB. Yeni laboratuvar tekrarında 230/230 UDP teslim edildi. Bunlar tek deney profili veya sınırlı pilot sonuçlarıdır. 60 saniye kampanyası ve canlı çekirdek geri beslemesi açık.

[Kurulum](docs/KURULUM.md) · [Demo](DEMO.md) · [Sunum rehberi](SUNUM_REHBERI.md) · [Deney arşivi](docs/ARSIV.md) · [Araştırma envanteri](ns-3-dev/scratch/handover-digital-twin/RESEARCH_INVENTORY.md) · [Kanıt matrisi](ns-3-dev/scratch/handover-digital-twin/EVIDENCE_MATRIX.md)
