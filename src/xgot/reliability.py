"""Oyuncu metriklerinin güvenilirliği: varyans bileşenleri, yarıya bölme ve daraltma."""
import numpy as np
import pandas as pd
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize

from .evaluate import logit, sigmoid


def _group_stats(values, groups):
    g = pd.Series(np.asarray(values, float)).groupby(np.asarray(groups))
    n = g.size()
    keep = n >= 2  # tek şutlu oyuncunun kendi gürültüsü ölçülemez
    return n[keep].to_numpy(float), g.mean()[keep].to_numpy(), g.var(ddof=1)[keep].to_numpy()


def variance_components(values, groups) -> dict:
    """Tek yönlü rastgele etki modeli; moment kestiricisi.

    Her oyuncunun gürültüsü kendi şutlarından ölçülür. Ortak gürültü varsayımı burada yanlıştır:
    az şut çeken savunmacıların gürültüsü düşüktür ve bu, tau'yu yapay olarak sıfıra iter.
    tau: gruplar arası gerçek fark, sigma: şut başına gürültü (şut ağırlıklı),
    n_star: güvenilirliğin 0,50 olduğu şut sayısı (sigma² / tau²).
    """
    return _components(*_group_stats(values, groups))


def _components(n, mean, var, w=None) -> dict:
    w = np.ones_like(n) if w is None else w
    total = (w * n).sum()
    grand = (w * n * mean).sum() / total
    between = (w * n * (mean - grand) ** 2).sum() - (w * var * (1 - n / total)).sum()
    tau2 = between / (total - (w * n**2).sum() / total)
    sigma2 = (w * n * var).sum() / total
    return {"mu": grand, "sigma": sigma2**0.5, "tau2": tau2, "tau": max(tau2, 0) ** 0.5,
            "n_star": sigma2 / tau2 if tau2 > 0 else np.inf}


def bootstrap_components(values, groups, n: int = 2000, seed: int = 0) -> pd.DataFrame:
    """Grupları (oyuncuları) yerine koyarak örnekler."""
    stats = _group_stats(values, groups)
    k, rng = len(stats[0]), np.random.default_rng(seed)
    weights = rng.multinomial(k, np.full(k, 1 / k), n).astype(float)
    return pd.DataFrame([_components(*stats, w) for w in weights])


def half_means(df, metrics, min_shots: int, splits: int = 200, seed: int = 0) -> tuple[dict, pd.Index]:
    """Her tekrarda oyuncunun MAÇLARINI rastgele ikiye böler; {metrik: (tekrar, oyuncu, 2)}."""
    d = df[df.groupby("player_id")["player_id"].transform("size") >= min_shots]
    player, index = pd.factorize(d["player_id"], sort=True)
    match = d.groupby(["player_id", "match_id"]).ngroup().to_numpy()
    owner = pd.Series(player).groupby(match).first().to_numpy()
    rng, k = np.random.default_rng(seed), len(index)
    out = {m: np.empty((splits, k, 2)) for m in metrics}
    for s in range(splits):
        # Oyuncu içinde rastgele sıradaki maçlar dönüşümlü olarak iki yarıya dağıtılır
        order = np.lexsort((rng.random(len(owner)), owner))
        start = np.r_[0, np.flatnonzero(np.diff(owner[order])) + 1]
        rank = np.arange(len(owner)) - np.repeat(start, np.diff(np.r_[start, len(owner)]))
        side = np.empty(len(owner), int)
        side[order] = rank % 2
        cell = player * 2 + side[match]
        count = np.bincount(cell, minlength=2 * k)
        for m in metrics:
            with np.errstate(invalid="ignore"):
                out[m][s] = (np.bincount(cell, d[m], 2 * k) / count).reshape(k, 2)
    return out, index


def weighted_corr(a, b, w):
    """Son eksen oyuncu; eksik yarısı olan oyuncu o tekrarda sayılmaz."""
    w = np.where(np.isnan(a) | np.isnan(b), 0.0, w)
    a, b = np.nan_to_num(a), np.nan_to_num(b)
    total = w.sum(-1, keepdims=True)
    da, db = a - (w * a).sum(-1, keepdims=True) / total, b - (w * b).sum(-1, keepdims=True) / total
    return (w * da * db).sum(-1) / np.sqrt((w * da**2).sum(-1) * (w * db**2).sum(-1))


def split_corr(x, y, w=None) -> float:
    """x'in bir yarısı ile y'nin diğer yarısı arasındaki korelasyon; iki yön ve tüm tekrarların ortalaması."""
    w = np.ones(x.shape[1]) if w is None else w
    return float((weighted_corr(x[..., 0], y[..., 1], w) + weighted_corr(x[..., 1], y[..., 0], w)).mean() / 2)


