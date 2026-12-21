# Oyuncu ve kaleci analizleri

<img src="img/statsbomb-logo.png" alt="StatsBomb" width="240">

Veri kaynağı: StatsBomb Open Data

Bu dosya `python -m xgot.players` ile üretilir. Ana örneklem: Premier League, La Liga, Serie A ve Ligue 1, 2015/16, penaltı dışı şutlar. Köşeli parantezler %95 aralıktır.

## S1. SGA, Gol − npxG'den daha güvenilir mi?

**Önceden tanımlanan ana hipotez desteklenmedi:** güvenilirlik farkı 0,05 [−0,04; 0,15].

| Örneklem | Oyuncu | SGA | Gol − npxG | Fark |
| --- | --- | --- | --- | --- |
| Dört lig, ≥ 50 şut (**birincil**) | 189 | 0,03 [−0,07; 0,13] | −0,02 [−0,12; 0,07] | 0,05 [−0,04; 0,15] |
| Dört lig, ≥ 30 şut | 428 | 0,01 [−0,06; 0,10] | −0,02 [−0,11; 0,04] | 0,04 [−0,02; 0,12] |
| Dört lig, ≥ 80 şut | 54 | 0,06 [−0,15; 0,27] | 0,07 [−0,15; 0,29] | −0,01 [−0,17; 0,11] |
| Tüm veri, ≥ 50 şut | 431 | 0,05 [−0,02; 0,12] | 0,06 [−0,03; 0,13] | −0,01 [−0,07; 0,07] |
| Yalnızca çizgiye yakın kurtarışlar, dört lig, ≥ 50 | 119 | 0,07 [−0,09; 0,19] | 0,04 [−0,08; 0,18] | 0,02 [−0,08; 0,09] |

Değerler, oyuncunun maçları rastgele ikiye bölündüğünde yarılar arasındaki korelasyondur.

### SGA gelecekteki Gol − npxG'yi daha iyi öngörüyor mu?

| Örneklem | SGA → Gol − npxG | Gol − npxG → Gol − npxG | Fark |
| --- | --- | --- | --- |
| Dört lig, ≥ 50 şut (**birincil**) | 0,02 [−0,07; 0,10] | −0,02 [−0,12; 0,07] | 0,04 [−0,02; 0,11] |
| Dört lig, ≥ 30 şut | −0,01 [−0,08; 0,06] | −0,02 [−0,11; 0,04] | 0,02 [−0,02; 0,06] |
| Dört lig, ≥ 80 şut | 0,04 [−0,20; 0,26] | 0,07 [−0,15; 0,29] | −0,03 [−0,13; 0,04] |
| Tüm veri, ≥ 50 şut | 0,06 [−0,01; 0,12] | 0,06 [−0,03; 0,13] | 0,00 [−0,03; 0,04] |
| Yalnızca çizgiye yakın kurtarışlar, dört lig, ≥ 50 | 0,05 [−0,09; 0,17] | 0,04 [−0,08; 0,18] | 0,01 [−0,04; 0,04] |

### Gereken şut sayısı

| Metrik | Şut başına gürültü (σ) | Gerçek oyuncu farkı (τ) | Güvenilirlik 0,50 için şut |
| --- | --- | --- | --- |
| SGA, dört lig | 0,189 | 0,0043 [0,0000; 0,0116] | 1910 [265; belirsiz] |
| Gol − npxG, dört lig | 0,264 | 0,0000 [0,0000; 0,0130] | belirsiz [416; belirsiz] |
| Gol − npxGOT, dört lig | 0,180 | 0,0000 [0,0000; 0,0083] | belirsiz [465; belirsiz] |
| SGA, tüm veri | 0,198 | 0,0054 [0,0000; 0,0108] | 1367 [337; belirsiz] |
| Gol − npxG, tüm veri | 0,274 | 0,0102 [0,0000; 0,0159] | 727 [297; belirsiz] |
| Gol − npxGOT, tüm veri | 0,190 | 0,0088 [0,0016; 0,0121] | 467 [245; belirsiz] |

### FA WSL, art arda sezonlar (keşifsel, iki sezonda da ≥ 20 şut)

| Sezonlar | Oyuncu | SGA | Gol − npxG |
| --- | --- | --- | --- |
| 2018/2019 → 2019/2020 | 20 | −0,47 | −0,15 |
| 2019/2020 → 2020/2021 | 25 | 0,31 | 0,33 |

## S2. Beklenti üstü gol kimden geliyor?

