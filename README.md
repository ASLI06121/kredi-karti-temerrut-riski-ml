# 💳 Kredi Kartı Riski: Temerrüt (PD) ve Temerrüt Halinde Kayıp (LGD)
### Sentetik veriyle uçtan uca sınıflandırma ve regresyon (Basel: Beklenen Kayıp = PD × LGD × EAD)

> ⚠️ **Bu projedeki tüm veriler SENTETİKTİR (simülasyon).** Veriler `veri_uretici.py` ile sabit seed (42) kullanılarak üretilmiştir. Hiçbir bankanın, müşterinin ya da KKB/Findeks kaydının verisi değildir. Değişkenler arası ilişkiler; yüksek limit kullanımı, tekrarlayan gecikme, düşük kredi notu, mevduata mahsup, maaş haczi ve faiz ortamı gibi kredi riski mekanizmalarını *taklit eder*. Katsayılar ve makro değerler kalibre edilmemiştir.

| Görev | Veri | Hedef | Basel karşılığı | Satır |
|---|---|---|---|---|
| **Sınıflandırma** | `kredi_karti_temerrut_siniflandirma.csv` | `odeme_durumu_12ay`: Düzenli / Gecikmeli / Temerrüt | PD | 8.000 müşteri |
| **Regresyon** | `kredi_karti_lgd_tahmin.csv` | `kayip_orani_pct`: tahsil edilemeyen bakiye oranı (%). Grup: bölge, zaman: 2020–2025 | LGD | 5.000 temerrüt dosyası |

---

## 📁 Dosyalar
```
├── README.md
├── veri_uretici.py                                       ← sentetik veri üretici (seed'li, yorumlu)
├── zorluk_testi.py                                       ← verinin zorluk seviyesini doğrulayan hızlı test
├── veri/
│   ├── kredi_karti_temerrut_siniflandirma.csv
│   ├── kredi_karti_lgd_tahmin.csv
│   └── zorluk_testi_sonuc.txt
├── VERI_KARTI_kredi_karti_temerrut_siniflandirma.md      ← Kaggle veri kartı
├── VERI_KARTI_kredi_karti_lgd_tahmin.md                  ← Kaggle veri kartı
├── notebooks/
│   ├── 01_kredi_temerrut_siniflandirma.ipynb
│   └── 02_kredi_lgd_regresyon.ipynb
└── ornek_ciktilar/KAGGLE/                                ← Kaggle tam çalıştırma çıktıları
    ├── ciktilar_siniflandirma.zip
    └── ciktilar_regresyon.zip
```
Notebook'lar çalışınca tüm tablo ve grafikleri, `summary.json`, `00_MANIFEST.md` ve rapor için hazır `REPORT_PROMPT.md` dosyasını tek bir ZIP'te toplar. Eğitilmiş model ZIP'in dışına kaydedilir.

---

## 🚀 Kaggle'da çalıştırma
1. **Datasets → New Dataset:** iki CSV'yi yükle. Açıklama kısmına veri kartlarının içeriğini yapıştır, lisans olarak CC BY 4.0 seç.
2. Veri setinin sayfasında **Code → Create a notebook**, ardından **File → Import Notebook** ile notebook'u yükle.
3. **Save Version → Save & Run All (Commit)**. Kaggle aynı anda tek arka plan çalıştırmasına izin verdiği için notebook'ları sırayla çalıştır.
4. Versiyon sayfasında **Output** sekmesinden `ciktilar_*.zip` dosyasını **⬇** simgesiyle indir.

---

## 🔁 Tekrar üretilebilirlik
```bash
python veri_uretici.py --seed 42 --out veri/
python zorluk_testi.py veri
```

---

## 📊 Sonuçlar
### Zorluk doğrulaması (`zorluk_testi.py`, veri üretiminden hemen sonra, 5 katlı CV)
| Görev | Doğrusal model | RandomForest | HistGradientBoosting |
|---|---|---|---|
| Sınıflandırma (F1-macro) | LogReg 0,703 | 0,751 | 0,767 |
| Regresyon (R²) | Ridge 0,212 (± 0,777) | 0,790 | 0,823 |

Ridge'in düşük ve çok oynak skoru bilinçli bir öğrenme noktasıdır. Mevduatın etkisi borca **oranıyla** ortaya çıkar, aykırı değerler de doğrusal modeli savurur. Notebook'taki tartışma sorularında ele alınır.

### Kaggle tam çalıştırma
Ortam: Kaggle, Python 3.13, scikit-learn 1.6.1, XGBoost + LightGBM + CatBoost dahil, `FAST_MODE=False`, 5 katlı CV. Bütün sayılar `ornek_ciktilar/KAGGLE/` içindeki `summary.json` ve CSV'lerden alınmıştır.

#### Sınıflandırma: 12 aylık ödeme durumu / PD (18 model)
**Nihai model: CatBoost (ayarlı)**. CV F1-macro 0,787; seçim CV skoruna göre yapıldı.

| Test ölçütü | Değer |
|---|---|
| **F1-macro** / F1-weighted | **0,761** / 0,842 |
| Accuracy / Balanced accuracy | 0,846 / 0,739 |
| Cohen κ / ağırlıklı κ (quadratic) / MCC | 0,652 / 0,825 / 0,654 |
| ROC-AUC (OvR macro) / Log loss | 0,942 / 0,346 |

