# xg-vs-xgot

**Türkçe** | [English](README.en.md)

*Bitiricilik beceri mi, şans mı? StatsBomb açık verisiyle kalibre edilmiş xG ve xGOT modelleri.*

Futbolda bitiricilik çoğunlukla Gol − xG farkıyla ölçülür. Bu fark vuruş kalitesini, kaleciyi ve şansı birbirine karıştırır. Bu proje, şutun kaleye gittiği yeri de hesaba katan bir modelin bitiriciliği daha güvenilir ölçüp ölçmediğini sınar.

<img src="rapor/img/statsbomb-logo.png" alt="StatsBomb" width="260">

Veri kaynağı: [StatsBomb Open Data](https://github.com/statsbomb/open-data)

## Kısa cevap

**Ana hipotez desteklenmedi.** Şut yerleştirmesini ölçen SGA'nın, bitiriciliği Gol − npxG'den daha güvenilir ölçtüğü gösterilemedi. Güvenilirlik farkı 0,05, %95 aralık −0,04 ile 0,15.

- Bir sezonluk şut sayısı, iki metrikte de iyi bitiriciyi şanslı olandan ayırmaya yetmiyor.
- Çok şutta fark seçilebiliyor: 2.583 şutu olan Messi'nin SGA'sı 100 şutta 2,9 gol. Bu gözlem baştan planlanmadığı için kanıt değil, ipucu sayılır.
- npxG ve npxGOT modelleri, önceden belirlenen başarı ölçütlerinin tamamını ayrılmış test maçlarında karşıladı.

| Terim | Anlamı |
| --- | --- |
| npxG | Penaltı dışı şutun, çekildiği andaki bilgilere göre gol olasılığı |
| npxGOT | Topun kaleye gittiği yer de bilindiğinde gol olasılığı; isabetsiz şutta 0 |
| SGA | npxGOT − npxG; şutörün yerleştirmeyle kattığı değer |

## Veri

3.961 maç ve 101.227 şut işlendi. Penaltı dışı 99.746 şutun 34.255'i isabetli, 10.233'ü gol. Hesaplanan goller, maçların tamamında resmî skorla aynı. Oyuncu analizleri 2015/16 sezonunun tam veya tama yakın dört ligiyle sınırlı: Premier League, La Liga, Serie A ve Ligue 1.

## Model sonuçları

Ölçüm, model seçiminde kullanılmayan 780 maçta yapıldı.

| npxG, 19.347 şut | Log-loss | Brier | AUC | Tahmin / gol |
| --- | ---: | ---: | ---: | ---: |
| Lojistik temel model | 0,2757 | 0,0788 | 0,788 | 0,990 |
| Model-Core (oyuncu konumları yok) | 0,2737 | 0,0785 | 0,792 | 0,991 |
| **Model-360 (oyuncu konumları var)** | **0,2637** | **0,0755** | **0,810** | **0,997** |
| `statsbomb_xg` (referans) | 0,2704 | 0,0763 | 0,800 | 0,934 |

| npxGOT, 6.742 isabetli şut | Log-loss | Brier | AUC | Tahmin / gol |
| --- | ---: | ---: | ---: | ---: |
| Yalnızca npxG | 0,4989 | 0,1644 | 0,774 | 1,010 |
| **npxGOT** | **0,3420** | **0,1079** | **0,908** | **0,999** |

Log-loss ve Brier tahmin hatasını ölçer, düşük olması iyidir. AUC, golleri gol olmayan şutlardan ayırma gücüdür; 1'e yaklaştıkça iyileşir.

Referansla karşılaştırma temkinli okunmalı: projenin modeli aynı veri kümesinin maçlarıyla eğitildi ve bu ona avantaj sağlar.

![Tahmin edilen ve gerçekleşen gol oranları](rapor/img/kalibrasyon.svg)

![Kale bölgelerine göre ortalama npxGOT](rapor/img/kale-agzi.svg)

## Araştırma sorularının yanıtları

### S1. SGA daha güvenilir mi? Gösterilemedi.

Her oyuncunun maçları 200 kez rastgele ikiye bölündü ve iki yarı karşılaştırıldı. 0, yarılar arasında ilişki olmadığını gösterir.

| Örneklem | Oyuncu | SGA | Gol − npxG | Fark |
| --- | ---: | ---: | ---: | ---: |
| **Dört lig, ≥ 50 şut (birincil)** | 189 | 0,03 | −0,02 | 0,05 [−0,04; 0,15] |
| Dört lig, ≥ 30 şut | 428 | 0,01 | −0,02 | 0,04 [−0,02; 0,12] |
| Dört lig, ≥ 80 şut | 54 | 0,06 | 0,07 | −0,01 [−0,17; 0,11] |
| Tüm veri, ≥ 50 şut | 431 | 0,05 | 0,06 | −0,01 [−0,07; 0,07] |

![Yarıya bölme güvenilirliği](rapor/img/guvenilirlik.svg)

Güvenilirliğin 0,50'ye ulaşması için SGA'da yaklaşık 1.900 şut gerektiği kestirildi. %95 aralığın alt ucu 265 şut, üst ucu belirlenemedi. Karşılaştırma için: dört ligde en az 100 şutu olan yalnızca 23 oyuncu var.

![Şut sayısına göre oyuncu SGA'ları](rapor/img/huni.svg)

Bant, beceri farkı hiç olmasa şansın üreteceği yaklaşık %95 aralığıdır; 431 oyuncunun %92,6'sı içinde kalıyor. Messi'nin 100 şut başına SGA'sı 2,9 [1,9; 3,8].

### S2. Fazla goller şutörden mi, kaleciden mi? Ayırt edilemedi.

Beklentinin üstünde gol atan 103 oyuncunun toplam fazlası 206 gol. Bunun 99'u SGA'dan, 107'si Gol − npxGOT'tan geliyor. İkinci kısım kaleciyi, şansı ve model hatasını birlikte içerir. Şutör ve kaleci etkisini birlikte kestiren hiyerarşik modelde ikisi de sıfırdan ayrışmadı.

### S3. En verimli bitiriciler kimler? Kesin sıralama yapılamaz.

Rastgele bir oyuncunun ilk 10'da olma olasılığı zaten %5.

| Oyuncu | Şut | Gol | Toplam SGA | Gol − npxG | İlk 10 olasılığı |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gareth Bale | 81 | 19 | 5,3 | 8,3 | %15 |
| Karim Benzema | 98 | 24 | 4,6 | 4,5 | %13 |
| Zlatan Ibrahimović | 142 | 31 | 4,5 | 8,3 | %13 |
| Gonzalo Higuaín | 179 | 33 | 4,1 | 7,5 | %12 |
| Lionel Messi | 151 | 23 | 3,9 | 2,3 | %11 |

### S4. Kaleci ve savunmacı konumları ne kazandırıyor? Belirgin iyileşme.

npxG'nin log-loss değeri 0,010 düştü [0,008; 0,012]. Bu, basit modelden Model-Core'a geçişin kazancının yaklaşık beş katı.

### S5. En çok gol önleyen kaleciler kimler? Handanovič önde, liste kesin değil.

Rastgele bir kalecinin ilk 10'da olma olasılığı %11. Yarıya bölme güvenilirliği −0,09 [−0,25; 0,07].

| Kaleci | İsabetli şut | Yenilen gol | Önlenen gol | İlk 10 olasılığı |
| --- | ---: | ---: | ---: | ---: |
| Samir Handanovič | 140 | 28 | 11,9 | %55 |
| Keylor Navas | 118 | 27 | 6,7 | %32 |
| Heurelho Gomes | 165 | 43 | 6,0 | %27 |
| Vincent Enyeama | 116 | 22 | 5,6 | %28 |
| Jaume Doménech | 81 | 18 | 5,0 | %26 |

## Öngördüklerimiz ve gerçekleşenler

Modellemeye başlamadan önce bir [proje öncesi öngörü raporu](<rapor/xG vs xGOT Proje Ön Raporu v2.pdf>) hazırladık. [Sonuç raporu](<rapor/xG vs xGOT Proje Sonuç Raporu.pdf>) ortaya çıkanı bu öngörülerle karşılaştırır. Kayıt hassasiyeti sızıntısını proje sırasında bulduk ve ön rapora sonradan ekledik.

**Öngörüldüğü gibi çıkanlar**

| Konu | Öngörü | Gerçekleşen |
| --- | --- | --- |
| Model başarısı | Modeller baştan konan sayısal eşikleri karşılayacak | Tamamı karşılandı |
| Veri sızıntısı | Olasılığı ve etkisi yüksek risk | Doğrulandı ve önlendi; proje sırasında ikinci bir sızıntı bulundu |
| Küçük örneklem | Yüksek risk; kesin sıralamadan kaçınılmalı | Doğrulandı; sıralamalar olasılıkla veriliyor |

**Öngörüden farklı çıkanlar**

| Konu | Öngörü | Gerçekleşen |
| --- | --- | --- |
| Ana hipotez | SGA daha güvenilir olacak | Desteklenmedi |
| Oyuncular arası beceri farkı | Şut başına 0,01–0,03 gol varsayıldı | SGA için 0,004; üst sınır 0,012 |
| Güvenilirlik için gereken şut | SGA için yaklaşık 30–270 | Yaklaşık 1.900; alt sınır 265 |
| Oyuncu konumlarının katkısı | Az olabilir | Belirgin |
| Kalibrasyon yöntemi | Platt veya isotonic gerekebilir | Gerekmedi; ham tahminler kalibre |
| Kadın ve erkek verisi | Birlikte mi ayrı mı, belirsiz | Birlikte eğitim iki grupta da daha iyi |

**Plandan sapmalar:** Wyscout ve Understat karşılaştırmaları yapılmadı. Asist türü, savunma baskısı ve zayıf ayak gibi ikincil sorulara bakılmadı. Kalecinin direğe çeldiği şutları (`Saved to Post`) dışarıda bırakan kontrol de yapılmadı. Web arayüzü henüz tamamlanmadı.

## Veri sızıntısına karşı önlemler

- **Bitiş noktası:** StatsBomb, kurtarılan şutta kale çizgisini değil topun durdurulduğu yeri kaydeder. Bu x değeri golü neredeyse tek başına ele verdiği için modele giremez; yatay konum kale çizgisine uzatılır.
- **Kayıt hassasiyeti:** Uzatılan kurtarışlar ara ondalıklar alırken goller 0,1 birimlik adımlarda kalır. Sızıntıyı sınayan deneme modelinde konumu 0,25 m adımla yuvarlamak AUC'yi 0,918'den 0,879'a indirdi; aradaki fark sızıntıydı. Bu değerler yukarıdaki son modele ait değildir.
- **Denetim:** Model girdileri tek bir yerden alınır, izinsiz sütunlar hata verir. İki sızıntı için de kalıcı test vardır.

## Sınırlılıklar

- **Uzatma yanlılığı:** Kale çizgisinde kaydedilen kurtarışlarda npxGOT'un AUC'si 0,85, diğerlerinde 0,90–0,94. Farkın bir bölümü uzatma yönteminden gelebilir. S1 sonucu yalnızca çizgiye yakın kurtarışlarla da değişmedi.
- **Yükseklik:** Kurtarışlarda kale çizgisindeki yükseklik bilinmiyor. Yükseklik hiç kullanılmadığında ilk 20 bitiricinin beşi değişti.
- **Tek sezon:** Ana sonuçlar 2015/16 ile sınırlı. Küçük bir beceri farkı gözden kaçmış olabilir.
- **Barcelona arşivi:** Verideki 2015/16 dışı La Liga sezonlarında yalnızca Barcelona maçları var. Bu maçlar eğitimden çıkarılınca Messi'nin 100 şut başına SGA'sı 2,9'dan 3,3'e çıktı; dört ligdeki oyuncuların SGA'ları neredeyse aynı kaldı (korelasyon 0,995).
- **Genelleme:** Premier League eğitimden çıkarıldığında model golleri %8 fazla tahmin etti.

## Kurulum

[uv](https://docs.astral.sh/uv/) ve Python 3.12 veya üstü gerekir.

```
uv sync
uv run python -m xgot.download          # sabit commit, yaklaşık 1,1 GB; yarıda kalırsa devam eder
uv run python -m xgot.shots             # şut ve freeze-frame tabloları
uv run python -m xgot.coverage          # veri denetimi
uv run python -m xgot.npxg select       # yalnızca geliştirme maçlarında seçim
uv run python -m xgot.npxg evaluate     # ayrılmış test maçları
uv run python -m xgot.npxgot select
uv run python -m xgot.npxgot evaluate
uv run python -m xgot.players           # oyuncu ve kaleci analizleri
uv run python -m xgot.bias              # Barcelona arşivi kontrolü
uv run python -m xgot.figures           # grafikler
uv run pytest
```

## Lisans

Kod [MIT lisansı](LICENSE) altındadır. Bu lisans veriyi kapsamaz. Veri, [StatsBomb kullanıcı sözleşmesine](https://github.com/statsbomb/open-data/blob/master/LICENSE.pdf) tabidir: ham veri yeniden dağıtılamaz, veri ve ondan türetilen analizler ticari olarak kullanılamaz. Bu yüzden `data/` klasörü depoda yer almaz.