En az 50 şutu olan 189 oyuncuda Gol − npxG varyansındaki SGA payı %52; kalanı Gol − npxGOT. Beklentinin üstünde gol atan 103 oyuncunun toplam fazlası 206 gol; bunun 99 golü SGA'dan, 107 golü Gol − npxGOT'tan geliyor.

| Model | Şutör etkisi (SS, log-odds) | Şutör LR | Kaleci etkisi (SS, log-odds) | Kaleci LR |
| --- | --- | --- | --- | --- |
| Gol, npxG'ye göre (tüm şutlar) | 0,044 | 0,0 | 0,073 | 0,7 |
| Gol, npxGOT'a göre (isabetli şutlar) | 0,001 | 0,0 | 0,001 | 0,0 |

LR 2,71'i aşarsa etki %5 düzeyinde sıfırdan ayrışır.

## S3. En verimli bitiriciler (2015/16)

SGA oyuncunun şut sayısına göre ortalamaya daraltılmıştır. Son sütun, oyuncunun gerçekten ilk 10'da olma olasılığıdır; en az 50 şutu olan 189 oyuncudan rastgele biri için bu %5 olurdu. **Bu tablo kesin bir sıralama değildir.**

| Oyuncu | Takım | Şut | Gol | Toplam SGA | Gol − npxG | Daraltılmış SGA/100 şut | İlk 10 olasılığı |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Gareth Frank Bale | Real Madrid | 81 | 19 | 5,3 | 8,3 | −0,1 [−0,9; 0,8] | %15 |
| Karim Benzema | Real Madrid | 98 | 24 | 4,6 | 4,5 | −0,1 [−0,9; 0,7] | %13 |
| Zlatan Ibrahimović | Paris Saint-Germain | 142 | 31 | 4,5 | 8,3 | −0,1 [−0,9; 0,7] | %13 |
| Gonzalo Gerardo Higuaín | Napoli | 179 | 33 | 4,1 | 7,5 | −0,1 [−0,9; 0,7] | %12 |
| Lionel Andrés Messi Cuccittini | Barcelona | 151 | 23 | 3,9 | 2,3 | −0,1 [−0,9; 0,7] | %11 |
| Georginio Wijnaldum | Newcastle United | 53 | 10 | 3,5 | 2,9 | −0,2 [−1,0; 0,7] | %11 |
| Troy Deeney | Watford | 87 | 7 | 3,3 | −0,1 | −0,2 [−1,0; 0,7] | %10 |
| Riyad Mahrez | Leicester City | 81 | 13 | 3,3 | 5,0 | −0,2 [−1,0; 0,7] | %10 |
| Sofiane Boufal | Lille | 51 | 9 | 3,2 | 4,5 | −0,2 [−1,0; 0,7] | %10 |
| Ronny Rodelin | Stade Malherbe Caen | 76 | 10 | 3,1 | 4,2 | −0,2 [−1,0; 0,7] | %10 |
| Rubén Rochina Naixes | Granada | 78 | 6 | 3,0 | 2,2 | −0,2 [−1,0; 0,6] | %10 |
| José Luis Morales Nogales | Levante UD | 72 | 7 | 3,0 | 1,8 | −0,2 [−1,0; 0,6] | %9 |
| Antoine Griezmann | Atlético Madrid | 90 | 21 | 2,9 | 6,3 | −0,2 [−1,0; 0,6] | %9 |
| Sergio Leonel Agüero del Castillo | Manchester City | 113 | 20 | 2,6 | 5,0 | −0,2 [−1,0; 0,6] | %9 |
| Mohamed Salah | AS Roma | 73 | 14 | 2,7 | 4,4 | −0,2 [−1,0; 0,6] | %9 |

### Çok şutlu oyuncular (tüm veri, ≥ 200 şut, keşifsel)

Daraltılmamış değerler, 100 şut başına. Barcelona arşivi nedeniyle örneklem seçilmiştir; birden çok oyuncuya bakıldığı için tek tek aralıklar kanıt sayılmaz.

