import re
from collections import Counter, defaultdict
from functools import lru_cache
from math import exp, log, log1p, sqrt
from random import Random

_TRAINING_EXAMPLES = [
    ("bigbasket grocery produce", "Food"), ("local vegetable market", "Food"),
    ("swiggy food delivery", "Food"), ("restaurant dining", "Food"),
    ("milk dairy store", "Food"), ("groceries supermarket", "Food"),
    ("fresh fruit shop", "Food"), ("cafe meal", "Food"),
    ("indianoil petrol fuel station", "Transport"), ("metro card recharge", "Transport"),
    ("uber ride", "Transport"), ("ola cab trip", "Transport"),
    ("city bus pass", "Transport"), ("car parking", "Transport"),
    ("diesel fuel pump", "Transport"), ("train ticket", "Transport"),
    ("monthly rent apartment", "Housing"), ("home rent payment", "Housing"),
    ("property maintenance", "Housing"), ("society maintenance", "Housing"),
    ("home repair plumber", "Housing"), ("furniture store", "Housing"),
    ("home loan emi", "Housing"), ("rent transfer", "Housing"),
    ("electricity bill", "Utilities"), ("mobile phone bill", "Utilities"),
    ("internet broadband", "Utilities"), ("water bill", "Utilities"),
    ("cooking gas cylinder", "Utilities"), ("wifi bill payment", "Utilities"),
    ("mobile recharge", "Utilities"), ("utility payment", "Utilities"),
    ("movie tickets", "Lifestyle"), ("book store", "Lifestyle"),
    ("clothing fashion", "Lifestyle"), ("gym membership", "Lifestyle"),
    ("streaming subscription", "Lifestyle"), ("travel hotel", "Lifestyle"),
    ("shopping mall", "Lifestyle"), ("beauty salon", "Lifestyle"),
    ("food groceries bigbasket delivery", "Food"), ("food groceries vegetable market", "Food"),
    ("food groceries fruit shop", "Food"), ("food groceries milk dairy", "Food"),
    ("food meal swiggy delivery", "Food"), ("food restaurant dining", "Food"),
    ("food groceries supermarket", "Food"), ("food vegetables local produce", "Food"),
    ("food online grocery", "Food"), ("food snacks bakery", "Food"),
    ("transport petrol fuel indianoil", "Transport"), ("transport fuel petrol pump", "Transport"),
    ("transport commute metro card", "Transport"), ("transport taxi uber ride", "Transport"),
    ("transport taxi ola cab", "Transport"), ("transport city bus pass", "Transport"),
    ("transport diesel fuel station", "Transport"), ("transport train commute ticket", "Transport"),
    ("transport parking toll", "Transport"), ("transport rickshaw fare", "Transport"),
    ("housing rent apartment", "Housing"), ("housing home rent payment", "Housing"),
    ("housing apartment lease", "Housing"), ("housing mortgage home loan", "Housing"),
    ("housing property maintenance", "Housing"), ("housing society fees", "Housing"),
    ("housing plumber repair", "Housing"), ("housing furniture home", "Housing"),
    ("housing landlord rent transfer", "Housing"), ("housing residential maintenance", "Housing"),
    ("utilities electricity bill", "Utilities"), ("utilities mobile phone bill", "Utilities"),
    ("utilities broadband internet bill", "Utilities"), ("utilities water bill", "Utilities"),
    ("utilities cooking gas cylinder", "Utilities"), ("utilities wifi bill payment", "Utilities"),
    ("utilities mobile recharge bill", "Utilities"), ("utilities household power bill", "Utilities"),
    ("utilities municipal service", "Utilities"), ("utilities gas bill", "Utilities"),
    ("lifestyle movie entertainment tickets", "Lifestyle"), ("lifestyle clothing apparel shop", "Lifestyle"),
    ("lifestyle gym fitness membership", "Lifestyle"), ("lifestyle streaming entertainment subscription", "Lifestyle"),
    ("lifestyle travel hotel leisure", "Lifestyle"), ("lifestyle books bookstore leisure", "Lifestyle"),
    ("lifestyle salon beauty service", "Lifestyle"), ("lifestyle shopping mall apparel", "Lifestyle"),
    ("lifestyle concert tickets entertainment", "Lifestyle"), ("lifestyle gaming subscription", "Lifestyle"),
]


