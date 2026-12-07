# Ngưỡng tỷ lệ nợ / thu nhập tháng, chọn bằng kiểm định chéo trên tập dữ liệu
DEBT_LOW = 0.3
DEBT_HIGH = 0.6

# Ngưỡng điểm, trùng với cách gán nhãn của tập dữ liệu
GOOD_SCORE = 750
FAIR_SCORE = 650

# R1-R18: phân mức từng yếu tố. Nợ, lịch sử tín dụng và credit mix là đầu vào của mô hình tính điểm.
# R19-R24: xếp loại từ credit_score do mô hình Bayesian tính ra.
rules = [
    {"name": "R1_income_strong", "condition": lambda f: f.get("income_expense_ratio", 0) >= 1.8, "conclusion": ("financial_capacity", "strong")},
    {"name": "R2_income_stable", "condition": lambda f: 1.3 <= f.get("income_expense_ratio", 0) < 1.8, "conclusion": ("financial_capacity", "stable")},
    {"name": "R3_income_weak", "condition": lambda f: f.get("income_expense_ratio", 0) < 1.3, "conclusion": ("financial_capacity", "weak")},
    {"name": "R4_debt_low", "condition": lambda f: f.get("debt_ratio", 1) < DEBT_LOW, "conclusion": ("debt_risk", "low")},
    {"name": "R5_debt_medium", "condition": lambda f: DEBT_LOW <= f.get("debt_ratio", 1) < DEBT_HIGH, "conclusion": ("debt_risk", "medium")},
    {"name": "R6_debt_high", "condition": lambda f: f.get("debt_ratio", 1) >= DEBT_HIGH, "conclusion": ("debt_risk", "high")},
    {"name": "R7_no_late", "condition": lambda f: int(f.get("late_payments_12m", 0)) == 0, "conclusion": ("payment_behavior", "excellent")},
    {"name": "R8_few_late", "condition": lambda f: 1 <= int(f.get("late_payments_12m", 0)) <= 2, "conclusion": ("payment_behavior", "average")},
    {"name": "R9_many_late", "condition": lambda f: int(f.get("late_payments_12m", 0)) >= 3, "conclusion": ("payment_behavior", "poor")},
    {"name": "R10_history_strong", "condition": lambda f: int(f.get("credit_history_length_years", 0)) >= 10, "conclusion": ("credit_history_quality", "strong")},
    {"name": "R11_history_medium", "condition": lambda f: 5 <= int(f.get("credit_history_length_years", 0)) < 10, "conclusion": ("credit_history_quality", "medium")},
    {"name": "R12_history_weak", "condition": lambda f: int(f.get("credit_history_length_years", 0)) < 5, "conclusion": ("credit_history_quality", "weak")},
    {"name": "R13_newcredit_low", "condition": lambda f: int(f.get("new_credit_accounts", 0)) == 0, "conclusion": ("newcredit_risk", "low")},
    {"name": "R14_newcredit_medium", "condition": lambda f: 1 <= int(f.get("new_credit_accounts", 0)) <= 2, "conclusion": ("newcredit_risk", "medium")},
    {"name": "R15_newcredit_high", "condition": lambda f: int(f.get("new_credit_accounts", 0)) >= 3, "conclusion": ("newcredit_risk", "high")},
    {"name": "R16_mix_good", "condition": lambda f: str(f.get("credit_mix", "")).lower() == "good", "conclusion": ("credit_mix_quality", "diverse")},
    {"name": "R17_mix_fair", "condition": lambda f: str(f.get("credit_mix", "")).lower() == "fair", "conclusion": ("credit_mix_quality", "balanced")},
    {"name": "R18_mix_poor", "condition": lambda f: str(f.get("credit_mix", "")).lower() == "poor", "conclusion": ("credit_mix_quality", "limited")},
    {"name": "R19_score_lowrisk", "condition": lambda f: "credit_score" in f and f["credit_score"] >= GOOD_SCORE, "conclusion": ("overall_risk", "low")},
    {"name": "R20_score_mediumrisk", "condition": lambda f: "credit_score" in f and FAIR_SCORE <= f["credit_score"] < GOOD_SCORE, "conclusion": ("overall_risk", "medium")},
    {"name": "R21_score_highrisk", "condition": lambda f: "credit_score" in f and f["credit_score"] < FAIR_SCORE, "conclusion": ("overall_risk", "high")},
    {"name": "R22_suggest_good", "condition": lambda f: f.get("overall_risk") == "low", "conclusion": ("rule_credit_class", "good")},
    {"name": "R23_suggest_fair", "condition": lambda f: f.get("overall_risk") == "medium", "conclusion": ("rule_credit_class", "fair")},
    {"name": "R24_suggest_bad", "condition": lambda f: f.get("overall_risk") == "high", "conclusion": ("rule_credit_class", "bad")},
]
