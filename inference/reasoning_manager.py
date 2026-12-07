"""Luồng suy luận chung cho web, API và CLI.

facts -> luật phân mức -> BayesianRidge tính điểm -> luật xếp loại theo điểm
"""
from inference.bayesian_model import BayesianModel, debt_ratio
from knowledge.rule_engine import RuleEngine

RANGE_LABELS = {
    "income_monthly": "Thu nhập hàng tháng",
    "debt_ratio": "Tỷ lệ nợ trên thu nhập",
    "late_payments_12m": "Số lần trả chậm",
    "credit_history_length_years": "Số năm lịch sử tín dụng",
    "new_credit_accounts": "Số tài khoản tín dụng mới",
}


def build_facts(payload):
    income = float(payload.get("income_monthly", 0))
    expense = float(payload.get("expense_monthly", 0))
    debt = float(payload.get("debt_amount", 0))
    return {
        "job": payload.get("job"),
        "income_monthly": income,
        "expense_monthly": expense,
        "debt_amount": debt,
        "late_payments_12m": int(payload.get("late_payments_12m", 0)),
        "credit_history_length_years": int(payload.get("credit_history_length_years", 0)),
        "new_credit_accounts": int(payload.get("new_credit_accounts", 0)),
        "credit_mix": payload.get("credit_mix", "").strip().lower(),
        # Mẫu số <= 0 được coi là 1 để tránh chia cho 0.
        # Giữ 4 chữ số để làm tròn không đẩy hồ sơ qua ngưỡng 0.3 / 0.6.
        "income_expense_ratio": round(income / (expense if expense > 0 else 1), 4),
        "debt_ratio": round(debt_ratio(debt, income), 4),
    }


class ReasoningManager:
    def __init__(self, model=None):
        self.rule_engine = RuleEngine()
        self.model = model or BayesianModel()

    def evaluate(self, facts):
        bayes = self.model.predict(facts)
        conclusions, fired = self.rule_engine.infer({**facts, "credit_score": bayes["bayes_score"]})
        return {
            "rule_conclusions": conclusions,
            "fired_rules": fired,
            "bayesian": bayes,
            "final_class": conclusions["rule_credit_class"],
            "warnings": self._warnings(facts),
        }

    def _warnings(self, facts):
        warnings = []
        for name, (low, high) in self.model.ranges.items():
            value = facts.get(name, 0)
            # debt_ratio = 0 (không nợ) là hợp lệ dù dữ liệu không có đúng giá trị 0
            if value > high or (value < low and name != "debt_ratio"):
                warnings.append(
                    f"{RANGE_LABELS[name]} nằm ngoài phạm vi dữ liệu huấn luyện "
                    f"({round(low, 1):,.10g} – {round(high, 1):,.10g}), kết quả kém tin cậy hơn."
                )
        if facts.get("expense_monthly", 0) > facts.get("income_monthly", 0):
            warnings.append("Chi tiêu đang vượt thu nhập, nhưng điểm tín dụng chưa tính yếu tố này.")
        if facts.get("credit_mix") not in ("good", "fair", "poor"):
            warnings.append("Credit mix không hợp lệ hoặc bị thiếu, hệ thống tính như mức poor.")
        return warnings
