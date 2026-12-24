"""Exact BM25 with IDF log(1 + (N - n + 0.5)/(n + 0.5))."""
import collections
import math

import numpy as np


class BM25:
    def __init__(self, documents, k1=1.5, b=0.75):
        self.n = len(documents)
        lengths = np.array([len(tokens) for tokens in documents], dtype=float)
        self.norm = k1 * (1 - b + b * lengths / lengths.mean())
        self.k1 = k1
        self.postings = collections.defaultdict(list)
        for i, tokens in enumerate(documents):
            for word, count in collections.Counter(tokens).items():
                self.postings[word].append((i, count))

    def scores(self, query):
        out = np.zeros(self.n)
        for word in query:
            postings = self.postings.get(word)
            if not postings:
                continue
            docs = np.array([x[0] for x in postings])
            tf = np.array([x[1] for x in postings], dtype=float)
            idf = math.log(1 + (self.n - len(postings) + 0.5) / (len(postings) + 0.5))
            out[docs] += idf * tf * (self.k1 + 1) / (tf + self.norm[docs])
        return out
