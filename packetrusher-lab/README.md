# İzole çekirdek ağ laboratuvarı

PacketRusher v2.0.0 ve Open5GS 2.8.0~resolute6, Ubuntu 26.04.1, userspace GTP, iki sanal gNB ve bir UE. lab-final.py içindeki experiment özel ad alanları ve kayıt/PDU/UDP deneyini kurar. twin_bridge.py içindeki read_command simülasyon kaynak/hedef rollerini laboratuvar gNB’lerine eşler. analyze.py NGAP kilometre taşları ve GTP-U yol değişimini PCAP üzerinden zaman farklarıyla ölçer. Gerçek simülasyon komutunun taşıdığı IMSI/karar saati ayrı provenanstır.

Eski temel ve ikiz tekrarında 225/225 ve 232/232 UDP. Yeni rol eşlemeli tekrarda 230/230 ve hedef N3 yolu gözlendi. Kaydedilmiş komut açık çevrimde uygulanır. Gerçek radyo, canlı geri besleme ve Xn deneyi doğrulanmadı. Çalışan kurulumda PacketRusher ikilisi, Open5GS/MongoDB rootfs ve Python bağımlılıkları harici. Yapılandırma ve abonelik kimlikleri özel yerel laboratuvardan sağlanır. [PCAP inceleme](../DEMO.md) · [Arşiv](../docs/ARSIV.md)
