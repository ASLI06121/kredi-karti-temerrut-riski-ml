# -*- coding: utf-8 -*-
"""
veri_uretici.py
===============================================================================
Türkiye Kredi Kartı Riski – Temerrüt (PD) ve Temerrüt Halinde Kayıp (LGD)
SENTETİK (SİMÜLASYON) VERİ
===============================================================================

ÖNEMLİ: Bu dosyanın ürettiği veriler GERÇEK DEĞİLDİR. Hiçbir bankanın, müşterinin
ya da KKB/Findeks kaydının verisi değildir. Değişkenler arası ilişkiler kredi riski
yönetiminde bilinen mekanizmaları TAKLİT eder (yüksek limit kullanım oranı, geçmiş
gecikmeler, düşük kredi notu, borç/gelir oranı, nakit avans, sadece asgari ödeme
yapma; temerrütte mevduata mahsup, maaş müşterisi olma, varlık yönetim şirketine
satış, makro faiz ve işsizlik etkisi vb.). Katsayılar kalibre EDİLMEMİŞTİR.

Bankacılık çerçevesi (Basel): Beklenen Kayıp = PD x LGD x EAD
  1) kredi_karti_temerrut_siniflandirma.csv  -> SINIFLANDIRMA (müşteri bazında, PD tarafı)
       Y = odeme_durumu_12ay  {Düzenli, Gecikmeli, Temerrüt}
  2) kredi_karti_lgd_tahmin.csv              -> TAHMİN / regresyon (temerrüt dosyası bazında, LGD tarafı)
       Y = kayip_orani_pct  (tahsil edilemeyen bakiye oranı, %)
       Grup yapısı: bolge  |  Zaman boyutu: temerrut_tarihi (2020–2025)

Hedefler: doğrusal etkiler + eşik etkileri + etkileşimler + rastgele gürültü.
Hassas özellikler (cinsiyet, medeni durum vb.) adil kredi uygulamaları gereği bilerek kullanılmamıştır.

Kullanım:
    python veri_uretici.py
    python veri_uretici.py --seed 7 --out veri/
"""
import argparse
import os

import numpy as np
import pandas as pd

VARSAYILAN_SEED = 42
N_SINIF = 8000
N_REG = 5000

ILLER = ["İstanbul", "Ankara", "İzmir", "Bursa", "Antalya", "Kocaeli", "Konya",
         "Adana", "Gaziantep", "Diyarbakır", "Samsun", "Erzurum"]
IL_P = np.array([0.24, 0.12, 0.09, 0.07, 0.06, 0.05, 0.06, 0.06, 0.06, 0.06, 0.06, 0.07])
IL_P = IL_P / IL_P.sum()
IL_RISK = {"İstanbul": 0.10, "Ankara": -0.10, "İzmir": 0.0, "Bursa": -0.05, "Antalya": 0.15,
           "Kocaeli": -0.05, "Konya": -0.15, "Adana": 0.20, "Gaziantep": 0.15, "Diyarbakır": 0.25,
           "Samsun": -0.05, "Erzurum": 0.05}

BOLGELER = ["Marmara", "İç Anadolu", "Ege", "Akdeniz", "Güneydoğu", "Karadeniz", "Doğu Anadolu"]
BOLGE_P = [0.32, 0.18, 0.13, 0.13, 0.10, 0.08, 0.06]
BOLGE_LGD = {"Marmara": -0.10, "İç Anadolu": -0.15, "Ege": -0.05, "Akdeniz": 0.10,
             "Güneydoğu": 0.30, "Karadeniz": -0.05, "Doğu Anadolu": 0.25}

CALISMA = ["Kamu", "Özel sektör", "Serbest meslek", "Emekli", "Öğrenci/Çalışmıyor"]


def _std(x):
    x = np.asarray(x, dtype=float)
    return (x - np.nanmean(x)) / np.nanstd(x)


def _eksik_ekle(df, sutun, oran, rng):
    idx = rng.choice(df.index, size=int(round(len(df) * oran)), replace=False)
    df.loc[idx, sutun] = np.nan


def _sigmoid(z):
    return 1 / (1 + np.exp(-z))


