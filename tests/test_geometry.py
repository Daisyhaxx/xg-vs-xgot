import numpy as np
import pytest

from xgot import geometry as geo


def test_kale_genisligi_korunur():
    assert geo.dy_metres(44) - geo.dy_metres(36) == pytest.approx(7.32)


def test_saha_cizgileri():
    assert geo.dx_metres([120, 114, 108, 102, 60, 0]) == pytest.approx([0, 5.5, 11, 16.5, 52.5, 105])
    assert geo.dy_metres([0, 18, 40, 62, 80]) == pytest.approx([-34, -20.16, 0, 20.16, 34])
    assert geo.dz_metres(8 / 3) == pytest.approx(2.44)


def test_aci_kosinus_teoremiyle_ayni():
    dx, dy = np.array([0.5, 2.0, 11.0, 25.0]), np.array([0.0, 1.0, 0.0, -15.0])
    a, b = np.hypot(dx, dy - 3.66), np.hypot(dx, dy + 3.66)
    expected = np.arccos((a**2 + b**2 - 7.32**2) / (2 * a * b))
    assert geo.goal_angle(dx, dy) == pytest.approx(expected)
    assert (geo.goal_angle(dx, dy) > 0).all()


def test_y_uzatma():
    # Yarı yolda 41'de duran, 40'tan çıkan şut çizgide 42'ye ulaşır
    y, m = geo.project_y([100, 100, 118], [40, 40, 40], [110, 120, 118.4], [41, 43, 39])
    assert y == pytest.approx([42, 43, 39])
    assert list(m) == ["projected", "on_line", "short"]


def test_kale_agzi_y_kirpilir_ve_yuvarlanir():
    y = geo.goal_mouth_y([40, 41.37, 60, 20])
    assert y == pytest.approx([0, 1.25, 3.75, -3.75])