def _tokens(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return tokens + [f"{left}_{right}" for left, right in zip(tokens, tokens[1:])]


class _PortableLogisticClassifier:
    def __init__(self) -> None:
        self.classes_: list[str] = []
        self.idf: dict[str, float] = {}
        self.weights: dict[str, dict[str, float]] = {}
        self.bias: dict[str, float] = {}

    def _vectorize(self, text: str) -> dict[str, float]:
        terms = Counter(_tokens(text))
        vector = {term: (1 + log(count)) * self.idf[term] for term, count in terms.items() if term in self.idf}
        norm = sqrt(sum(value * value for value in vector.values())) or 1.0
        return {term: value / norm for term, value in vector.items()}

    def fit(self, texts: list[str], labels: list[str]) -> "_PortableLogisticClassifier":
        self.classes_ = sorted(set(labels))
        document_frequency: Counter[str] = Counter()
        tokenized = [_tokens(text) for text in texts]
        for tokens in tokenized:
            document_frequency.update(set(tokens))
        self.idf = {
            term: log((1 + len(texts)) / (1 + frequency)) + 1
            for term, frequency in document_frequency.items()
        }
        vectors = [self._vectorize(text) for text in texts]
        self.weights = {category: defaultdict(float) for category in self.classes_}
        self.bias = {category: 0.0 for category in self.classes_}
        learning_rate = 0.35
        for _ in range(500):
            weight_gradient = {category: defaultdict(float) for category in self.classes_}
            bias_gradient = {category: 0.0 for category in self.classes_}
            for vector, expected in zip(vectors, labels):
                logits = {
                    category: self.bias[category] + sum(self.weights[category][term] * value for term, value in vector.items())
                    for category in self.classes_
                }
                peak = max(logits.values())
                exponentials = {category: exp(max(-40.0, score - peak)) for category, score in logits.items()}
                denominator = sum(exponentials.values())
                for category in self.classes_:
                    gradient = exponentials[category] / denominator - (1 if category == expected else 0)
                    bias_gradient[category] += gradient
                    for term, value in vector.items():
                        weight_gradient[category][term] += gradient * value
            scale = learning_rate / len(texts)
            for category in self.classes_:
                self.bias[category] -= scale * bias_gradient[category]
                for term in self.idf:
                    weight = self.weights[category][term]
                    self.weights[category][term] -= scale * (weight_gradient[category][term] + 0.01 * weight)
        return self

    def predict_proba(self, texts: list[str]) -> list[list[float]]:
        probabilities = []
        for text in texts:
            vector = self._vectorize(text)
            logits = {
                category: self.bias[category] + sum(self.weights[category][term] * value for term, value in vector.items())
                for category in self.classes_
            }
            peak = max(logits.values())
            exponentials = [exp(max(-40.0, logits[category] - peak)) for category in self.classes_]
            denominator = sum(exponentials)
            probabilities.append([value / denominator for value in exponentials])
        return probabilities


def _fit_classifier(texts: list[str], labels: list[str]):
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline
    except ImportError:
        return _PortableLogisticClassifier().fit(texts, labels)
    model = Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), strip_accents="unicode")),
            ("logistic_regression", LogisticRegression(max_iter=1000, random_state=17)),
        ]
    )
    return model.fit(texts, labels)


@lru_cache(maxsize=1)
def _classifier():
    return _fit_classifier(
        [text for text, _ in _TRAINING_EXAMPLES],
        [label for _, label in _TRAINING_EXAMPLES],
    )


