# Türkiye Kredi Kartı Temerrüt Dosyaları: Kayıp Oranı / LGD (Sentetik Veri)

> ⚠️ **BU VERİ SETİ SENTETİKTİR (SİMÜLASYON).** Tüm satırlar `veri_uretici.py` tarafından sabit seed (42) ile üretilmiştir. Hiçbir bankanın tahsilat dosyası **değildir**. Makro değerler (faiz, işsizlik) senaryo amaçlıdır ve resmî istatistik değildir.

## 1. Problem tanımı
**LGD (Loss Given Default)**, temerrüde düşen bir hesapta tahsil edilemeyen bakiyenin oranıdır. Basel çerçevesinde **Beklenen Kayıp = PD × LGD × EAD**. Bu veri setinde görev, temerrüt anında bilinen bilgilerle kayıp oranını tahmin etmektir.

- **Görev:** Regresyon
- **Hedef:** `kayip_orani_pct` (0,5–100 aralığında, %)
- **Grup yapısı:** `bolge` (7 coğrafi bölge). GroupKFold ile "yeni bölgeye genelleme" test edilebilir.
- **Zaman boyutu:** `temerrut_tarihi` (2020–2025). Dosya tarihe göre sıralıdır. Yüksek faiz dönemi (2024–2025) kayıp oranını artırır; TimeSeriesSplit bu kaymayı gösterir.
- **Önerilen birincil ölçüt:** R² (yardımcı: MAE, puan cinsinden)

## 2. Veri nasıl üretildi?
Gizli bir skor (z) hesaplandı ve lojistik fonksiyonla 0–100 aralığına çevrildi: `LGD = 100 / (1 + e^(−z))`.

| Bileşen | Mekanizma |
|---|---|
| Mevduata mahsup | **Oran etkisi:** mevduat / bakiye arttıkça kayıp düşer. **Eşik:** oran ≥ 0,8 ise kayıp çok düşük |
| Maaş müşterisi, ev sahipliği | Tahsilatı kolaylaştırır |
| Bakiye büyüklüğü (EAD) | Büyük bakiyede tahsilat zorlaşır (log etkisi) |
| Gecikme gün sayısı | Uzayan gecikme kaybı artırır |
| Makro ortam | Politika faizi ve bölge işsizliği yükseldikçe kayıp artar |
| Tahsilat kanalı | Varlık yönetim şirketine satış = yüksek kayıp (iskontolu satış) |
| **Etkileşimler** | Kamu çalışanı × maaş müşterisi (maaş haczi kolay); serbest meslek × yüksek faiz; ev sahibi × icra yolu |
| Gürültü | z üzerinde N(0; 0,45) |

Hedef hesaplandıktan **sonra** aykırı değerler (9.999 gün gecikme, milyonlarca TL gelir gibi) ve rastgele eksik değerler eklendi.

**Veri sızıntısı yok:** Tahsil edilen tutar, yapılandırma kabulü, icra sonucu gibi temerrüt sonrası bilgiler bilerek konmamıştır.

## 3. Boyut
**5.000 satır × 17 sütun** (1 ID + 1 tarih + 14 özellik + 1 hedef)

## 4. Değişken sözlüğü
| Sütun | Tür | Açıklama | Birim / Değerler | Eksik |
|---|---|---|---|---|
| `dosya_no` | ID | Temerrüt dosyası (modelde **kullanılmamalı**) | TD-xxxxxx | – |
| `temerrut_tarihi` | Tarih | Temerrüt tarihi | 2020–2025 | – |
| `bolge` | Kategorik (grup) | Coğrafi bölge | 7 bölge | – |
| `politika_faizi_pct` | Sayısal | Temerrüt yılındaki politika faizi (senaryo) | % | – |
| `bolge_issizlik_orani_pct` | Sayısal | Bölge işsizlik oranı (senaryo) | % | – |
| `yas` | Sayısal | Yaş (aykırı değerler var) | yıl | %2,0 |
| `calisma_durumu` | Kategorik | Çalışma durumu | 5 kategori | – |
| `aylik_gelir_tl` | Sayısal | Aylık gelir (aykırı değerler var) | TL | %4,0 |
| `temerrut_bakiyesi_tl` | Sayısal | Temerrüt anındaki bakiye (EAD) | TL | – |
| `maas_musterisi` | Kategorik | Maaşını bu bankadan alıyor mu | Evet / Hayır | – |
| `mevduat_bakiyesi_tl` | Sayısal | Bankadaki mevduat (mahsup edilebilir) | TL | %3,0 |
| `ev_sahibi` | Kategorik | Ev sahibi mi | Evet / Hayır | %2,5 |
| `diger_bankalarda_takip` | Kategorik | Başka bankalarda da yasal takipte mi | Var / Yok | %5,0 |
| `gecikme_gun_sayisi` | Sayısal | Temerrütteki gecikme gün sayısı (aykırı değerler var) | gün (90+) | – |
| `onceki_yapilandirma` | Kategorik | Daha önce yapılandırma yapılmış mı | Var / Yok | – |
| `tahsilat_kanali` | Kategorik | Temerrüt anında atanan tahsilat kanalı | Banka içi tahsilat / Avukat-icra / Varlık yönetim şirketine satış | – |
| **`kayip_orani_pct`** | **Hedef** | Tahsil edilemeyen bakiye oranı (LGD) | % | – |

## 5. Hedef dağılımı
| İstatistik | Değer (%) |
|---|---|
| Ortalama | 60,8 |
| Standart sapma | 25,2 |
| Min / Q1 / Medyan / Q3 / Max | 0,5 / 45,5 / 66,0 / 81,0 / 99,6 |

Dağılım sola çarpıktır ve 0'a yakın küçük bir tepe içerir (mevduata mahsup edilen hesaplar). Bölge başına 283 ile 1.546 arasında dosya vardır.

## 6. Zorluk (üretim sonrası doğrulama, 5 katlı karışık KFold, R²)
| Model | R² |
|---|---|
| Ridge | 0,212 ± 0,777 |
| RandomForest | 0,790 ± 0,025 |
| HistGradientBoosting | 0,823 ± 0,018 |

Ridge'in çok düşük ortalaması ve çok büyük standart sapması bilinçli bir öğrenme noktasıdır. Mevduatın etkisi tek başına değil borca **oranıyla** ortaya çıkar. Ayrıca bir test katına düşen aykırı değerler doğrusal modeli savurur.

## 7. Bu değişkenler gerçekte nereden toplanabilir?
- **Bankanın tahsilat ve kart sistemi:** bakiye, gecikme günü, tahsilat kanalı, yapılandırma geçmişi
- **Mevduat ve maaş sistemi:** mevduat bakiyesi, maaş müşterisi bilgisi
- **KKB:** diğer bankalardaki yasal takip bilgisi
- **TCMB ve TÜİK:** politika faizi, bölgesel işsizlik

## 8. Lisans önerisi
Veri için **CC BY 4.0**, kod için **MIT**.

## 9. Tekrar üretme
```bash
python veri_uretici.py --seed 42 --out .
```
