"""Estimate the share of extraction records written in English from two surface signals.

- no_vietnamese_chars: no character specific to Vietnamese (misses English sentences with Vietnamese names);
- english_function_words: at least three occurrences of English function words.

Usage: uv run python analyze_language.py     Output: results_language.json
"""
import json
import os
import re
import unicodedata

import core

VIETNAMESE = re.compile(r"[ăâđêôơưàảãáạằẳẵắặầẩẫấậèẻẽéẹềểễếệìỉĩíịòỏõóọồổỗốộờởỡớợùủũúụừửữứựỳỷỹýỵ]")
ENGLISH = re.compile(r"\b(the|and|of|is|are|was|were|with|for|that|to|in|by|from|has|have|it)\b")


def main():
    results = {}
    for dataset in core.DATASETS:
        with open(os.path.join(core.CACHE, "extractions", dataset + ".json"), encoding="utf-8") as f:
            texts = [text for _, text in json.load(f)]
        plain = sum(not VIETNAMESE.search(unicodedata.normalize("NFC", t).lower()) for t in texts)
        english = sum(len(ENGLISH.findall(t.lower())) >= 3 for t in texts)
        results[dataset] = {"n_records": len(texts), "no_vietnamese_chars": plain,
                            "pct_no_vietnamese_chars": 100 * plain / len(texts), "english_function_words": english,
                            "pct_english_function_words": 100 * english / len(texts)}
        print(dataset, results[dataset])
    with open(os.path.join(core.HERE, "results_language.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
