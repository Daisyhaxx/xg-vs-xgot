# npxG modeli sonuçları

<img src="img/statsbomb-logo.png" alt="StatsBomb" width="240">

Veri kaynağı: StatsBomb Open Data

Bu dosya `python -m xgot.npxg evaluate` ile üretilir. Seçim yalnızca geliştirme maçlarında yapıldı; test maçları seçime girmedi.

Geliştirme: 3181 maç, 80399 şut. Test: 780 maç, 19347 şut, 1993 gol.

## Test sonuçları

| Model | Log-loss | Brier | AUC | Eğim | Tahmin/gol | ECE |
| --- | --- | --- | --- | --- | --- | --- |
| Lojistik temel model | 0,2757 | 0,0788 | 0,788 | 0,99 | 0,990 | 0,0060 |
| Model-Core | 0,2737 | 0,0785 | 0,792 | 0,99 | 0,991 | 0,0051 |
| Model-360 | 0,2637 | 0,0755 | 0,810 | 0,97 | 0,997 | 0,0062 |
| statsbomb_xg (referans) | 0,2704 | 0,0763 | 0,800 | 0,97 | 0,934 | 0,0112 |

## Başarı ölçütleri (Model-360)

| Ölçüt | Sonuç | Değer |
| --- | --- | --- |
| Log-loss lojistik modelden düşük | Karşılandı | fark −0,01206 [−0,01468; −0,00964] |
| Brier, statsbomb_xg'den en çok %5 kötü | Karşılandı | oran 0,989 |
| Kalibrasyon eğimi 0,90–1,10 | Karşılandı | 0,973 |
| Toplam tahmin / gol farkı en çok %5 | Karşılandı | 0,997 |

## Model farkları

Negatif değer Model-360'ın lehinedir. Aralıklar maç bazlı bootstrap ile %95.

| Karşılaştırma | Log-loss farkı | Brier farkı |
| --- | --- | --- |
| Model-360 − Lojistik temel model | −0,01206 [−0,01468; −0,00964] | −0,00336 [−0,00416; −0,00260] |
| Model-360 − Model-Core | −0,01001 [−0,01221; −0,00794] | −0,00303 [−0,00379; −0,00230] |
| Model-360 − statsbomb_xg (referans) | −0,00673 [−0,00972; −0,00354] | −0,00086 [−0,00155; −0,00015] |

## Alt gruplar (Model-360, test)

| Grup | Şut | Log-loss | Brier | AUC | Eğim | Tahmin/gol | ECE |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Erkek | 12829 | 0,2597 | 0,0741 | 0,812 | 0,97 | 0,998 | 0,0048 |
| Kadın | 6518 | 0,2715 | 0,0782 | 0,806 | 0,97 | 0,995 | 0,0106 |
| Dört lig 2015/16 | 7362 | 0,2521 | 0,0713 | 0,810 | 0,97 | 1,008 | 0,0084 |
| Kafa | 3128 | 0,3061 | 0,0891 | 0,757 | 0,95 | 0,986 | 0,0152 |
| Ayak | 16162 | 0,2548 | 0,0726 | 0,818 | 0,98 | 0,997 | 0,0062 |
| Direkt serbest vuruş | 870 | 0,2128 | 0,0521 | 0,592 | 0,48 | 1,285 | 0,0421 |
| 0–11 m | 4725 | 0,4211 | 0,1329 | 0,783 | 0,99 | 1,010 | 0,0170 |
| 11–20 m | 7435 | 0,2898 | 0,0826 | 0,748 | 0,95 | 0,985 | 0,0100 |
| 20 m üstü | 7187 | 0,1332 | 0,0303 | 0,699 | 0,95 | 0,982 | 0,0053 |

## Lig dışarıda bırakma (Model-360, geliştirme)

| Eğitimde olmayan lig | Şut | Log-loss | Brier | AUC | Eğim | Tahmin/gol | ECE |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Premier League | 7889 | 0,2469 | 0,0691 | 0,801 | 0,96 | 1,077 | 0,0102 |
| La Liga | 7066 | 0,2560 | 0,0746 | 0,840 | 1,07 | 0,979 | 0,0125 |
| Serie A | 8189 | 0,2255 | 0,0634 | 0,834 | 1,07 | 1,031 | 0,0107 |
| Ligue 1 | 6982 | 0,2527 | 0,0714 | 0,810 | 1,00 | 1,005 | 0,0066 |

## Eğitim nüfusu (geliştirme)

Pozitif fark, tüm veriyle eğitmenin daha iyi olduğunu gösterir.

| Kısıtlama | Tüm veri log-loss | Kısıtlı log-loss | Fark |
| --- | --- | --- | --- |
| Kadın: yalnızca kadın verisi | 0,2684 | 0,2707 | 0,00236 [0,00120; 0,00344] |
| Erkek: yalnızca erkek verisi | 0,2578 | 0,2589 | 0,00109 [0,00060; 0,00161] |
| Barcelona arşivi eğitimde yok | 0,2556 | 0,2560 | 0,00041 [0,00012; 0,00069] |

## En etkili öznitelikler (ortalama |SHAP|, log-odds)

| Öznitelik | Etki |
| --- | --- |
| `angle` | 0,531 |
| `gk_to_shooter_m` | 0,329 |
| `def_in_cone` | 0,224 |
| `nearest_def_m` | 0,218 |
| `body_part` | 0,193 |
| `def_goal_side` | 0,145 |
| `technique` | 0,118 |
| `dx_m` | 0,099 |
| `score_diff` | 0,084 |
| `assist_type` | 0,071 |

## Kat dışı npxG

`data/processed/npxg_oof.parquet`, 99746 şut. Tüm veride log-loss 0,2618, tahmin/gol 1,000.

## Seçilen ayarlar

| Model | Yaprak | En az şut | Ağaç | Kalibrasyon |
| --- | --- | --- | --- | --- |
| Model-Core | 4 | 50 | 1000 | raw |
| Model-360 | 7 | 50 | 1000 | raw |
