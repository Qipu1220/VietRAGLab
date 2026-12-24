"""Explicit retrieval-only research matrices, independent of artifact discovery."""

from dataclasses import asdict, dataclass
from itertools import combinations

DATASETS = (
    "CSConDa", "EduCoQA", "VlogQA", "ViRe4MRC", "ViRHE4QA", "ALQAC",
    "ZaloLegalQA", "ViNewsQA", "ViMedAQA", "UIT-ViQuAD",
)
MODELS = ("e5", "openai", "aiteamvn", "jina")
REPRESENTATIONS = ("raw", "extraction", "anchors")
QUERY_MODES = ("original", "reformulated")
LEXICAL_LANES = (None, "bm25")
MATRIX_VERSION = "cross-product-v3"


def nonempty_subsets(values):
    return [subset for size in range(1, len(values) + 1) for subset in combinations(values, size)]


@dataclass(frozen=True)
class Method:
    id: str
    plan: str
    models: tuple[str, ...]
    representations: tuple[str, ...] = ("raw",)
    query_mode: str = "original"
    lexical: str | None = "bm25"
    fusion: str = "alpha"
    factors: tuple[str, ...] = ()
    datasets: tuple[str, ...] = DATASETS
    rationale: str = ""

    def to_dict(self):
        value = asdict(self)
        for key, item in value.items():
            if isinstance(item, tuple):
                value[key] = list(item)
        value["model_weights"] = [1 / len(self.models)] * len(self.models) if self.models else []
        value["representation_weights"] = dict.fromkeys(
            self.representations, 1 / len(self.representations))
        value["dense_weight"] = .7 if self.lexical and self.models else 1 if self.models else 0
        value["lexical_weight"] = .3 if self.lexical and self.models else 0 if self.models else 1
        value["bm25_weight"] = value["lexical_weight"] if self.lexical == "bm25" else 0
        value["tfidf_weight"] = value["lexical_weight"] if self.lexical == "tfidf" else 0
        value["reranker"] = None
        return value


def paper_methods(*, champions: bool = True) -> list[Method]:
    result = [Method("p1-bm25", "paper", (), fusion="none", rationale="Lexical reference")]
    for model in MODELS:
        result.extend([
            Method(f"p1-{model}-dense", "paper", (model,), lexical=None, fusion="none",
                   rationale="Single-model dense reference"),
            Method(f"p1-{model}-bm25", "paper", (model,),
                   rationale="Single-model paper alpha hybrid; E5 is the fixed ablation control"),
        ])
    if champions:
        for model, lexical, fusion, datasets, rationale in (
            ("e5", "tfidf", "alpha", ("EduCoQA",), "Published R@10 winner"),
            ("jina", "tfidf", "alpha", ("CSConDa", "ZaloLegalQA"), "Published R@10 winner/tie"),
            ("bge-m3", "bm25", "alpha", ("ALQAC", "ViRe4MRC"), "Published P@1/MRR/nDCG or R@20 winner"),
            ("embeddinggemma", "bm25", "alpha", ("ALQAC", "ViMedAQA"), "Published R@10/R@20 winner"),
            ("embeddinggemma", "tfidf", "alpha", ("ViMedAQA",), "Published R@20 tie"),
            ("snowflake", "bm25", "alpha", ("VlogQA",), "Published R@10 winner"),
            ("jina", "bm25", "rrf", ("VlogQA",), "Published P@1/R@20 winner"),
            ("aiteamvn", "bm25", "rrf", ("ViRe4MRC",), "Published P@1 tie"),
        ):
            result.append(Method(f"p1-{model}-{lexical}-{fusion}", "paper", (model,),
                                 lexical=lexical, fusion=fusion, datasets=datasets, rationale=rationale))
    return result


def methods(*, champions: bool = True) -> list[Method]:
    """Partition the complete product without repeating the Plan 1 controls.

    Plan 2: one dense model and one representation (both query/lexical modes).
    Plan 3: at least two dense models or at least two representations.
    BM25-only is shared across model/representation settings, once per query mode.
    """
    result = paper_methods(champions=champions)
    result.append(Method("p2-bm25-reformulated", "individual", (),
                         query_mode="reformulated", fusion="none", factors=("Q",),
                         rationale="Shared reformulated-query lexical control"))
    individual, combined = [], []
    for models in nonempty_subsets(MODELS):
        for arms in nonempty_subsets(REPRESENTATIONS):
            is_individual = len(models) == 1 and len(arms) == 1
            plan, prefix = ("individual", "p2") if is_individual else ("combinations", "p3")
            for query_mode in QUERY_MODES:
                for lexical in LEXICAL_LANES:
                    if is_individual and arms == ("raw",) and query_mode == "original":
                        continue  # eight exact single-model controls already live in Plan 1
                    factors = tuple(f for enabled, f in (
                        (query_mode == "reformulated", "Q"), ("extraction" in arms, "E"),
                        ("anchors" in arms, "A"), (len(models) > 1, "M"),
                        ("raw" in arms and len(arms) > 1, "R")) if enabled)
                    lane = lexical or "dense"
                    item = Method(
                        f"{prefix}-{'-'.join(models)}-{'-'.join(arms)}-{query_mode}-{lane}",
                        plan, models, arms, query_mode, lexical,
                        "alpha" if lexical else "none", factors=factors,
                        rationale="Independent model/representation cell" if is_individual else
                        "Complete model-subset/representation-subset combination cell")
                    (individual if is_individual else combined).append(item)
    return result + individual + combined


def build_matrix(config: dict) -> list[dict]:
    if config.get("matrix_version", MATRIX_VERSION) != MATRIX_VERSION:
        raise ValueError("unsupported matrix_version; preserve the old manifest and use a new campaign_id")
    selected = config.get("datasets", list(DATASETS))
    if not selected or len(set(selected)) != len(selected) or set(selected) - set(DATASETS):
        raise ValueError("datasets must be an explicit non-empty subset of the 10 active datasets")
    if config.get("reranker") is not None:
        raise ValueError("this campaign is explicitly retrieval-only")
    rows = []
    for method in methods(champions=config.get("paper_champions", True)):
        for dataset in selected:
            if dataset in method.datasets:
                rows.append({**method.to_dict(), "dataset": dataset})
    return rows