def bootstrap_split(pairs: dict, n: int = 1000, seed: int = 0) -> pd.DataFrame:
    """pairs: {ad: (x, y)}. Aynı oyuncu örneklemi tüm çiftlerde kullanılır; farklar eşleşmiştir."""
    k = next(iter(pairs.values()))[0].shape[1]
    weights = np.random.default_rng(seed).multinomial(k, np.full(k, 1 / k), n).astype(float)
    return pd.DataFrame([{name: split_corr(x[:40], y[:40], w) for name, (x, y) in pairs.items()} for w in weights])


def shrink(values, groups, comp: dict) -> pd.DataFrame:
    """Empirical Bayes: ortalamaya daraltılmış tahmin ve sonsal standart sapma."""
    g = pd.Series(np.asarray(values, float)).groupby(np.asarray(groups))
    n = g.size()
    weight = n / (n + comp["n_star"])
    return pd.DataFrame({"n": n, "raw": g.mean(), "total": g.sum(),
                         "eb": comp["mu"] + weight * (g.mean() - comp["mu"]),
                         "sd": comp["tau"] * np.sqrt(1 - weight)})


def top_probability(table: pd.DataFrame, k: int = 10, draws: int = 20000, seed: int = 0) -> pd.Series:
    """Oyuncunun gerçekten ilk k içinde olma olasılığı."""
    rng = np.random.default_rng(seed)
    sample = rng.normal(table["eb"].to_numpy(), table["sd"].to_numpy(), (draws, len(table)))
    cut = np.partition(sample, -k, axis=1)[:, -k][:, None]
    return pd.Series((sample >= cut).mean(0), table.index)


class CrossedLogit:
    """gol ~ offset(logit p) + sabit + şutör + kaleci; varyanslar Laplace yaklaşımıyla kestirilir."""

    def __init__(self, y, p, shooter, keeper):
        self.y, self.offset = np.asarray(y, float), logit(p)
        s, self.shooters = pd.factorize(np.asarray(shooter), sort=True)
        k, self.keepers = pd.factorize(np.asarray(keeper), sort=True)
        self.a, self.b, rows = len(self.shooters), len(self.keepers), np.arange(len(self.y))
        ones = np.ones(len(rows))
        self.x = sparse.hstack([sparse.csr_matrix(ones[:, None]), sparse.csr_matrix((ones, (rows, s))),
                                sparse.csr_matrix((ones, (rows, k)))]).tocsr()

    def solve(self, sd_shooter, sd_keeper):
        prior = np.r_[1e-6, np.full(self.a, sd_shooter**-2.0), np.full(self.b, sd_keeper**-2.0)]
        u = np.zeros(len(prior))
        for _ in range(30):
            mu = sigmoid(self.offset + self.x @ u)
            hess = (self.x.T @ sparse.diags(mu * (1 - mu)) @ self.x).toarray()
            hess[np.diag_indices_from(hess)] += prior
            factor = cho_factor(hess, lower=True)
            step = cho_solve(factor, self.x.T @ (self.y - mu) - prior * u)
            u += step
            if np.abs(step).max() < 1e-6:
                break
        eta = self.offset + self.x @ u
        ll = (self.y * eta - np.logaddexp(0, eta)).sum() - (prior * u**2).sum() / 2
        ll += np.log(prior[1:]).sum() / 2 - np.log(np.diag(factor[0])).sum()
        return ll, u, factor

    def fit(self):
        """sd değerlerini ve her birinin sıfır olduğu modele göre olabilirlik oranını (LR) hesaplar."""
        zero = 1e-3
        loss = lambda w: -self.solve(*np.exp(w))[0]
        best = minimize(loss, np.log([0.15, 0.15]), method="Nelder-Mead", options={"xatol": 0.03, "fatol": 0.02},
                        bounds=[(np.log(zero), 1)] * 2)
        self.sd_shooter, self.sd_keeper = np.exp(best.x)
        one = lambda f: -minimize(f, np.log(0.15), method="Nelder-Mead", options={"xatol": 0.05, "fatol": 0.02}, bounds=[(np.log(zero), 1)]).fun
        self.lr_shooter = 2 * (-best.fun - one(lambda w: loss([np.log(zero), w[0]])))
        self.lr_keeper = 2 * (-best.fun - one(lambda w: loss([w[0], np.log(zero)])))
        _, self.u, factor = self.solve(self.sd_shooter, self.sd_keeper)
        self.se = np.sqrt(np.diag(cho_solve(factor, np.eye(len(self.u)))))
        return self