| Oyuncu | Şut | SGA | Gol − npxG |
| --- | --- | --- | --- |
| Lionel Andrés Messi Cuccittini | 2583 | 2,9 [1,9; 3,8] | 3,1 [1,8; 4,4] |
| Luis Alberto Suárez Díaz | 628 | −0,1 [−2,1; 1,9] | 2,1 [−0,8; 5,0] |
| Neymar da Silva Santos Junior | 451 | 0,4 [−1,8; 2,6] | −0,4 [−3,4; 2,6] |
| Cristiano Ronaldo dos Santos Aveiro | 390 | −1,0 [−3,0; 1,0] | −0,7 [−3,6; 2,1] |
| Andrés Iniesta Luján | 370 | 0,2 [−1,8; 2,1] | −2,4 [−4,7; −0,0] |
| Thierry Henry | 352 | 1,8 [−0,3; 3,9] | 2,1 [−1,1; 5,3] |
| Vivianne Miedema | 325 | 1,7 [−1,1; 4,4] | 1,9 [−2,1; 5,9] |
| Pedro Eliezer Rodríguez Ledesma | 317 | 1,1 [−1,4; 3,6] | 1,2 [−2,3; 4,7] |
| Xavier Hernández Creus | 316 | 1,1 [−1,0; 3,2] | 2,0 [−1,1; 5,0] |
| Samuel Eto''o Fils | 299 | 0,5 [−2,3; 3,3] | 3,0 [−1,0; 7,1] |
| Kylian Mbappé Lottin | 294 | −0,0 [−2,9; 2,8] | 3,5 [−0,7; 7,7] |
| Antoine Griezmann | 275 | 0,1 [−2,7; 2,9] | 0,7 [−3,2; 4,6] |
| Philippe Coutinho Correia | 254 | −0,5 [−2,8; 1,8] | −1,0 [−4,2; 2,1] |
| Alexis Alejandro Sánchez Sánchez | 239 | 3,0 [−0,1; 6,1] | 2,4 [−1,8; 6,7] |
| Daniel Alves da Silva | 235 | −0,9 [−2,5; 0,7] | 0,7 [−2,1; 3,6] |
| Georgia Stanway | 235 | −1,1 [−3,4; 1,1] | 1,1 [−2,5; 4,8] |
| Ivan Rakitić | 227 | 2,1 [−0,3; 4,4] | 3,7 [0,0; 7,3] |
| Zlatan Ibrahimović | 224 | 1,3 [−1,9; 4,5] | 3,7 [−0,9; 8,2] |
| Harry Kane | 210 | 1,0 [−2,0; 3,9] | 1,7 [−2,5; 5,8] |
| Chloe Kelly | 207 | 0,0 [−2,4; 2,5] | 1,8 [−2,0; 5,6] |
| Ronaldo de Assis Moreira | 204 | 1,8 [−0,9; 4,5] | 0,9 [−3,0; 4,9] |

## S5. En çok gol önleyen kaleciler (2015/16)

En az 60 isabetli şut karşılayan 88 kaleci; penaltılar ve kendi kalesine goller hariç. Yarıya bölme güvenilirliği −0,09 [−0,25; 0,07]. Rastgele bir kaleci için ilk 10 olasılığı %11 olurdu.

| Metrik | Şut başına gürültü (σ) | Gerçek kaleci farkı (τ) | Güvenilirlik 0,50 için şut |
| --- | --- | --- | --- |
| npxGOT − yenilen gol | 0,312 | 0,0128 [0,0000; 0,0229] | 592 [184; belirsiz] |

| Kaleci | İsabetli şut | Yenilen gol | Önlenen gol | Daraltılmış, 100 şutta | İlk 10 olasılığı |
| --- | --- | --- | --- | --- | --- |
| Samir Handanovič | 140 | 28 | 11,9 | 1,3 [−1,0; 3,5] | %55 |
| Keylor Navas Gamboa | 118 | 27 | 6,7 | 0,6 [−1,7; 2,9] | %32 |
| Heurelho da Silva Gomes | 165 | 43 | 6,0 | 0,5 [−1,8; 2,7] | %27 |
| Vincent Enyeama | 116 | 22 | 5,6 | 0,4 [−1,9; 2,7] | %28 |
| Jaume Doménech Sánchez | 81 | 18 | 5,0 | 0,4 [−2,0; 2,7] | %26 |
| Łukasz Fabiański | 165 | 44 | 5,1 | 0,3 [−1,9; 2,6] | %24 |
| Vicente Guaita Panadero | 182 | 58 | 5,1 | 0,3 [−1,9; 2,5] | %23 |
| Antonio Mirante | 132 | 34 | 4,7 | 0,3 [−2,0; 2,6] | %23 |
| David de Gea Quintana | 110 | 28 | 4,4 | 0,3 [−2,0; 2,6] | %22 |
| Emiliano Viviano | 185 | 49 | 4,0 | 0,2 [−2,0; 2,4] | %20 |
