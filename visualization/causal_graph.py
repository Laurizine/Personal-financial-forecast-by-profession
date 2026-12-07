from app.ui_components import CLASS_LABELS, LEVEL_LABELS, MIX_LABELS

INPUT, LEVEL, SCORE = "#FFFFFF", "#E6ECFB", "#1F4FD8"
CLASS_COLORS = {"good": "#0B7A4B", "fair": "#9A5B00", "bad": "#B92C2C"}

EDGES = [
    ("income_monthly", "income_expense_ratio"),
    ("expense_monthly", "income_expense_ratio"),
    ("income_expense_ratio", "financial_capacity"),
    ("income_monthly", "debt_ratio"),
    ("debt_amount", "debt_ratio"),
    ("debt_ratio", "debt_risk"),
    ("late_payments_12m", "payment_behavior"),
    ("credit_history_length_years", "credit_history_quality"),
    ("new_credit_accounts", "newcredit_risk"),
    ("credit_mix", "credit_mix_quality"),
    # Chỉ 5 yếu tố này là đầu vào của mô hình tính điểm
    ("debt_risk", "credit_score"),
    ("credit_history_quality", "credit_score"),
    ("credit_mix_quality", "credit_score"),
    ("late_payments_12m", "credit_score"),
    ("new_credit_accounts", "credit_score"),
    ("credit_score", "overall_risk"),
    ("overall_risk", "final_class"),
]


def _million(value):
    return f"{value / 1_000_000:,.1f} triệu"


def build_causal_dot(result):
    facts = result["facts"]
    conclusions = result["rule_conclusions"]
    final_class = result["final_class"]

    nodes = {
        "income_monthly": ("Thu nhập", _million(facts["income_monthly"]), INPUT),
        "expense_monthly": ("Chi tiêu", _million(facts["expense_monthly"]), INPUT),
        "debt_amount": ("Tổng nợ", _million(facts["debt_amount"]), INPUT),
        "late_payments_12m": ("Trả chậm", f"{facts['late_payments_12m']} lần", INPUT),
        "credit_history_length_years": ("Số năm tín dụng", f"{facts['credit_history_length_years']} năm", INPUT),
        "new_credit_accounts": ("Tài khoản mới", str(facts["new_credit_accounts"]), INPUT),
        "credit_mix": ("Cơ cấu đã chọn", MIX_LABELS.get(facts["credit_mix"], "Chưa rõ"), INPUT),
        "income_expense_ratio": ("Thu nhập / chi tiêu", f"{facts['income_expense_ratio']:,.2f}", INPUT),
        "debt_ratio": ("Nợ / thu nhập", f"{facts['debt_ratio']:,.2f}", INPUT),
        "credit_score": ("Điểm tín dụng", str(result["bayesian"]["bayes_score"]), SCORE),
        "final_class": ("Xếp loại", CLASS_LABELS[final_class], CLASS_COLORS[final_class]),
    }
    for key, (label, levels) in LEVEL_LABELS.items():
        if key != "rule_credit_class":
            nodes[key] = (label, levels.get(conclusions.get(key), "Chưa rõ"), LEVEL)

    lines = [
        "digraph {",
        'rankdir=LR; bgcolor="transparent"; nodesep=0.18; ranksep=0.45;',
        'node [shape=box, style="filled,rounded", color="#B9C2D3", fontname="Be Vietnam Pro, sans-serif", fontsize=12, margin="0.14,0.07"];',
        'edge [color="#8C98AE", arrowsize=0.6];',
    ]
    for name, (label, value, color) in nodes.items():
        font = "#16203A" if color in (INPUT, LEVEL) else "#FFFFFF"
        lines.append(f'{name} [label="{label}\\n{value}", fillcolor="{color}", fontcolor="{font}"];')
    lines += [f"{a} -> {b};" for a, b in EDGES]
    lines.append("}")
    return "\n".join(lines)
