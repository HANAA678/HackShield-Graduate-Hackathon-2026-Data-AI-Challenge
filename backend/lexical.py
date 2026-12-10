"""BM25+ local ; moteur externe préféré s'il est installé."""
from collections import Counter
from math import log
from importlib.metadata import version
try:
    from rank_bm25 import BM25Plus
except ImportError:
    class BM25Plus:
        def __init__(self, corpus, k1=1.5, b=0.75, delta=1):
            self.freqs = [Counter(doc) for doc in corpus]
            self.lengths = [sum(f.values()) for f in self.freqs]
            self.avg = sum(self.lengths) / len(self.lengths) if self.lengths else 0
            self.k1, self.b, self.delta = k1, b, delta
            df = Counter(t for f in self.freqs for t in f)
            self.idf = {t: log((len(corpus) + 1) / n) for t, n in df.items()}

        def get_scores(self, query):
            scores = []
            for freq, length in zip(self.freqs, self.lengths):
                norm = self.k1 * (1 - self.b + self.b * length / self.avg) if self.avg else self.k1
                scores.append(sum(self.idf[t] * (self.delta + freq[t] * (self.k1 + 1) / (norm + freq[t]))
                                  for t in query if t in self.idf))
            return scores

    def engine():
        return "BM25+ local v1 (fallback)"
else:
    def engine():
        return "rank_bm25 " + version("rank_bm25")
