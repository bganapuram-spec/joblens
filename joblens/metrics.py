"""Scores one answer against its label: exact match, or F1 for lists."""

from joblens.schema import JobExtraction


# Skill normalization
SKILL_ALIASES = {
    "js": "javascript",
    "ts": "typescript",
    "k8s": "kubernetes",
    "golang": "go",
    "postgres": "postgresql",
    "node": "node.js",
    "nodejs": "node.js",
    "react.js": "react",
    "reactjs": "react",
    "amazon web services": "aws",
    "gcp": "google cloud",
    "py": "python",
    "ml": "machine learning",
}


def norm_skill(x: str) -> str:
    s = x.lower().strip()
    return SKILL_ALIASES.get(s, s)


# F1 score for set-based fields
def set_f1(pred: set, gold: set) -> float:
    if not pred and not gold:
        return 1.0

    if not pred or not gold:
        return 0.0

    tp = len(pred & gold)

    if tp == 0:
        return 0.0

    precision = tp / len(pred)
    recall = tp / len(gold)

    return 2 * precision * recall / (precision + recall)


# Exact match for individual fields
def exact_match(pred, gold) -> float:
    return float(pred == gold)


# Evaluate an entire job extraction
def evaluate(pred: JobExtraction, gold: JobExtraction) -> dict:
    scores = {}

    scalar_fields = [
        "title",
        "seniority",
        "min_yoe",
        "new_grad_eligible",
        "visa_sponsorship",
        "work_mode",
        "salary_min",
        "salary_max",
    ]

    for field in scalar_fields:
        scores[field] = exact_match(
            getattr(pred, field),
            getattr(gold, field)
        )

    scores["required_skills"] = set_f1(
        {norm_skill(x) for x in pred.required_skills},
        {norm_skill(x) for x in gold.required_skills}
    )

    scores["locations"] = set_f1(
        {x.lower().strip() for x in pred.locations},
        {x.lower().strip() for x in gold.locations}
    )

    scores["overall"] = sum(scores.values()) / len(scores)

    return scores