| Sınıf | Precision | Recall | F1 |
|---|---|---|---|
| Düzenli | 0,900 | 0,947 | 0,923 |
| Gecikmeli | 0,607 | 0,543 | 0,573 |
| Temerrüt | 0,859 | 0,727 | 0,788 |

- **CV sıralaması (F1-macro):** XGBoost 0,780 › CatBoost 0,779 › GradientBoosting 0,774 › LightGBM 0,774 › HistGB 0,770 › … › LogisticRegression 0,703 › … › Dummy 0,275. Ayardan sonra CatBoost 0,787'ye çıktı ve öne geçti.
- **Friedman testi:** χ² = 82,7, p ≈ 1,3·10⁻¹⁰.
- **En önemli değişkenler (permütasyon):** limit kullanım oranı, KKB kredi notu, nakit avans, sürekli asgari ödeme, diğer kredi taksitleri.
- **Hata yapısı:** Düzenli ↔ Temerrüt karışıklığı **hiç yok**. Hataların tamamı komşu sınıflar arasında. En zor sınıf "Gecikmeli": iki tarafa da kayıyor.

#### Regresyon: kayıp oranı / LGD (19 model)
**Nihai model: CatBoost (ayarlı)**. CV R² 0,832.

| Test ölçütü | Değer |
|---|---|
| **R²** / düzeltilmiş R² | **0,844** / 0,839 |
| MAE / RMSE / MedAE | 7,7 / 10,2 / 6,0 yüzde puan |
| MAPE / sMAPE | %47,3 / %22,4 |

- **CV sıralaması (R²):** CatBoost 0,828 › XGBoost 0,823 › GradientBoosting 0,819 › HistGB 0,818 › LightGBM 0,817 › RandomForest 0,777 › … › Ridge 0,591 › … › Dummy −0,001.
- **En önemli değişkenler:** mevduat bakiyesi (mahsup), temerrüt bakiyesi (EAD), tahsilat kanalı, maaş müşterisi, ev sahipliği.
- **MAPE (%47) neden sMAPE'nin (%22) iki katı?** LGD'si %1'e yakın hesaplarda küçük bir mutlak hata dev bir yüzde hataya dönüşüyor. LGD gibi sıfıra yakın değer alan hedeflerde MAPE yanıltıcıdır.
- Kaggle'daki eğitim kümesinde Ridge 0,59'a çıktı. Zorluk testindeki 0,21 ± 0,78 tek bir aykırı değer katından kaynaklanıyordu. Bu da sonucun veri bölmesine ne kadar duyarlı olduğunu gösteriyor.

**Doğrulama stratejisi deneyi (HistGB, R²):**

| Strateji | R² |
|---|---|
| Rastgele KFold (shuffle=True) | 0,818 |
| KFold (shuffle=False, zaman blokları) | 0,787 |
| **GroupKFold** (görülmemiş bölge) | **0,789** |
| **TimeSeriesSplit** (geçmişle eğit, gelecekte test et) | **0,757** |

> **Ana bulgu:** Model, eğitimde görmediği **yüksek faiz dönemine** (2024–2025) genellemede en çok zorlanıyor (0,818 → 0,757). Bankacılıkta bu, **downturn LGD** kavramının neden önemli olduğunu gösteriyor: kriz dönemlerinin kayıp davranışı sakin dönemlerden öğrenilemez.

---

## 🧭 Notebook içeriği
1. **CONFIG** · 2. `/kaggle/input` altında CSV'yi otomatik bulma
3. **EDA:** değişken özeti, eksik değerler, dağılımlar, hedef dağılımı, Spearman korelasyonu, Cramér's V ve η², etkileşim ısı haritası, zaman ve bölge yapısı
4. **Ön işleme:** `Pipeline` + `ColumnTransformer` ve sızıntı deneyi
5. **Bölme stratejileri:** hold-out, stratified, KFold, Repeated KFold, ShuffleSplit, 10 seed etkisi, test oranı etkisi. Regresyonda ayrıca `shuffle=False`, **GroupKFold (bölge)** ve **TimeSeriesSplit** (faiz döngüsü)
6. **15+ model** (Dummy, lojistik/doğrusal modeller, NB/LDA/QDA, KNN, DT, RF, ET, AdaBoost, GB, HistGB, SVM/SVR, MLP, XGBoost, LightGBM, CatBoost)
7. **Friedman** ve **eşleştirilmiş t-testi** (Nadeau–Bengio düzeltmeli)
8. Aşırı öğrenme kontrolü · 9. Hiperparametre ayarı (validation curve, GridSearchCV, RandomizedSearchCV)
10. **Nihai model CV skoruna göre seçilir.** Tüm ölçütler, ROC/PR, artık analizi, öğrenme eğrisi
11. Permütasyon önemi, hata analizi (il/bölge, yıl, tahsilat kanalı, çalışma durumu)
12. ZIP paketleme · 13. Tartışma soruları (skor kartları, reject inference, beklenen kayıp hesabı, downturn LGD, adil kredi)

## 📜 Lisans
Veri: **CC BY 4.0** · Kod: **MIT**
