"""BM25 chính xác với IDF dạng log(1 + (N - n + 0.5)/(n + 0.5))."""
import collections
import math

import numpy as np


class BM25:
    def __init__(self, tai_lieu, k1=1.5, b=0.75):
        self.n = len(tai_lieu)
        dl = np.array([len(t) for t in tai_lieu], dtype=float)
        self.mau = k1 * (1 - b + b * dl / dl.mean())
        self.k1 = k1
        self.post = collections.defaultdict(list)
        for i, t in enumerate(tai_lieu):
            for w, c in collections.Counter(t).items():
                self.post[w].append((i, c))

    def diem(self, truy_van):
        s = np.zeros(self.n)
        for w in truy_van:
            p = self.post.get(w)
            if not p:
                continue
            i = np.array([x[0] for x in p])
            tf = np.array([x[1] for x in p], dtype=float)
            idf = math.log(1 + (self.n - len(p) + 0.5) / (len(p) + 0.5))
            s[i] += idf * tf * (self.k1 + 1) / (tf + self.mau[i])
        return s
