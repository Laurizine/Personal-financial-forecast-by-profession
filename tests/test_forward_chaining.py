from inference.reasoning_manager import ReasoningManager, build_facts


def test_score_and_class_agree():
    result = ReasoningManager().evaluate(build_facts({
        "job": "Mechanic",
        "income_monthly": 13623846,
        "expense_monthly": 8517472,
        "debt_amount": 2843042,
        "late_payments_12m": 0,
        "credit_history_length_years": 10,
        "new_credit_accounts": 0,
        "credit_mix": "poor",
    }))
    assert result["bayesian"]["bayes_class"] == result["final_class"] == "fair"
    assert result["warnings"] == []
