import logging
import os
import pickle
from statistics import NormalDist

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import BayesianRidge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from config.settings import MODEL_PATH
from knowledge.rule_engine import RuleEngine
from knowledge.rules import FAIR_SCORE, GOOD_SCORE

logger = logging.getLogger(__name__)

MIN_SCORE, MAX_SCORE = 300, 850

# Mức do tập luật kết luận (R4-R6, R10-R12, R16-R18) và giá trị dùng khi thiếu dữ liệu
LEVEL_FEATURES = {
    "debt_risk": "high",
    "credit_history_quality": "weak",
    "credit_mix_quality": "limited",
}
COUNT_FEATURES = ["late_payments_12m", "new_credit_accounts"]
FEATURES = list(LEVEL_FEATURES) + COUNT_FEATURES

# Các cột dùng để cảnh báo hồ sơ nằm ngoài phạm vi dữ liệu huấn luyện
RANGE_COLUMNS = [
    "income_monthly",
    "debt_ratio",
    "late_payments_12m",
    "credit_history_length_years",
    "new_credit_accounts",
]


def score_to_class(score):
    if score >= GOOD_SCORE:
        return "good"
    return "fair" if score >= FAIR_SCORE else "bad"


def debt_ratio(debt, income):
    return debt / (income if income and income > 0 else 1)


class BayesianModel:
    """Tính điểm tín dụng bằng BayesianRidge từ các mức do tập luật phân loại."""

    def __init__(self, model_path=None):
        self.model_path = model_path or MODEL_PATH
        self.rule_engine = RuleEngine()
        self.pipeline = None
        self.base_score = None
        self.feature_means = None
        self.ranges = {}

        if os.path.exists(self.model_path) and os.path.getsize(self.model_path) > 0:
            try:
                self.load_model()
            except Exception as e:
                logger.error(f"BayesianModel load failed: {e}. Please run: python run.py train")
        else:
            logger.info("No existing model found. Train first to generate model.pkl.")

    def _features(self, facts):
        facts = dict(facts)
        if "debt_ratio" not in facts:
            facts["debt_ratio"] = debt_ratio(facts.get("debt_amount", 0), facts.get("income_monthly", 0))
        levels, _ = self.rule_engine.infer(facts)
        row = {name: levels.get(name, default) for name, default in LEVEL_FEATURES.items()}
        row.update({name: facts.get(name, 0) for name in COUNT_FEATURES})
        return row

    def fit(self, df):
        df = df.copy()
        # Cột debt_ratio trong CSV đã làm tròn 2 chữ số nên tính lại từ số gốc
        df["debt_ratio"] = [debt_ratio(d, i) for d, i in zip(df["debt_amount"], df["income_monthly"])]
        self.ranges = {c: (float(df[c].min()), float(df[c].max())) for c in RANGE_COLUMNS}

        # Điểm ở mức sàn/trần đã bị cắt, không phản ánh đúng mức cộng/trừ nên không dùng để học
        df = df[(df["credit_score"] > MIN_SCORE) & (df["credit_score"] < MAX_SCORE)]
        X = pd.DataFrame([self._features(r) for r in df.to_dict("records")], columns=FEATURES)
        y = df["credit_score"].astype(float)

        # drop="first": giữ đủ mọi mức sẽ làm các cột phụ thuộc tuyến tính và BayesianRidge mất ổn định
        self.pipeline = Pipeline([
            ("preprocessor", ColumnTransformer([
                ("level", OneHotEncoder(drop="first", sparse_output=False), list(LEVEL_FEATURES)),
                ("count", "passthrough", COUNT_FEATURES),
            ])),
            ("regressor", BayesianRidge()),
        ]).fit(X, y)
        self.base_score = float(y.mean())
        self.feature_means = self.pipeline["preprocessor"].transform(X).mean(axis=0)
        return self

    def train(self, dataset_path):
        self.fit(pd.read_csv(dataset_path))
        with open(self.model_path, "wb") as f:
            pickle.dump({
                "pipeline": self.pipeline,
                "base_score": self.base_score,
                "feature_means": self.feature_means,
                "ranges": self.ranges,
            }, f)
        logger.info("BayesianModel training completed and model saved")

    def load_model(self):
        with open(self.model_path, "rb") as f:
            obj = pickle.load(f)
        self.pipeline = obj["pipeline"]
        self.base_score = obj["base_score"]
        self.feature_means = obj["feature_means"]
        self.ranges = obj["ranges"]
        logger.info(f"BayesianModel loaded: path={self.model_path}")

    def _contributions(self, X):
        """Số điểm mỗi yếu tố cộng/trừ so với hồ sơ trung bình trong dữ liệu."""
        pre = self.pipeline["preprocessor"]
        points = self.pipeline["regressor"].coef_ * (pre.transform(X)[0] - self.feature_means)
        totals = dict.fromkeys(FEATURES, 0.0)
        for name, value in zip(pre.get_feature_names_out(), points):
            column = name.split("__", 1)[1]
            totals[next(f for f in FEATURES if column.startswith(f))] += value
        return {k: round(float(v)) for k, v in totals.items()}

    def predict(self, facts):
        if self.pipeline is None:
            raise RuntimeError("Model not loaded or trained. Please run: python run.py train")

        X = pd.DataFrame([self._features(facts)], columns=FEATURES)
        mean, std = self.pipeline.predict(X, return_std=True)
        mean, std = float(mean[0]), max(float(std[0]), 1e-6)
        score = int(max(MIN_SCORE, min(MAX_SCORE, round(mean))))
        credit_class = score_to_class(score)

        # Xác suất điểm nằm trong khoảng của lớp đã chọn (điểm được làm tròn tới số nguyên)
        dist = NormalDist(mean, std)
        below_fair, below_good = dist.cdf(FAIR_SCORE - 0.5), dist.cdf(GOOD_SCORE - 0.5)
        confidence = {"bad": below_fair, "fair": below_good - below_fair, "good": 1 - below_good}[credit_class]

        return {
            "bayes_class": credit_class,
            "confidence": confidence,
            "bayes_score": score,
            "base_score": round(self.base_score),
            "contributions": self._contributions(X),
        }


if __name__ == "__main__":
    from config.settings import DATASET_PATH
    BayesianModel().train(DATASET_PATH)
