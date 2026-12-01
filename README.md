# ⬢ Zylodux PhBot Tools

phBot için geliştirilen Zylodux eklenti paketi. Tek panelden kurulum, otomatik güncelleme
ve sürekli genişleyen özelliklerle botunuzu daha az uğraşla daha verimli kullanın.

> 🚧 Proje aktif olarak geliştiriliyor. Yeni eklentiler ve özellikler düzenli olarak eklenecek.

---

## 📦 Zylodux Plugin Manager

Bütün Zylodux eklentilerini tek bir yerden yöneten ana araç.

- **Tek panel:** Tüm eklentileri tek tıkla kur, tek tıkla güncelle
- **Otomatik güncelleme:** Yeni sürüm çıkınca kendisi günceller
- **Oyun içi bildirim:** Güncelleme geldiğinde oyunda haber verir
- **Güvenli:** Sadece resmi Zylodux reposundan, doğrulanmış dosyaları kurar

---

## 🚀 Kurulum

### 1. Dosyayı indirin
[Releases](https://github.com/Zylodux/PhBot-Tools/releases) sayfasına gidin, en son sürümün altındaki
**ZyloduxPluginManager.py** dosyasını indirin.

### 2. Plugins klasörüne koyun
phBot'un kurulu olduğu klasörü açın. İçinde **`Plugins`** adında bir klasör var.
İndirdiğiniz dosyayı bu klasörün içine kopyalayın.

```
phBot/
└── Plugins/
    └── ZyloduxPluginManager.py   ← buraya
```

> `Plugins` klasörü yoksa phBot klasörünün içinde bu isimle siz oluşturun.

### 3. phBot'u açın
phBot açıkken kurduysanız kapatıp yeniden açın. Açılınca log ekranında şu satırı görmelisiniz:

```
[ZyloduxPluginManager] v1.0.0 loaded - Made By Zylodux
```

### 4. Eklentileri kurun
phBot'ta **Plugins** bölümüne girin ve **Zylodux Plugins** sekmesini açın.

- Liste otomatik olarak yüklenir. Yüklenmediyse **↻ Check for updates** butonuna basın.
- Kurmak istediğiniz eklentiyi listeden seçin, **Install / Update** butonuna basın.
- Kurulu eklentilerin hepsini güncellemek için **Update all** butonunu kullanın.

### 5. Değişiklikleri uygulayın
Yeni kurulan ya da güncellenen eklentilerin çalışması için phBot'ta eklentileri yeniden yükleyin
veya phBot'u yeniden başlatın.

### Liste işaretleri

| İşaret | Anlamı |
|:---:|---|
| ★ | Çekirdek eklenti |
| ● | Kurulu ve güncel |
| ↑ | Güncelleme var |
| ○ | Kurulu değil |
| ◆ | Sizdeki sürüm yayınlanandan yeni |

### Otomatik güncelleme
Panelde **Automatic updates** kutusu varsayılan olarak açıktır. Araç phBot açılınca ve sonrasında
10 dakikada bir kontrol eder, kurulu eklentileri kendisi günceller ve oyun içinde bildirim gösterir.
Kurulu olmayan eklentileri kendiliğinden kurmaz. Kapatmak için kutudaki işareti kaldırmanız yeterli.

### Sorun giderme
- **Sekme görünmüyor:** Dosyanın doğrudan `Plugins` klasöründe olduğundan ve adının
  `ZyloduxPluginManager.py` olduğundan emin olun (sonunda `.txt` ya da `(1)` olmamalı).
- **"Sync failed" yazıyor:** İnternet bağlantınızı kontrol edin. Güvenlik duvarı ya da antivirüs
  phBot'un GitHub'a bağlanmasını engelliyor olabilir.
- **Güncellendi ama değişmedi:** Eklentileri yeniden yükleyin ya da phBot'u yeniden başlatın.

---

## 🗺️ Yol Haritası

### 📲 Telegram Entegrasyonu
- Bot durumunu telefondan takip etme
- Karakter öldü, bağlantı koptu, envanter doldu gibi anlık bildirimler
- Tek ayar, tüm Zylodux eklentileri için ortak kullanım

### 💬 Discord Entegrasyonu
- Discord kanalına bot bildirimleri
- Topluluk sunucusu: destek, duyurular ve öneriler

### 🧙 Karakter Config Şablonları
- Wizard, Warrior ve diğer build'ler için hazır ayar şablonları
- Yeni karaktere tek tıkla uygulama
- Otomatik yedekleme ve geri alma

### ⚙️ Otomatik Özellikler
- Rutin oyun içi işler için otomasyon eklentileri
- Karakter bazlı eklenti yönetimi
- Daha fazla kullanışlı phBot aracı

Önerileriniz varsa Discord üzerinden iletebilirsiniz.

---

## 🛠️ Geliştiriciler için

### Yeni eklenti / güncelleme yayınlamak

1. Eklentiyi `plugins/` klasörüne koyun. Dosyada `pVersion = '1.0.0'` satırı olmalı.
2. Güncellemede `pVersion` değerini artırın (ör. `1.0.0` → `1.0.1`).
3. İsterseniz `plugins.json` dosyasına görünen ad ve açıklama ekleyin.
4. Repo kökünde çalıştırın:

   ```
   python tools/build_manifest.py
   ```

5. Değişen dosyaları ve `manifest.json`'ı birlikte commit + push edin.

Plugin Manager bir dosyayı yalnızca `manifest.json`'daki SHA-256 ile eşleşirse kurar.

---

## 📞 İletişim

- Discord: **zylodux**
- GitHub: [Zylodux](https://github.com/Zylodux)

<p align="center"><b>Made By Zylodux</b></p>
