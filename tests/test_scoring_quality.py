import pandas as pd
import pytest
from sklearn.model_selection import StratifiedKFold

from config.settings import DATASET_PATH
from inference.bayesian_model import BayesianModel
from inference.reasoning_manager import ReasoningManager, build_facts

GOOD_PROFILE = {
    "income_monthly": 25_000_000,
    "expense_monthly": 12_000_000,
    "debt_amount": 5_000_000,
    "late_payments_12m": 0,
    "credit_history_length_years": 12,
    "new_credit_accounts": 0,
    "credit_mix": "good",
}


def evaluate(**changes):
    return ReasoningManager().evaluate(build_facts({**GOOD_PROFILE, **changes}))


def test_cross_validated_accuracy(tmp_path):
    """Đo toàn bộ luồng trên dữ liệu không dùng để huấn luyện."""
    df = pd.read_csv(DATASET_PATH)
    labels = df["credit_score_class"]
    correct = {"good": [], "fair": [], "bad": []}
    for train, test in StratifiedKFold(5, shuffle=True, random_state=0).split(df, labels):
        model = BayesianModel(str(tmp_path / "unused.pkl")).fit(df.iloc[train])
        manager = ReasoningManager(model)
        for row in df.iloc[test].to_dict("records"):
            predicted = manager.evaluate(build_facts(row))["final_class"]
            correct[row["credit_score_class"]].append(predicted == row["credit_score_class"])
    recall = {k: sum(v) / len(v) for k, v in correct.items()}
    accuracy = sum(map(sum, correct.values())) / len(df)
    print(f"accuracy={accuracy:.3f} recall={recall}")
    assert accuracy >= 0.97
    assert min(recall.values()) >= 0.9


@pytest.mark.parametrize("change", [
    {"late_payments_12m": 2},
    {"debt_amount": 20_000_000},
    {"credit_history_length_years": 1},
    {"new_credit_accounts": 3},
    {"credit_mix": "poor"},
])
def test_each_factor_lowers_score(change):
    assert evaluate(**change)["bayesian"]["bayes_score"] < evaluate()["bayesian"]["bayes_score"]


def test_contributions_explain_score():
    bayes = evaluate()["bayesian"]
    total = bayes["base_score"] + sum(bayes["contributions"].values())
    assert abs(total - bayes["bayes_score"]) <= 4  # sai số làm tròn


def test_thin_risky_profile_is_not_good():
    result = evaluate(debt_amount=0, credit_history_length_years=0, new_credit_accounts=10, credit_mix="poor")
    assert result["final_class"] == "bad"


def test_out_of_range_warnings():
    assert evaluate()["warnings"] == []
    assert evaluate(debt_amount=0)["warnings"] == []
    assert any("Tỷ lệ nợ" in w for w in evaluate(debt_amount=500_000_000)["warnings"])
    assert any("vượt thu nhập" in w for w in evaluate(expense_monthly=40_000_000)["warnings"])
