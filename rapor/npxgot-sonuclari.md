# npxGOT modeli sonuçları

<img src="img/statsbomb-logo.png" alt="StatsBomb" width="240">

Veri kaynağı: StatsBomb Open Data

Bu dosya `python -m xgot.npxgot evaluate` ile üretilir. Seçim yalnızca geliştirme maçlarında yapıldı.

Geliştirme: 27513 isabetli şut. Test: 780 maç, 6742 isabetli şut, 1993 gol.

## Test sonuçları

| Model | Log-loss | Brier | AUC | Eğim | Tahmin/gol | ECE |
| --- | --- | --- | --- | --- | --- | --- |
| Yalnızca npxG | 0,4989 | 0,1644 | 0,774 | 0,99 | 1,010 | 0,0185 |
| npxGOT | 0,3420 | 0,1079 | 0,908 | 0,95 | 0,999 | 0,0156 |

## Karar noktası

| Ölçüt | Sonuç | Değer |
| --- | --- | --- |
| Log-loss, yalnızca npxG'den düşük | Karşılandı | fark −0,15693 [−0,16979; −0,14386] |
| Brier, yalnızca npxG'den düşük | Karşılandı | fark −0,05654 [−0,06152; −0,05151] |
| Kalibrasyon eğimi 0,90–1,10 | Karşılandı | 0,948 |
| Toplam tahmin / gol farkı en çok %5 | Karşılandı | 0,999 |
| Sızıntı alarmı: AUC 0,95 altında | Karşılandı | 0,908 |
| z seçenekleri arasında oyuncu SGA korelasyonu en az 0,95 | Karşılandı | en düşük 0,987 |

## Seçim adımları (geliştirme)

| Seçenek | Log-loss | Brier | AUC | Eğim | Tahmin/gol | ECE |
| --- | --- | --- | --- | --- | --- | --- |
| Yalnızca npxG | 0,4999 | 0,1648 | 0,776 | 1,00 | 1,000 | 0,0156 |
| context: False | 0,3598 | 0,1137 | 0,897 | 1,02 | 1,000 | 0,0063 |
| context: True | 0,3401 | 0,1065 | 0,910 | 1,08 | 1,000 | 0,0110 |
| height: z yok | 0,3469 | 0,1089 | 0,905 | 1,05 | 1,000 | 0,0083 |
| height: z bölgeleri | 0,3410 | 0,1069 | 0,909 | 1,08 | 1,000 | 0,0102 |
| height: ham z | 0,3401 | 0,1065 | 0,910 | 1,08 | 1,000 | 0,0110 |
| deflected: False | 0,3410 | 0,1069 | 0,909 | 1,08 | 1,000 | 0,0102 |
| deflected: True | 0,3389 | 0,1063 | 0,911 | 1,09 | 1,000 | 0,0125 |
| Seçilen model, raw | 0,3319 | 0,1041 | 0,914 | 0,99 | 0,998 | 0,0074 |
| Seçilen model, platt | 0,3319 | 0,1041 | 0,914 | 1,01 | 1,001 | 0,0076 |
| Seçilen model, isotonic | 0,3322 | 0,1042 | 0,914 | 1,00 | 1,001 | 0,0053 |

## Alt gruplar (test)

| Grup | Şut | Log-loss | Brier | AUC | Eğim | Tahmin/gol | ECE |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Erkek | 4397 | 0,3332 | 0,1050 | 0,913 | 0,96 | 0,986 | 0,0198 |
| Kadın | 2345 | 0,3585 | 0,1132 | 0,899 | 0,92 | 1,025 | 0,0250 |
| Kafa | 1008 | 0,4159 | 0,1359 | 0,878 | 0,91 | 0,990 | 0,0495 |
| Ayak | 5710 | 0,3265 | 0,1021 | 0,914 | 0,96 | 1,001 | 0,0158 |
| 0–11 m | 1969 | 0,4319 | 0,1405 | 0,882 | 0,93 | 1,015 | 0,0357 |
| 11–20 m | 2772 | 0,3445 | 0,1082 | 0,901 | 0,98 | 0,974 | 0,0156 |
| 20 m üstü | 2001 | 0,2501 | 0,0753 | 0,878 | 0,90 | 1,013 | 0,0171 |
| Yerden (z < 0,6 m) | 2896 | 0,3230 | 0,1015 | 0,920 | 1,00 | 1,004 | 0,0176 |
| Yüksek (z > 1,8 m) | 958 | 0,3947 | 0,1265 | 0,891 | 0,93 | 0,957 | 0,0473 |
| Direğe yakın (1 m içinde) | 1766 | 0,4533 | 0,1494 | 0,867 | 1,00 | 1,009 | 0,0379 |

## Oyuncu SGA duyarlılığı

Dört lig 2015/16, en az 50 şutu olan 189 oyuncu. Şut başına SGA'nın standart sapması 0,0242; Gol − npxG için 0,0333.

| Senaryo | Korelasyon | İlk 20 ortak | En büyük fark |
| --- | --- | --- | --- |
| Yükseklik: z yok | 0,987 | 15/20 | 0,015 |
| Yükseklik: ham z | 0,997 | 19/20 | 0,007 |
| Yönü güvenilmez şutlar eğitim dışında | 0,986 | 18/20 | 0,026 |
| Sekme bilgisi yok | 0,996 | 19/20 | 0,007 |
| Gol − npxG (karşılaştırma için) | 0,756 | 11/20 | 0,084 |

## Kurtarışın kaydedildiği yere göre ayrışma (tüm veri, kat dışı)

Çizgide kaydedilen kurtarışlarda uzatma gerekmez. Diğer satırların AUC'si daha yüksekse farkın bir bölümü uzatma yönteminden gelebilir; bu tablo iki etkiyi ayırmaz.

| Bitiş x | Kurtarış | Ort. npxG | Ort. npxGOT | Tüm gollere karşı AUC |
| --- | --- | --- | --- | --- |
| ≥ 119,5 (çizgide) | 836 | 0,096 | 0,236 | 0,852 |
| 118,5–119,5 | 7018 | 0,078 | 0,162 | 0,904 |
| 117–118,5 | 9519 | 0,077 | 0,113 | 0,936 |
| < 117 | 6649 | 0,158 | 0,172 | 0,899 |

## Seçilen model

Sütunlar: `npxg_oof`, `distance_m`, `angle`, `dx_m`, `dy_m`, `body_part`, `technique`, `shot_type`, `play_pattern`, `assist_type`, `first_time`, `under_pressure`, `score_diff`, `one_on_one`, `open_goal`, `def_in_cone`, `def_goal_side`, `mates_in_cone`, `nearest_def_m`, `gk_to_goal_m`, `gk_to_shooter_m`, `gk_off_line_m`, `gk_in_cone`, `goal_y_m`, `goal_y_abs`, `goal_y_side`, `gk_path_m`, `z_band`, `deflected`.

15 yaprak, en az 30 şut, 600 ağaç, kalibrasyon: raw.

Kat dışı tablo: `data/processed/npxgot_oof.parquet`. Tüm penaltı dışı şutlarda toplam npxG 10232, npxGOT 10217, gol 10233.
