"""StatsBomb koordinatları (120x80) ile metre (105x68) arasındaki geometri.

Dönüşüm saha çizgilerini sabit tutan parçalı doğrusal bir eşlemedir. Tek bir ölçek
katsayısı 8 birimlik kaleyi 7,32 m yerine 6,80 m yapardı.
"""
import numpy as np

GOAL_X, GOAL_Y = 120.0, 40.0
GOAL_WIDTH, GOAL_HEIGHT = 7.32, 2.44
CROSSBAR = 8 / 3  # 8 ft, yarda cinsinden

# Kale çizgisine uzaklık: çizgi, altı pas, penaltı noktası, ceza sahası, orta saha, diğer kale
_X_UNITS = [0, 6, 12, 18, 60, 102, 108, 114, 120]
_X_METRES = [0, 5.5, 11, 16.5, 52.5, 88.5, 94, 99.5, 105]
# Orta eksene uzaklık: eksen, direk, altı pas, ceza sahası, taç çizgisi
_Y_UNITS = [0, 4, 10, 22, 40]
_Y_METRES = [0, 3.66, 9.16, 20.16, 34]

ON_LINE_X = 119.5
MIN_RUN = 1.0
Y_STEP = 0.25  # metre


def dx_metres(x):
    """Kale çizgisine metre cinsinden uzaklık."""
    return np.interp(GOAL_X - np.asarray(x, float), _X_UNITS, _X_METRES)


def dy_metres(y):
    """Kale merkezinden metre cinsinden işaretli yatay sapma."""
    offset = np.asarray(y, float) - GOAL_Y
    size = np.abs(offset)
    inside = np.interp(size, _Y_UNITS, _Y_METRES)
    # Taç çizgisinin dışı da ölçeklensin; np.interp uçta sabitler
    outside = _Y_METRES[-1] + (size - _Y_UNITS[-1]) * 0.9144
    return np.sign(offset) * np.where(size > _Y_UNITS[-1], outside, inside)


def dz_metres(z):
    return np.asarray(z, float) * GOAL_HEIGHT / CROSSBAR


def goal_angle(dx, dy):
    """İki direk arasındaki görünür açı (radyan). dx, dy metre."""
    dx, dy = np.asarray(dx, float), np.asarray(dy, float)
    return np.arctan2(GOAL_WIDTH * dx, dx**2 + dy**2 - (GOAL_WIDTH / 2) ** 2)


def project_y(x0, y0, xe, ye):
    """Şutun yatay konumunu kale çizgisine uzatır (StatsBomb birimi).

    Dönüş: (y_star, method). method yalnızca denetim içindir; golü ele verdiği için
    öznitelik olarak kullanılamaz.
      on_line   bitiş zaten çizgide, y aynen alınır
      projected doğrusal uzatma
      short     top 1 birimden az ilerlemiş, yön güvenilmez, y aynen alınır
    """
    x0, y0, xe, ye = (np.asarray(v, float) for v in (x0, y0, xe, ye))
    run = xe - x0
    on_line = xe >= ON_LINE_X
    short = ~on_line & ~(run >= MIN_RUN)
    safe_run = np.where(on_line | short, 1.0, run)
    projected = y0 + (ye - y0) * (GOAL_X - x0) / safe_run
    y_star = np.where(on_line | short, ye, projected)
    return y_star, np.select([on_line, short], ["on_line", "short"], "projected")


def goal_mouth_y(y_star):
    """Kale çizgisindeki yatay konumu metreye çevirir, direklere kırpar ve yuvarlar.

    Yuvarlama zorunludur: goller 0,1 birimlik kayıt ızgarasında kalırken uzatılan kurtarışlar
    ızgara dışı ondalıklar alır. Ağaç modelleri bu hassasiyet farkından golü okuyabiliyor
    (AUC 0,88 yerine 0,92).
    """
    y = np.clip(dy_metres(y_star), -GOAL_WIDTH / 2, GOAL_WIDTH / 2)
    return np.round(y / Y_STEP) * Y_STEP