# =============================================================================
# 1) SINIFLANDIRMA: MÜŞTERİ BAZINDA 12 AYLIK ÖDEME DURUMU (PD)
# =============================================================================
def uret_siniflandirma(n=N_SINIF, seed=VARSAYILAN_SEED, gurultu=0.40):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame()
    df["musteri_no"] = [f"MK-{i:06d}" for i in rng.permutation(n) + 700000]
    df["gozlem_tarihi"] = (pd.to_datetime("2022-01-01")
                          + pd.to_timedelta(rng.integers(0, 365 * 3, n), unit="D")).strftime("%Y-%m-%d")
    df["il"] = rng.choice(ILLER, n, p=IL_P)

    yas = np.clip(rng.normal(39, 12, n), 18, 80).round().astype(int)
    df["yas"] = yas
    cal = np.where(yas >= 62, rng.choice(["Emekli", "Serbest meslek"], n, p=[0.85, 0.15]),
                   np.where(yas < 24, rng.choice(["Öğrenci/Çalışmıyor", "Özel sektör"], n, p=[0.6, 0.4]),
                            rng.choice(CALISMA[:4] + ["Öğrenci/Çalışmıyor"], n, p=[0.22, 0.50, 0.18, 0.03, 0.07])))
    df["calisma_durumu"] = cal
    df["egitim"] = rng.choice(["İlkokul", "Lise", "Üniversite", "Lisansüstü"], n, p=[0.12, 0.38, 0.40, 0.10])
    gelir_baz = pd.Series(cal).map({"Kamu": 52000, "Özel sektör": 45000, "Serbest meslek": 55000,
                                    "Emekli": 30000, "Öğrenci/Çalışmıyor": 12000}).to_numpy()
    gelir_baz = gelir_baz * pd.Series(df["egitim"]).map({"İlkokul": 0.75, "Lise": 0.9, "Üniversite": 1.15, "Lisansüstü": 1.45}).to_numpy()
    df["aylik_gelir_tl"] = (gelir_baz * rng.lognormal(0, 0.35, n)).round(-2)
    df["ev_durumu"] = rng.choice(["Kirada", "Ev sahibi", "Aile yanında"], n, p=[0.45, 0.38, 0.17])
    df["bakmakla_yukumlu_kisi"] = rng.poisson(1.2, n)
    df["musteri_suresi_yil"] = np.clip(np.round(rng.gamma(2, 2.5, n)), 0, 30).astype(int)

    # --- Kredi davranışı ---
    df["kart_limiti_tl"] = np.clip(df["aylik_gelir_tl"] * rng.uniform(1.0, 3.0, n), 5000, 600000).round(-3)
    df["kkb_kredi_notu"] = np.clip(rng.normal(1350, 230, n) + 6 * df["musteri_suresi_yil"], 400, 1900).round()
    risk0 = -_std(df["kkb_kredi_notu"])                          # gizli eğilim
    df["limit_kullanim_orani_pct"] = np.clip(100 * _sigmoid(0.2 + 0.9 * risk0 + rng.normal(0, 1.0, n)), 0, 100).round(1)
    df["son_12ay_gecikme_sayisi"] = rng.poisson(np.exp(-1.6 + 0.8 * risk0), n)
    df["asgari_odeme_ay_sayisi_6ay"] = np.clip(rng.binomial(6, _sigmoid(-0.8 + 0.9 * risk0)), 0, 6)
    df["nakit_avans_kullanimi"] = np.where(rng.random(n) < _sigmoid(-1.4 + 0.8 * risk0), "Var", "Yok")
    df["toplam_kart_sayisi"] = np.clip(rng.poisson(2.2 + 0.6 * (risk0 > 0.5), n), 1, 12)
    df["diger_kredi_taksidi_tl"] = np.where(rng.random(n) < 0.45, (df["aylik_gelir_tl"] * rng.uniform(0.05, 0.6, n)).round(-2), 0)
    df["otomatik_odeme_talimati"] = np.where(rng.random(n) < 0.40, "Var", "Yok")
    df["maas_musterisi"] = np.where((rng.random(n) < 0.35) & (cal != "Öğrenci/Çalışmıyor"), "Evet", "Hayır")

    # -------------------------------------------------------------------------
    # GİZLİ RİSK SKORU
    # -------------------------------------------------------------------------
    kullanim = df["limit_kullanim_orani_pct"].to_numpy()
    borc_gelir = (df["diger_kredi_taksidi_tl"] + 0.03 * df["kart_limiti_tl"] * kullanim / 100) / df["aylik_gelir_tl"]
    not_ = df["kkb_kredi_notu"].to_numpy()
    skor = (
        0.10 * _std(-not_)
        + 0.05 * _std(kullanim)
        + 0.08 * df["son_12ay_gecikme_sayisi"].clip(upper=5)
        + 0.70 * (df["son_12ay_gecikme_sayisi"] >= 2)                # eşik: tekrarlayan gecikme
        + 0.65 * (df["asgari_odeme_ay_sayisi_6ay"] >= 4)             # eşik: sürekli asgari ödeme
        + df["il"].map(IL_RISK)
        + pd.Series(cal).map({"Kamu": -0.35, "Özel sektör": 0.0, "Serbest meslek": 0.20,
                              "Emekli": -0.15, "Öğrenci/Çalışmıyor": 0.35}).to_numpy()
        + 0.10 * df["bakmakla_yukumlu_kisi"]
        - 0.04 * df["musteri_suresi_yil"].clip(upper=10)
        # eşikler
        + 1.00 * (kullanim > 85)
        + 0.90 * (not_ < 1100)
        + 0.60 * (borc_gelir > 0.5)
        + 0.40 * (df["toplam_kart_sayisi"] >= 5)
        # etkileşimler
        + 0.95 * ((df["nakit_avans_kullanimi"] == "Var") & (kullanim > 70))
        + 0.45 * ((yas < 27) & (df["aylik_gelir_tl"] < 25000))
        - 0.55 * ((df["otomatik_odeme_talimati"] == "Var") & (df["maas_musterisi"] == "Evet"))
        + 0.40 * ((df["ev_durumu"] == "Kirada") & (borc_gelir > 0.4))
    ).to_numpy(dtype=float) + rng.normal(0, gurultu, n)

    q1, q2 = np.quantile(skor, [0.70, 0.89])
    df["odeme_durumu_12ay"] = np.select([skor <= q1, skor <= q2], ["Düzenli", "Gecikmeli"], default="Temerrüt")

    ayk = rng.choice(n, 10, replace=False)
    df.loc[ayk[:4], "aylik_gelir_tl"] = [4_500_000, 3_800_000, 5_200_000, 9_999_999]   # fazladan sıfır
    df.loc[ayk[4:7], "yas"] = [112, 131, 7]
    df.loc[ayk[7:10], "kart_limiti_tl"] = [25_000_000, 18_000_000, 30_000_000]
    for sutun, oran in [("aylik_gelir_tl", 0.04), ("egitim", 0.03), ("kkb_kredi_notu", 0.025),
                        ("ev_durumu", 0.05), ("bakmakla_yukumlu_kisi", 0.02)]:
        _eksik_ekle(df, sutun, oran, rng)
    return df.sample(frac=1, random_state=seed).reset_index(drop=True)