@lru_cache(maxsize=1)
def evaluation_metrics() -> dict:
    texts = [text for text, _ in _TRAINING_EXAMPLES]
    labels = [label for _, label in _TRAINING_EXAMPLES]
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.model_selection import cross_val_predict
        from sklearn.pipeline import Pipeline

        model = Pipeline(
            [
                ("tfidf", TfidfVectorizer(ngram_range=(1, 2), strip_accents="unicode")),
                ("logistic_regression", LogisticRegression(max_iter=1000, random_state=17)),
            ]
        )
        predictions = cross_val_predict(model, texts, labels, cv=4)
        runtime = "scikit-learn"
    except ImportError:
        predictions = [None] * len(texts)
        for fold in range(4):
            train_indices = [index for index in range(len(texts)) if index % 4 != fold]
            test_indices = [index for index in range(len(texts)) if index % 4 == fold]
            model = _fit_classifier(
                [texts[index] for index in train_indices],
                [labels[index] for index in train_indices],
            )
            fold_predictions = model.predict_proba([texts[index] for index in test_indices])
            classes = model.classes_
            for index, scores in zip(test_indices, fold_predictions):
                predictions[index] = classes[max(range(len(scores)), key=scores.__getitem__)]
        runtime = "portable Python fallback (native sklearn unavailable)"
    correct = sum(predicted == actual for predicted, actual in zip(predictions, labels))
    per_class_f1 = []
    for category in sorted(set(labels)):
        true_positive = sum(actual == category and predicted == category for actual, predicted in zip(labels, predictions))
        false_positive = sum(actual != category and predicted == category for actual, predicted in zip(labels, predictions))
        false_negative = sum(actual == category and predicted != category for actual, predicted in zip(labels, predictions))
        denominator = 2 * true_positive + false_positive + false_negative
        per_class_f1.append(2 * true_positive / denominator if denominator else 0.0)
    return {
        "classifier": "TF-IDF + Logistic Regression",
        "evaluation_data": f"{len(_TRAINING_EXAMPLES)} curated, synthetic examples; not a production accuracy estimate",
        "cross_validation": "4-fold stratified",
        "runtime": runtime,
        "accuracy": round(correct / len(labels), 3),
        "weighted_f1": round(sum(per_class_f1) / len(per_class_f1), 3),
    }


def predict_category(merchant: str, note: str | None = None) -> dict:
    text = " ".join(part for part in (merchant, note or "") if part).strip()
    model = _classifier()
    probabilities = model.predict_proba([text])[0]
    index = int(max(range(len(probabilities)), key=probabilities.__getitem__))
    return {
        "category": str(model.classes_[index]),
        "score": round(float(probabilities[index]), 3),
        "evaluation": evaluation_metrics(),
    }


def find_anomalies(expenses: list[dict]) -> dict:
    if len(expenses) < 10:
        return {
            "available": False,
            "message": "At least 10 of your own expenses are needed before anomaly detection runs.",
            "anomalies": [],
        }
    amounts = [[log1p(float(item["amount"]))] for item in expenses]
    try:
        from sklearn.ensemble import IsolationForest

        model = IsolationForest(contamination="auto", random_state=17)
        labels = model.fit_predict(amounts)
        scores = model.decision_function(amounts)
        method = "Scikit-learn Isolation Forest on log-transformed transaction amounts"
    except ImportError:
        labels, scores = _portable_isolation_forest(amounts)
        method = "Portable Isolation Forest on log-transformed transaction amounts"
    anomalies = [
        {
            "id": int(expenses[index]["id"]),
            "score": round(float(scores[index]), 4),
            "merchant": str(expenses[index]["merchant"]),
            "amount": str(expenses[index]["amount"]),
            "spent_on": str(expenses[index]["spent_on"]),
        }
        for index, label in enumerate(labels)
        if label == -1
    ]
    return {
        "available": True,
        "method": method,
        "evaluation": {
            "labelled_metrics": None,
            "note": "Unsupervised detector; there are no labelled personal anomalies to score.",
        },
        "anomalies": sorted(anomalies, key=lambda item: item["score"]),
    }


def _portable_isolation_forest(values: list[list[float]]) -> tuple[list[int], list[float]]:
    count = len(values)
    max_depth = max(1, int(log(count, 2)))
    rng = Random(17)
    trees = []

    def build(samples: list[float], depth: int):
        if len(samples) <= 1 or depth >= max_depth or min(samples) == max(samples):
            return (len(samples), None, None, None)
        lower, upper = min(samples), max(samples)
        split = rng.uniform(lower, upper)
        left = [value for value in samples if value < split]
        right = [value for value in samples if value >= split]
        return (0, split, build(left, depth + 1), build(right, depth + 1))

    trees = [build([row[0] for row in values], 0) for _ in range(100)]

    def path_length(value: float, node, depth: int) -> float:
        size, split, left, right = node
        if split is None:
            if size <= 1:
                return float(depth)
            harmonic = log(size - 1) + 0.5772156649
            return depth + 2 * harmonic - 2 * (size - 1) / size
        return path_length(value, left if value < split else right, depth + 1)

    harmonic = log(count - 1) + 0.5772156649
    normalizer = 2 * harmonic - 2 * (count - 1) / count
    scores = [2 ** (-sum(path_length(row[0], tree, 0) for tree in trees) / (len(trees) * normalizer)) for row in values]
    labels = [-1 if score > 0.62 else 1 for score in scores]
    return labels, [-score for score in scores]
