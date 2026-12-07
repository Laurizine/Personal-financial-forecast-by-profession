"""Các khối hiển thị của giao diện web. Chỉ dựng HTML từ số và nhãn cố định của hệ thống."""
from pathlib import Path

from inference.bayesian_model import MAX_SCORE, MIN_SCORE
from knowledge.rules import FAIR_SCORE, GOOD_SCORE, rules

CLASS_LABELS = {"good": "Tốt", "fair": "Trung bình", "bad": "Kém"}
MIX_LABELS = {"good": "Đa dạng", "fair": "Cân bằng", "poor": "Hạn chế"}

LEVEL_LABELS = {
    "financial_capacity": ("Khả năng tài chính", {"strong": "Mạnh", "stable": "Ổn định", "weak": "Yếu"}),
    "debt_risk": ("Rủi ro nợ", {"low": "Thấp", "medium": "Trung bình", "high": "Cao"}),
    "payment_behavior": ("Hành vi trả nợ", {"excellent": "Rất tốt", "average": "Trung bình", "poor": "Kém"}),
    "credit_history_quality": ("Lịch sử tín dụng", {"strong": "Dài", "medium": "Trung bình", "weak": "Ngắn"}),
    "newcredit_risk": ("Rủi ro tài khoản mới", {"low": "Thấp", "medium": "Trung bình", "high": "Cao"}),
    "credit_mix_quality": ("Cơ cấu tín dụng", {"diverse": "Đa dạng", "balanced": "Cân bằng", "limited": "Hạn chế"}),
    "overall_risk": ("Rủi ro tổng thể", {"low": "Thấp", "medium": "Trung bình", "high": "Cao"}),
    "rule_credit_class": ("Xếp loại", CLASS_LABELS),
}

EFFECTS_CSS = Path(__file__).with_name("ui_effects.css")
EFFECTS_JS = "<script>" + Path(__file__).with_name("ui_effects.js").read_text(encoding="utf-8") + "</script>"

CSS = """
<style>
[data-testid="stMainBlockContainer"] { max-width: 1200px; padding-top: 2.5rem; padding-bottom: 3rem; }
.st-key-form_card, .st-key-result_card, .st-key-detail_card, .st-key-history_card { background: #fff; }
.app-title { font-size: 1.75rem; font-weight: 700; line-height: 1.3; letter-spacing: -.01em; text-wrap: balance; }
.app-sub { color: #55617A; margin: .25rem 0 1rem; max-width: 65ch; }

.score-head { display: flex; flex-wrap: wrap; align-items: baseline; gap: .25rem 1rem; }
.score-num { font-size: 4rem; font-weight: 700; line-height: 1.1; letter-spacing: -.03em; font-variant-numeric: tabular-nums; }
.score-class { font-size: 1.25rem; font-weight: 600; }
.tone-good { color: #0B7A4B; } .tone-fair { color: #9A5B00; } .tone-bad { color: #B92C2C; }
.score-next { color: #55617A; margin: .25rem 0 0; }

.scale { position: relative; margin: 1.75rem 0 .5rem; }
.scale-bar { display: flex; gap: 3px; height: 12px; }
.scale-bar span { border-radius: 3px; }
.scale-bar .b { background: #E9A3A0; } .scale-bar .f { background: #F0C775; } .scale-bar .g { background: #7CC7A2; }
.scale-pin { position: absolute; top: -7px; width: 4px; height: 26px; margin-left: -2px; border-radius: 2px;
             background: #16203A; box-shadow: 0 0 0 3px #fff; }
.scale-text { display: flex; gap: 3px; margin-top: .5rem; font-size: .8125rem; color: #55617A; }
.scale-text b { display: block; color: #16203A; font-weight: 600; }

.factor { display: grid; grid-template-columns: minmax(9rem, 1.1fr) 2fr 3.25rem; gap: .75rem; align-items: center;
          padding: .6rem 0; border-top: 1px solid #E8ECF3; }
.factor:first-child { border-top: 0; }
.factor-name { font-weight: 500; line-height: 1.35; }
.factor-name small { display: block; color: #55617A; font-size: .8125rem; font-weight: 400; }
.factor-track { position: relative; height: 12px; }
.factor-track::before { content: ""; position: absolute; left: 50%; top: -6px; bottom: -6px; width: 1px; background: #B9C2D3; }
.factor-fill { position: absolute; top: 0; height: 12px; border-radius: 3px; }
.factor-fill.up { left: 50%; background: #2E9E6B; } .factor-fill.down { right: 50%; background: #D65A55; }
.factor-pts { text-align: right; font-weight: 600; font-variant-numeric: tabular-nums; }

.empty { padding: 1rem 0 .5rem; }
.empty h3 { font-size: 1.25rem; font-weight: 600; margin: 0 0 .25rem; padding: 0; }
.empty p { color: #55617A; max-width: 55ch; }
@media (max-width: 640px) {
  .app-title { font-size: 1.4rem; }
  .score-num { font-size: 3.25rem; }
  .factor { grid-template-columns: 1fr 3.25rem; gap: .4rem .75rem; }
  .factor-track { grid-column: 1 / -1; grid-row: 2; }
}
</style>
"""


