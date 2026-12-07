# Türkiye Kredi Kartı Müşterileri: 12 Aylık Ödeme Durumu (Sentetik Veri)

> ⚠️ **BU VERİ SETİ SENTETİKTİR (SİMÜLASYON).** Tüm satırlar `veri_uretici.py` tarafından sabit seed (42) ile üretilmiştir. Hiçbir bankanın, müşterinin ya da KKB/Findeks kaydının verisi **değildir**. Değişkenler arası ilişkiler kredi riski mekanizmalarını *taklit eder*, ancak katsayılar kalibre edilmemiştir.

## 1. Problem tanımı
Basel çerçevesinde **Beklenen Kayıp = PD × LGD × EAD**. Bu veri seti **PD** (temerrüt olasılığı) tarafını ele alır: bir kredi kartı müşterisinin önümüzdeki 12 aydaki ödeme durumunu tahmin etmek. Üç sınıflı hedef, klasik "temerrüt var/yok" ayrımından daha zengindir: "Gecikmeli" müşteriler erken uyarı ve tahsilat için ayrı bir segmenttir.

- **Görev:** Çok sınıflı sınıflandırma
- **Hedef:** `odeme_durumu_12ay` ∈ {`Düzenli`, `Gecikmeli`, `Temerrüt`}
- **Önerilen birincil ölçüt:** F1-macro

## 2. Veri nasıl üretildi?
1. Demografik ve gelir bilgileri birbirine bağlı üretildi: çalışma durumu yaşa, gelir çalışma durumuna ve eğitime bağlı. Kredi davranışı değişkenleri (limit kullanımı, gecikme, asgari ödeme, nakit avans) ortak bir gizli "finansal sıkışma" eğiliminden türetildi.
2. Gizli risk skoru şu bileşenlerden oluşturuldu:
   - **Zayıf doğrusal etkiler:** KKB notu, limit kullanımı, gecikme sayısı, il, çalışma durumu, bakmakla yükümlü kişi sayısı, müşteri süresi
   - **Eşikler:** son 12 ayda 2+ gecikme, 6 ayın 4+'ünde asgari ödeme, %85 üstü limit kullanımı, 1100 altı KKB notu, %50 üstü borç/gelir, 5+ kart
   - **Etkileşimler:** nakit avans × yüksek kullanım, genç × düşük gelir, otomatik talimat × maaş müşterisi (risk azaltır), kirada oturma × yüksek borç/gelir
   - **Gürültü:** N(0; 0,4)
3. Skor kantillere bölündü: %70 Düzenli, %19 Gecikmeli, %11 Temerrüt.
4. Hedef hesaplandıktan **sonra** aykırı değerler ve rastgele eksik değerler eklendi.

**Adil kredi:** Cinsiyet, medeni durum gibi hassas özellikler bilerek kullanılmamıştır. **Veri sızıntısı yok:** Gözlem tarihinden sonraki bilgiler veride yer almaz.

## 3. Boyut
**8.000 satır × 21 sütun** (1 ID + 1 tarih + 18 özellik + 1 hedef)

## 4. Değişken sözlüğü
| Sütun | Tür | Açıklama | Birim / Değerler | Eksik |
|---|---|---|---|---|
| `musteri_no` | ID | Müşteri numarası (modelde **kullanılmamalı**) | MK-xxxxxx | – |
| `gozlem_tarihi` | Tarih | Değerlendirme tarihi | 2022–2024 | – |
| `il` | Kategorik | Müşterinin ili | 12 il | – |
| `yas` | Sayısal | Yaş (aykırı değerler var) | yıl | – |
| `calisma_durumu` | Kategorik | Çalışma durumu | Kamu / Özel sektör / Serbest meslek / Emekli / Öğrenci-Çalışmıyor | – |
| `egitim` | Kategorik | Eğitim düzeyi | İlkokul / Lise / Üniversite / Lisansüstü | %3,0 |
| `aylik_gelir_tl` | Sayısal | Beyan edilen aylık gelir (aykırı değerler var) | TL | %4,0 |
| `ev_durumu` | Kategorik | Konut durumu | Kirada / Ev sahibi / Aile yanında | %5,0 |
| `bakmakla_yukumlu_kisi` | Sayısal (sayım) | Bakmakla yükümlü olunan kişi | adet | %2,0 |
| `musteri_suresi_yil` | Sayısal | Bankadaki müşteri süresi | yıl | – |
| `kart_limiti_tl` | Sayısal | Kart limiti (aykırı değerler var) | TL | – |
| `kkb_kredi_notu` | Sayısal | KKB / Findeks kredi notu | 400–1900 | %2,5 |
| `limit_kullanim_orani_pct` | Sayısal | Ortalama limit kullanımı | % | – |
| `son_12ay_gecikme_sayisi` | Sayısal (sayım) | Son 12 aydaki gecikmeli ödeme | adet | – |
| `asgari_odeme_ay_sayisi_6ay` | Sayısal (sayım) | Son 6 ayda sadece asgari ödeme yapılan ay | 0–6 | – |
| `nakit_avans_kullanimi` | Kategorik | Nakit avans kullanıyor mu | Var / Yok | – |
| `toplam_kart_sayisi` | Sayısal (sayım) | Tüm bankalardaki kart sayısı | adet | – |
| `diger_kredi_taksidi_tl` | Sayısal | Diğer kredilerin aylık taksiti | TL | – |
| `otomatik_odeme_talimati` | Kategorik | Kart borcu için otomatik ödeme talimatı | Var / Yok | – |
| `maas_musterisi` | Kategorik | Maaşını bu bankadan alıyor mu | Evet / Hayır | – |
| **`odeme_durumu_12ay`** | **Hedef** | 12 aylık ödeme durumu | Düzenli / Gecikmeli / Temerrüt | – |

## 5. Hedef dağılımı
| Sınıf | Adet | Oran |
|---|---|---|
| Düzenli | 5.600 | %70 |
| Gecikmeli | 1.520 | %19 |
| Temerrüt | 880 | %11 |

## 6. Zorluk (üretim sonrası doğrulama, 5 katlı tabakalı CV, F1-macro)
| Model | F1-macro |
|---|---|
| LogisticRegression | 0,703 ± 0,009 |
| RandomForest | 0,751 ± 0,007 |
| HistGradientBoosting | 0,767 ± 0,009 |

## 7. Bu değişkenler gerçekte nereden toplanabilir?
- **KKB (Kredi Kayıt Bürosu) / Findeks:** kredi notu, diğer bankalardaki kart ve kredi bilgileri, gecikme geçmişi
- **Bankanın kart sistemi:** limit, kullanım oranı, asgari ödeme, nakit avans, otomatik talimat
- **Müşteri başvuru formu ve CRM:** gelir, eğitim, çalışma durumu, konut, maaş müşterisi bilgisi

## 8. Lisans önerisi
Veri için **CC BY 4.0**, kod için **MIT**. Veri sentetik olduğu için kişisel veri (KVKK) riski yoktur.

## 9. Tekrar üretme
```bash
python veri_uretici.py --seed 42 --out .
```
