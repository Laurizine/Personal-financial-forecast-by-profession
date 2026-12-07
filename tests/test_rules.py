import pytest

from knowledge.rule_engine import RuleEngine

def test_engine_basic():
    facts = {
        "income_expense_ratio": 1.9,
        "debt_ratio": 0.1,
        "late_payments_12m": 0,
        "credit_history_length_years": 6,
        "new_credit_accounts": 1,
        "credit_mix": "fair"
    }
    engine = RuleEngine()
    conclusions, fired = engine.infer(facts)
    assert conclusions["debt_risk"] == "low"
    # Chưa có điểm thì luật không tự xếp loại
    assert "rule_credit_class" not in conclusions


@pytest.mark.parametrize("ratio, level", [(0.29, "low"), (0.3, "medium"), (0.59, "medium"), (0.6, "high")])
def test_debt_thresholds(ratio, level):
    assert RuleEngine().infer({"debt_ratio": ratio})[0]["debt_risk"] == level


@pytest.mark.parametrize("score, cls", [(750, "good"), (749, "fair"), (650, "fair"), (649, "bad")])
def test_class_from_score(score, cls):
    assert RuleEngine().infer({"credit_score": score})[0]["rule_credit_class"] == cls
