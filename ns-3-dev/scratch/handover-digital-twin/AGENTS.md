# Handover Digital Twin çalışma kuralları

- ns-3 ve 5G-LENA çekirdek kaynaklarını koru. Senaryo kodunu bu dizinde geliştir.
- ns-3 kökünden `./ns3 build handover-digital-twin -j 2` kullan. Derlemede iki işi aşma. Simülasyonları sırayla yürüt.
- Her koşu için yeni bir çıktı dizini kullan. Önceki CSV ve grafiklerin üzerine yazma. Koşu sonuyla kesilen kayıtları tamamlanmış deney olarak raporlama.
- `measurements.csv` ham PHY raporlarını, `grid.csv` zaman ızgarasını, `rrc-measurements.csv` gNB’ye ulaşan kuantalanmış RRC raporlarını içerir. Eksik ölçümler ve taşınmış örnekler anlamını korumalı.
- Eşlenmiş deneylerde değiştirilen parametreyi, seed/run, trafik, süre ve hareket başlangıcını kaydet. Yapılandırma ve gözlenen sonuçlar için ayrı ifadeler kullan.
- Bulguları [VALIDATION.md](VALIDATION.md), geçici değerleri [SIMULATION_PARAMETERS.md](SIMULATION_PARAMETERS.md), karar gerekçelerini [DECISIONS.md](DECISIONS.md) ve açık işleri [PROGRESS.md](PROGRESS.md) içinde tut.
- Pilot işlerinde süreyi talep edilen kısa doğrulamayla sınırla. `evaluationStart` sınırını koşu ayarından oku, başlangıç olaylarını ve değerlendirme olaylarını ayrı raporla. Araştırma verisinin anahtarlarına koşu kimliğini ekle.
- Kesinti sonrası süreç durumunu ve mevcut koşu çıktılarını kontrol et. Son özeti olan koşuyu CSV doğrulayıcısından geçir, eksik veya başarısız koşu çıktısını koru ve gerekli tekrar için yeni bir dizin kullan.
- Görselleştirmede doğrulanmış CSV’leri salt okunur kullan. Oynatma, veri sözleşmesi ve harici denetim ayrı aşamalardır. Harici komut denemelerinde A3 referans koşusunu ayrı tut.
- Harici karar koşularında NoOp kullan, karar ve RRC olay kimliklerini sakla. Süre bitimindeki çözümlenmemiş komutu radyo hatası sayma. Anten koşularında port, polarizasyon, toplam güç, beamforming ve SRS ayarlarını deneyle birlikte kaydet.
- Veri kampanyasında ham CSV'yi koru. 30 s kapsama pilotunu eğitim ve test dışında tut. Aynı seed/run veya aynı hareket görüntüsünü farklı veri bölmelerine dağıtma. Modellemede özellik ve etiket zamanlarını ayrı doğrula.
- Canlı ikiz koşusunda yalnız yayımlanmış gözlem sınırını oku. Duvar zamanını simülasyon zamanından ayrı kaydet ve RF özelliklerini eğitim sözleşmesine karşı denetle.
- Uzun canlı koşuları tek sıra halinde yürüt. Aynı süre grubunda politika dışında TDD, rota ve trafik girdilerini eşle. Etkin TDD desenini gNB geri okumasından doğrula. Protokol yeniden oynatması için laboratuvar ve simülasyon saatlerini ortak kayıtta farklı alanlarda tut.
