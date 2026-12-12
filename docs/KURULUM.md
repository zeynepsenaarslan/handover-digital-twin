# Sürümler ve kurulum

- ns-3.48 yerel d2add90b452d600cfb4859baed8e9ea633519447, 5G-LENA v5.1 cedceadda17392c90587fb9400eb9b1f8c236713. İkisini ayrı çalışma ağacına al; NR ağacı contrib/nr konumunda. [ns-3](https://gitlab.com/nsnam/ns-3-dev) · [5G-LENA](https://gitlab.com/cttc-lena/nr)
- Bu depo içindeki ns-3-dev yalnız proje scratch katmanını taşır. Scratch altındaki proje dizinini ayrı, tam ns-3 ağacına kopyala. Tam deney için ./ns3 configure ve ./ns3 build handover-digital-twin -j 2 kullanılır. Bu paketleme sırasında derleme yapılmadı. Kaynak değişikliği taramasında tek izlenen ns-3 farkı [scratch görünürlük yaması](../patches/ns-3-scratch-ignore.patch); çalışma için isteğe bağlı. NR izlenen kaynak farkı yok.
- Python gereksinimleri [model](../ns-3-dev/scratch/handover-digital-twin/dataset/requirements.txt) ve [viewer](../ns-3-dev/scratch/handover-digital-twin/viewer/requirements.txt) dosyalarında. Eğitilmiş pickle yalnız güvenilir yerel arşivden aynı bağımlılık sürümleriyle açılmalı.
- Protokol bağımlılıkları [sürümlü laboratuvar kaydında](../packetrusher-lab/README.md). Üçüncü taraf ikilileri ve özel laboratuvar şablonları arşivde tutulur.
- C++ dosyalarının SPDX başlıkları ve ns-3 [lisans metni](../LICENSE.ns-3) korunur. Haricî ürünlerin dağıtımı upstream lisanslarına bağlıdır. Projenin tüm yeni Python ve dokümantasyonuna toplu bir yayın lisansı varsayılmadı.
