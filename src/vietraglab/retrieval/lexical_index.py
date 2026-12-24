"""Prepared lexical indexes for independent query timing on a frozen corpus."""

import math
from collections import Counter, defaultdict

import numpy as np

from .bm25 import tokenize


class LexicalIndex:
    """Local regex tokenization; declare differences from the paper explicitly."""

    def __init__(self, contexts, *, kind="bm25", k1=1.5, b=.75):
        if kind not in {"bm25", "tfidf"} or k1 <= 0 or not 0 <= b <= 1:
            raise ValueError("invalid lexical index configuration")
        self.kind, self.k1, self.b = kind, k1, b
        self.postings = defaultdict(list)
        self.lengths = []
        for position, text in enumerate(contexts):
            tokens = tokenize(text)
            self.lengths.append(len(tokens))
            for term, count in Counter(tokens).items():
                self.postings[term].append((position, count))
        if not self.lengths:
            raise ValueError("lexical index requires a non-empty corpus")
        self.size = len(self.lengths)
        self.average = max(sum(self.lengths) / self.size, 1e-12)
        self.idf = {}
        self.norms = np.zeros(self.size)
        for term, postings in self.postings.items():
            df = len(postings)
            self.idf[term] = (math.log(1 + (self.size - df + .5) / (df + .5))
                              if kind == "bm25" else math.log((1 + self.size) / (1 + df)) + 1)
            if kind == "tfidf":
                for position, count in postings:
                    self.norms[position] += (count * self.idf[term]) ** 2
        self.norms = np.sqrt(self.norms)

    def score(self, question):
        scores = np.zeros(self.size, dtype=np.float64)
        query = Counter(tokenize(question))
        query_norm = math.sqrt(sum((count * self.idf[t]) ** 2
                                  for t, count in query.items() if t in self.idf))
        for term, qcount in query.items():
            for position, count in self.postings.get(term, ()):
                if self.kind == "bm25":
                    norm = 1 - self.b + self.b * self.lengths[position] / self.average
                    scores[position] += qcount * self.idf[term] * count * (self.k1 + 1) / (count + self.k1 * norm)
                else:
                    scores[position] += qcount * count * self.idf[term] ** 2
        if self.kind == "tfidf":
            denominator = self.norms * query_norm
            np.divide(scores, denominator, out=scores, where=denominator > 0)
        return scores[None, :]
