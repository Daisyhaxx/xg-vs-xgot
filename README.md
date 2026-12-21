# xg-vs-xgot

*Is finishing a skill or luck? Calibrated xG and xGOT models built on StatsBomb open data.*

Futbolda bitiricilik çoğunlukla Gol − xG farkıyla ölçülür. Bu proje, şut öncesi (npxG) ve şut sonrası (npxGOT) iki model kurarak aradaki farkın bitiriciliği daha güvenilir ölçüp ölçmediğini sınar.

**Durum:** Modeller ile oyuncu ve kaleci analizleri tamamlandı. Web arayüzü ve sonuç raporu sırada.

## İlk bulgular

- **Ana hipotez desteklenmedi.** Dört ligin 2015/16 sezonunda SGA'nın (npxGOT − npxG) Gol − npxG'den daha güvenilir olduğu gösterilemedi. Güvenilirlik farkı 0,05, %95 aralık −0,04 ile 0,15.
- **Tek sezon bitiriciyi ayırt etmeye yetmiyor.** İki metrikte de oyuncunun bir yarı sezonu diğerini neredeyse hiç öngörmüyor.
- **Çok büyük örneklemde fark görülebiliyor.** 2.583 şutu olan Messi, 100 şutta npxG'nin yaklaşık 3 gol üzerinde (keşifsel).

## Kurulum

[uv](https://docs.astral.sh/uv/) ve Python 3.12 veya üstü gerekir.

```
uv sync
uv run python -m xgot.download        # sabit commit, yaklaşık 1,1 GB; yarıda kalırsa devam eder
uv run python -m xgot.shots           # data/processed/*.parquet
uv run python -m xgot.coverage        # rapor/veri-denetimi.md
uv run python -m xgot.npxg select     # yalnızca geliştirme maçlarında model seçimi
uv run python -m xgot.npxg evaluate   # ayrılmış test maçları
uv run python -m xgot.npxgot select   # aynı iki adım npxGOT için
uv run python -m xgot.npxgot evaluate
uv run python -m xgot.players         # oyuncu ve kaleci analizleri
uv run pytest
```

## Veri sızıntısına karşı önlemler

- StatsBomb, kurtarılan şutlarda bitiş noktasını kale çizgisinde değil, topun durdurulduğu yerde kaydeder. Bitiş x'i golü neredeyse tek başına ele verdiği için modele giremez.
- Yatay konum kale çizgisine uzatılır, direklere kırpılır ve 0,25 m adımla yuvarlanır. Yuvarlanmazsa model golü ondalık hassasiyetinden okuyabilir.
- Model girdileri yalnızca `xgot.features.select` ile alınır; izinsiz sütunlar hata verir.

## Belgeler

- [Ön rapor](<rapor/xG vs xGOT Proje Ön Raporu v2.pdf>): kapsam, yöntem ve takvim
- [Veri denetimi](rapor/veri-denetimi.md): kapsam ve kalite tabloları
- [npxG sonuçları](rapor/npxg-sonuclari.md): test ölçümleri, kalibrasyon ve model karşılaştırması
- [npxGOT sonuçları](rapor/npxgot-sonuclari.md): test ölçümleri, karar noktası ve SGA duyarlılığı
- [Oyuncu ve kaleci analizleri](rapor/oyuncu-analizleri.md): güvenilirlik, ayrıştırma ve belirsizlikli sıralamalar

## Veri kaynağı ve lisans

<img src="rapor/img/statsbomb-logo.png" alt="StatsBomb" width="320">

Veri kaynağı: [StatsBomb Open Data](https://github.com/statsbomb/open-data).

Kod [MIT lisansı](LICENSE) altındadır. Bu lisans veriyi kapsamaz. Veri, [StatsBomb kullanıcı sözleşmesine](https://github.com/statsbomb/open-data/blob/master/LICENSE.pdf) tabidir: ham veri yeniden dağıtılamaz, veri ve ondan türetilen analizler ticari olarak kullanılamaz. Bu yüzden `data/` klasörü depoda yer almaz.
