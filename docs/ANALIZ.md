# Performans ve Streamlit

[Oynatıcı](../ns-3-dev/scratch/handover-digital-twin/viewer/app.py) read_run ile arşiv CSV’lerini açar. replay.py, gerçek zaman damgasına göre topoloji, UE, LOS, PRB ve handover katmanlarını üretir. Hedef girdi HDT_RESULTS_ROOT altında tamamlanmış dizinler. 7/21 hücre ve eksik veri davranışı AppTest ile sınandı. Akış geçmişten oynatılır. Tarayıcı performansı veri hacmine bağlıdır.

[Akademik çizim](../ns-3-dev/scratch/handover-digital-twin/research/plot_presentation_pilot.py) inspect ile ham teslim baytlarından goodput, olay çiftlerinden ping-pong ve kısa ziyaret, paket zamanlarından p95 çıkarır. Dört kolun grafik ve 300 DPI sonuçları [analizde](../ns-3-dev/scratch/handover-digital-twin/research/PRESENTATION_PILOT_ANALYSIS.md). Güven aralığı için bağımsız bloklar ve tam kesinti ölçümü açık. [Oynatma komutu](../DEMO.md)
