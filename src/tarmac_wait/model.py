"""The three methods. Each one gives the chance of takeoff within some minutes for every case."""
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression

from .line import FACTS

SEED = 20270106
MAIN = (15, 30, 60)
HORIZONS = (5, 10, 15, 20, 30, 45, 60, 90, 120)


def took_off(q, h):
    return ((q.left <= h) & ~q.back).to_numpy()


class AirportRecord:
    """The past share at the same airport and mark, pulled toward the share at the mark with a weight of 50 cases."""

    def fit(self, q, horizons=MAIN):
        self.t = {}
        for h in horizons:
            g = q.assign(y=took_off(q, h))
            every = g.groupby("mark").y.mean()
            c = g.groupby(["airport", "mark"]).y.agg(["sum", "size"])
            m = c.index.get_level_values("mark")
            self.t[h] = ((c["sum"] + 50 * every.reindex(m).to_numpy()) / (c["size"] + 50)).rename("p"), every
        return self

    def chance(self, q, h):
        t, every = self.t[h]
        p = q[["airport", "mark"]].merge(t.reset_index(), how="left", on=["airport", "mark"]).p.to_numpy()
        return np.where(np.isnan(p), q.mark.map(every).to_numpy(), p)


class QueueRule:
    """Flights ahead divided by recent takeoffs, turned into a chance with past data at the same mark."""

    def fit(self, q, horizons=MAIN):
        self.t = {(h, m): IsotonicRegression(increasing=False, out_of_bounds="clip").fit(g.clear, took_off(g, h)) for h in horizons for m, g in q.groupby("mark")}
        return self

    def chance(self, q, h):
        p = np.zeros(len(q))
        for m in q.mark.unique():
            s = (q.mark == m).to_numpy()
            p[s] = self.t[h, m].predict(q.clear.to_numpy()[s])
        return p


class Model:
    """Gradient boosted trees on every fact, one per horizon."""

    def __init__(self, **settings):
        self.settings = {"max_iter": 600, "learning_rate": 0.06, "max_leaf_nodes": 63, "min_samples_leaf": 200, "l2_regularization": 1.0} | settings

    def table(self, q):
        x = q[FACTS].to_numpy("float32")
        codes = [np.array([c.get(v, np.nan) for v in q[k]], dtype="float32") for k, c in self.codes.items()]
        return np.column_stack([x, *codes])

    def fit(self, q, horizons=MAIN):
        self.codes = {k: {v: i for i, v in enumerate(sorted(q[k].unique()))} for k in ("airport", "airline")}
        x, n = self.table(q), len(FACTS)
        self.t = {h: HistGradientBoostingClassifier(categorical_features=[n, n + 1], early_stopping=False, random_state=SEED, **self.settings).fit(x, took_off(q, h)) for h in horizons}
        return self

    def chances(self, q):
        """One column per horizon. A longer horizon never has a lower chance."""
        x = self.table(q)
        return np.maximum.accumulate(np.column_stack([self.t[h].predict_proba(x)[:, 1] for h in sorted(self.t)]), axis=1)


def minutes_until(p, share, horizons=HORIZONS):
    """The minute at which the chance of takeoff reaches this share, by a straight line between horizons. Not reached gives NaN."""
    p = np.column_stack([np.zeros(len(p)), p])
    h = np.array([0, *horizons], float)
    k = (p >= share).argmax(axis=1)
    hit = (p >= share).any(axis=1)
    j = np.maximum(k, 1)
    r = np.arange(len(p))
    a, b = p[r, j - 1], p[r, j]
    return np.where(hit, h[j - 1] + (share - a) / np.maximum(b - a, 1e-9) * (h[j] - h[j - 1]), np.nan)