def _scale(score=None):
    span = MAX_SCORE - MIN_SCORE
    bands = [
        ("b", "Kém", MIN_SCORE, FAIR_SCORE),
        ("f", "Trung bình", FAIR_SCORE, GOOD_SCORE),
        ("g", "Tốt", GOOD_SCORE, MAX_SCORE),
    ]
    bar = "".join(f'<span class="{c}" style="flex:{hi - lo} 0 0"></span>' for c, _, lo, hi in bands)
    text = "".join(
        f'<div style="flex:{hi - lo} 0 0"><b>{name}</b>{"từ " if c != "b" else ""}{lo}</div>'
        for c, name, lo, hi in bands
    )
    pin = ""
    if score is not None:
        pin = f'<div class="scale-pin" style="left:{(score - MIN_SCORE) / span * 100:.2f}%"></div>'
    data = f'data-min="{MIN_SCORE}" data-max="{MAX_SCORE}" data-fair="{FAIR_SCORE}" data-good="{GOOD_SCORE}" data-score="{score or ""}"'
    return (
        f'<div class="scale"><div class="scale-track" {data}><div class="scale-bar">{bar}</div>{pin}'
        '<div class="scale-guide"></div><div class="scale-tip"></div></div>'
        f'<div class="scale-text">{text}</div></div>'
    )


def empty_state():
    return (
        '<div class="empty"><h3>Kết quả sẽ hiện ở đây</h3>'
        "<p>Điền thông tin rồi bấm Xem điểm tín dụng. Điểm nằm trong thang dưới đây.</p>"
        f"{_scale()}</div>"
    )


def score_summary(score, credit_class):
    if score >= GOOD_SCORE:
        hint = "Hồ sơ đang ở mức cao nhất."
    else:
        target, name = (GOOD_SCORE, "Tốt") if score >= FAIR_SCORE else (FAIR_SCORE, "Trung bình")
        hint = f"Cần thêm {target - score} điểm để lên mức {name}."
    return (
        f'<div class="score-head"><span class="score-num" data-score="{score}" data-tone="{credit_class}">{score}</span>'
        f'<span class="score-class tone-{credit_class}">{CLASS_LABELS[credit_class]}</span></div>'
        f'<p class="score-next">{hint}</p>{_scale(score)}'
    )


def factor_bars(contributions, facts):
    details = {
        "debt_risk": ("Nợ so với thu nhập", f"{facts['debt_ratio'] * 100:,.0f}% thu nhập một tháng"),
        "late_payments_12m": ("Trả chậm", f"{facts['late_payments_12m']} lần trong 12 tháng"),
        "credit_history_quality": ("Lịch sử tín dụng", f"{facts['credit_history_length_years']} năm"),
        "credit_mix_quality": ("Cơ cấu tín dụng", MIX_LABELS.get(facts["credit_mix"], "Chưa rõ")),
        "new_credit_accounts": ("Tài khoản mới", f"{facts['new_credit_accounts']} tài khoản"),
    }
    largest = max(1, *(abs(v) for v in contributions.values()))
    rows = []
    for i, (name, points) in enumerate(sorted(contributions.items(), key=lambda item: -abs(item[1]))):
        label, detail = details[name]
        side = "up" if points >= 0 else "down"
        sign = "+" if points > 0 else "−" if points < 0 else ""
        rows.append(
            f'<div class="factor"><div class="factor-name">{label}<small>{detail}</small></div>'
            f'<div class="factor-track"><div class="factor-fill {side}" style="width:{abs(points) / largest * 50:.1f}%;--i:{i}"></div></div>'
            f'<div class="factor-pts">{sign}{abs(points)}</div></div>'
        )
    return f'<div class="factors">{"".join(rows)}</div>'


def fired_rule_rows(fired_rules):
    conclusions = {r["name"]: r["conclusion"] for r in rules}
    rows = []
    for name in fired_rules:
        key, value = conclusions[name]
        label, levels = LEVEL_LABELS[key]
        rows.append({"Luật": name.split("_", 1)[0], "Yếu tố": label, "Kết luận": levels[value]})
    return rows