# =============================================================================
# 2) REGRESYON: TEMERRÜT DOSYASI BAZINDA KAYIP ORANI (LGD)
# =============================================================================
def uret_regresyon(n=N_REG, seed=VARSAYILAN_SEED, gurultu=0.45):
    rng = np.random.default_rng(seed + 1)
    df = pd.DataFrame()
    df["dosya_no"] = [f"TD-{i:06d}" for i in rng.permutation(n) + 900000]
    tarih = pd.to_datetime("2020-01-01") + pd.to_timedelta(np.sort(rng.integers(0, 365 * 6, n)), unit="D")
    df["temerrut_tarihi"] = tarih
    yil = tarih.year.to_numpy()
    df["bolge"] = rng.choice(BOLGELER, n, p=BOLGE_P)

    # Makro ortam (yıl bazında senaryo değerleri + küçük gürültü)
    faiz = {2020: 9.5, 2021: 17.5, 2022: 12.0, 2023: 25.0, 2024: 50.0, 2025: 42.0}
    issizlik = {2020: 13.2, 2021: 12.0, 2022: 10.4, 2023: 9.4, 2024: 8.7, 2025: 8.5}
    df["politika_faizi_pct"] = (pd.Series(yil).map(faiz) + rng.normal(0, 0.6, n)).round(2)
    bol_isz = pd.Series(df["bolge"]).map({"Marmara": -1.0, "İç Anadolu": -0.5, "Ege": -0.8, "Akdeniz": 0.8,
                                         "Güneydoğu": 4.0, "Karadeniz": -1.5, "Doğu Anadolu": 2.5}).to_numpy()
    df["bolge_issizlik_orani_pct"] = (pd.Series(yil).map(issizlik).to_numpy() + bol_isz + rng.normal(0, 0.3, n)).round(1)

    df["yas"] = np.clip(rng.normal(40, 11, n), 19, 78).round().astype(int)
    df["calisma_durumu"] = rng.choice(CALISMA, n, p=[0.12, 0.45, 0.22, 0.09, 0.12])
    df["aylik_gelir_tl"] = (pd.Series(df["calisma_durumu"]).map({"Kamu": 48000, "Özel sektör": 40000, "Serbest meslek": 45000,
                                                               "Emekli": 28000, "Öğrenci/Çalışmıyor": 10000}).to_numpy()
                            * rng.lognormal(0, 0.4, n)).round(-2)
    df["temerrut_bakiyesi_tl"] = np.clip(rng.lognormal(np.log(60000), 0.8, n), 3000, 1_500_000).round(-1)  # EAD
    df["maas_musterisi"] = np.where((rng.random(n) < 0.30) & (df["calisma_durumu"] != "Öğrenci/Çalışmıyor"), "Evet", "Hayır")
    df["mevduat_bakiyesi_tl"] = np.where(rng.random(n) < 0.35, rng.lognormal(np.log(20000), 1.1, n), 0).round(-1)
    df["ev_sahibi"] = np.where(rng.random(n) < 0.30, "Evet", "Hayır")
    df["diger_bankalarda_takip"] = np.where(rng.random(n) < 0.40, "Var", "Yok")
    df["gecikme_gun_sayisi"] = np.clip(np.round(90 + rng.gamma(2, 25, n)), 90, 540).astype(int)
    df["onceki_yapilandirma"] = np.where(rng.random(n) < 0.25, "Var", "Yok")
    df["tahsilat_kanali"] = rng.choice(["Banka içi tahsilat", "Avukat / icra", "Varlık yönetim şirketine satış"],
                                       n, p=[0.45, 0.35, 0.20])

    # -------------------------------------------------------------------------
    # LGD (lojistik bağlantı: önce gizli skor, sonra 0–100 % aralığına)
    # -------------------------------------------------------------------------
    ead = df["temerrut_bakiyesi_tl"].to_numpy()
    mev = df["mevduat_bakiyesi_tl"].to_numpy()
    mahsup = np.clip(mev / ead, 0, 1)                                 # mevduata mahsup oranı
    z = (
        0.55
        + 0.25 * np.log(ead / 60000)                                     # büyük bakiye: zor tahsilat
        - 2.4 * mahsup                                                   # doğrusal: mahsup
        - 1.20 * (mahsup >= 0.8)                                         # eşik: borç büyük ölçüde mahsup
        - 0.60 * (df["maas_musterisi"] == "Evet")
        - 0.45 * (df["ev_sahibi"] == "Evet")
        + 0.35 * (df["diger_bankalarda_takip"] == "Var")
        + 0.004 * (df["gecikme_gun_sayisi"] - 90)
        + 0.03 * (df["politika_faizi_pct"] - 20)
        + 0.08 * (df["bolge_issizlik_orani_pct"] - 10)
        + df["bolge"].map(BOLGE_LGD).to_numpy()
        + df["tahsilat_kanali"].map({"Banka içi tahsilat": -0.30, "Avukat / icra": 0.0,
                                     "Varlık yönetim şirketine satış": 0.90}).to_numpy()
        + 0.35 * (df["onceki_yapilandirma"] == "Var")
        # etkileşimler
        - 0.70 * ((df["maas_musterisi"] == "Evet") & (df["calisma_durumu"] == "Kamu"))   # maaş haczi kolay
        + 0.55 * ((df["calisma_durumu"] == "Serbest meslek") & (df["politika_faizi_pct"] > 30))
        - 0.40 * ((df["ev_sahibi"] == "Evet") & (df["tahsilat_kanali"] == "Avukat / icra"))  # ipotek/haciz
        + 0.50 * (df["calisma_durumu"] == "Öğrenci/Çalışmıyor")
    ).to_numpy(dtype=float) + rng.normal(0, gurultu, n)
    df["kayip_orani_pct"] = np.clip(100 * _sigmoid(z), 0.5, 100).round(2)

    ayk = rng.choice(n, 9, replace=False)
    df.loc[ayk[:3], "aylik_gelir_tl"] = [3_900_000, 6_100_000, 4_400_000]
    df.loc[ayk[3:6], "gecikme_gun_sayisi"] = [9999, 8760, 12000]
    df.loc[ayk[6:9], "yas"] = [118, 9, 140]
    for sutun, oran in [("aylik_gelir_tl", 0.04), ("mevduat_bakiyesi_tl", 0.03), ("ev_sahibi", 0.025),
                        ("diger_bankalarda_takip", 0.05), ("yas", 0.02)]:
        _eksik_ekle(df, sutun, oran, rng)
    df["temerrut_tarihi"] = df["temerrut_tarihi"].dt.strftime("%Y-%m-%d")
    return df


def main():
    ap = argparse.ArgumentParser(description="Kredi kartı PD/LGD sentetik veri üretici")
    ap.add_argument("--seed", type=int, default=VARSAYILAN_SEED)
    ap.add_argument("--out", type=str, default=".")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    d1, d2 = uret_siniflandirma(seed=a.seed), uret_regresyon(seed=a.seed)
    p1 = os.path.join(a.out, "kredi_karti_temerrut_siniflandirma.csv")
    p2 = os.path.join(a.out, "kredi_karti_lgd_tahmin.csv")
    d1.to_csv(p1, index=False, encoding="utf-8")
    d2.to_csv(p2, index=False, encoding="utf-8")
    print(f"[OK] {p1}: {d1.shape}")
    print(d1["odeme_durumu_12ay"].value_counts(normalize=True).round(3).to_string())
    print(f"[OK] {p2}: {d2.shape}")
    print(d2["kayip_orani_pct"].describe().round(2).to_string())


if __name__ == "__main__":
    main()
