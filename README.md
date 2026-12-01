# PhBot-Tools

phBot eklentileri ve **Zylodux Plugin Manager** (otomatik güncelleyici).

## Kullanıcılar için

1. `plugins/ZyloduxPluginManager.py` dosyasını indirip phBot'un `Plugins` klasörüne koyun.
2. phBot'u açın, **Zylodux Plugins** sekmesinden istediğiniz eklentileri kurun.
3. Kurulu eklentiler otomatik güncellenir (sekmedeki kutudan kapatılabilir).
   Güncellemeden sonra eklentileri yeniden yükleyin ya da phBot'u yeniden başlatın.

## Yeni eklenti / güncelleme yayınlamak

1. Eklentiyi `plugins/` klasörüne koyun. Dosyada `pVersion = '1.0.0'` satırı olmalı.
2. Güncellemede `pVersion` değerini artırın (ör. `1.0.0` → `1.0.1`).
3. İsterseniz `plugins.json` dosyasına görünen ad ve açıklama ekleyin.
4. Repo kökünde çalıştırın:

   ```
   python tools/build_manifest.py
   ```

5. Değişen dosyaları ve `manifest.json`'ı birlikte commit + push edin.

Güncelleyici dosyayı yalnızca `manifest.json`'daki SHA-256 ile eşleşirse kurar.
