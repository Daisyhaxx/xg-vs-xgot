"""Olasılık tahminleri için ölçütler ve maç bazlı bootstrap."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score

EPS = 1e-6


def logit(p):
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return np.log(p / (1 - p))


def sigmoid(z):
    return 1 / (1 + np.exp(-z))


def fit_logistic_line(p, y):
    """logit(P) = a + b·logit(p) için (a, b). Hem Platt hem kalibrasyon eğimi bunu kullanır."""
    z, y = logit(p), np.asarray(y, float)

    def loss(w):
        eta = w[0] + w[1] * z
        r = sigmoid(eta) - y
        return np.mean(np.logaddexp(0, eta) - y * eta), np.array([r.mean(), (r * z).mean()])

    return minimize(loss, [0.0, 1.0], jac=True, method="BFGS").x


def ece(y, p, bins: int = 20) -> float:
    """Eşit sayıda şut içeren kutularda beklenen kalibrasyon hatası."""
    g = pd.DataFrame({"y": np.asarray(y, float), "p": p}).groupby(pd.qcut(p, bins, duplicates="drop"), observed=True)
    return float((g.size() * (g["y"].mean() - g["p"].mean()).abs()).sum() / len(p))


def metrics(y, p) -> dict:
    y = np.asarray(y).astype(int)
    return {
        "log_loss": log_loss(y, np.clip(p, EPS, 1 - EPS)), "brier": brier_score_loss(y, p),
        "auc": roc_auc_score(y, p), "slope": fit_logistic_line(p, y)[1],
        "total_ratio": float(np.sum(p) / y.sum()), "ece": ece(y, p),
    }


def bootstrap_diff(y, a, b, groups, n: int = 2000, seed: int = 0) -> dict:
    """a − b kayıp farkı; maçlar yerine koyarak örneklenir. Negatif değer a'nın lehinedir."""
    y, a, b = (np.asarray(v, float) for v in (y, a, b))
    ll = lambda p: -(y * np.log(np.clip(p, EPS, 1)) + (1 - y) * np.log(np.clip(1 - p, EPS, 1)))
    per_shot = pd.DataFrame({"log_loss": ll(a) - ll(b), "brier": (a - y) ** 2 - (b - y) ** 2, "n": 1.0})
    by_match = per_shot.groupby(np.asarray(groups)).sum().to_numpy()
    weights = np.random.default_rng(seed).multinomial(len(by_match), np.full(len(by_match), 1 / len(by_match)), n)
    sums = weights @ by_match
    out = {}
    for i, name in enumerate(("log_loss", "brier")):
        low, high = np.percentile(sums[:, i] / sums[:, 2], [2.5, 97.5])
        out[name] = (float(per_shot[name].mean()), float(low), float(high))
    return out
