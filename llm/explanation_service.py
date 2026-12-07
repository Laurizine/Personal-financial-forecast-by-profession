import json
import textwrap
import os
import time
import re
import logging
try:
    import google.generativeai as genai
except Exception:
    genai = None
try:
    from google.api_core import exceptions as gex
except Exception:
    gex = None
MODEL_CACHE = {}
CONFIGURED_KEY = None
logger = logging.getLogger(__name__)

# Tăng số này khi đổi prompt để không dùng lại lời giải thích cũ trong cache
PROMPT_VERSION = 2
 


# ================================================
# HÀM XÂY DỰNG PROMPT CHO LLM
# ================================================
def build_prompt(facts, rule_conclusions, bayes_output, fired_rules, final_class):
    compressed_facts = "; ".join([
        f"job={facts.get('job')}",
        f"income_monthly={facts.get('income_monthly')}",
        f"expense_monthly={facts.get('expense_monthly')}",
        f"debt_amount={facts.get('debt_amount')}",
        f"income_expense_ratio={facts.get('income_expense_ratio')}",
        f"debt_ratio={facts.get('debt_ratio')}",
        f"late_payments_12m={facts.get('late_payments_12m')}",
        f"credit_history_length_years={facts.get('credit_history_length_years')}",
        f"new_credit_accounts={facts.get('new_credit_accounts')}",
        f"credit_mix={facts.get('credit_mix')}"
    ])
    contributions = "; ".join(f"{k}={v:+d}" for k, v in bayes_output.get("contributions", {}).items())

    prompt = f"""
Hãy viết báo cáo theo đúng 7 đoạn, mỗi đoạn 3–4 câu:

1) Mô tả nghề nghiệp, thu nhập, chi tiêu và ý nghĩa income_expense_ratio.
2) Phân tích khoản nợ (debt_amount, debt_ratio) và mức rủi ro.
3) Đánh giá hành vi tín dụng: trả chậm 12 tháng, số năm lịch sử tín dụng, số tài khoản mới.
4) Phân tích chất lượng credit_mix và yếu tố cải thiện/suy giảm hồ sơ.
5) Tổng hợp các yếu tố ảnh hưởng đến năng lực tín dụng và mức an toàn tài chính.
6) GIỮ NGUYÊN quyết định xếp loại tín dụng do hệ thống đưa ra: {final_class} (good / fair / bad). Chỉ giải thích lý do và không tự thay đổi xếp loại.
7) Đề xuất các hướng cải thiện hành vi tài chính hoặc điểm tín dụng.

Yêu cầu văn phong rõ ràng, chuyên nghiệp, lập luận tài chính mạch lạc.
Không viết tắt, không lặp lại thông tin không cần thiết.

Dữ liệu đầu vào: {compressed_facts}
Điểm tín dụng hệ thống tính: {bayes_output.get('bayes_score')} (từ 750 là good, từ 650 là fair, còn lại là bad).
Điểm cộng/trừ của từng yếu tố so với hồ sơ trung bình {bayes_output.get('base_score')} điểm: {contributions}
Viết số bằng chữ số. debt_ratio là tổng nợ chia cho thu nhập tháng: {facts.get('debt_ratio') or 0:.2f} nghĩa là {(facts.get('debt_ratio') or 0) * 100:.0f}% thu nhập một tháng.
Nghề nghiệp, thu nhập và chi tiêu không trực tiếp cộng hay trừ điểm; thu nhập chỉ ảnh hưởng qua debt_ratio. Không nêu chúng là lý do trực tiếp của xếp loại.
"""

    return prompt


# ================================================
# HÀM GỌI GEMINI (CÓ THỂ OFFLINE NẾU KO CÓ KEY)
# ================================================
def _get_model():
    global CONFIGURED_KEY
    key = os.environ.get("GOOGLE_API_KEY")
    model_name = os.environ.get("GEMINI_MODEL")
    if not genai:
        raise RuntimeError("google-generativeai not installed")
    if not key:
        raise RuntimeError("GOOGLE_API_KEY missing")
    if not model_name:
        raise RuntimeError("GEMINI_MODEL missing")
    model_name = model_name.strip().strip('"').strip("'")
    model_name = re.sub(r"\s+", "", model_name)
    use_name = model_name
    if not use_name.startswith("models/") and use_name.startswith("gemini-"):
        use_name = f"models/{use_name}"
    try:
        logger.debug(f"gemini model name={use_name}")
    except Exception:
        pass
    cache_key = (key, model_name)
    model = MODEL_CACHE.get(cache_key)
    if model is None:
        genai.configure(api_key=key)
        model = genai.GenerativeModel(use_name)
        MODEL_CACHE[cache_key] = model
        CONFIGURED_KEY = key
        logger.info(f"Gemini model initialized: {use_name}")
        return model
    if CONFIGURED_KEY != key:
        genai.configure(api_key=key)
        CONFIGURED_KEY = key
        logger.info("Gemini client reconfigured with new API key")
    return model

def call_gemini(prompt: str):
    model = _get_model()
    max_retries = 3
    base_wait = 2

    for attempt in range(max_retries + 1):
        try:
            result = model.generate_content(prompt)
            text = getattr(result, "text", "")
            if not text:
                raise RuntimeError("No output from Gemini")
            try:
                logger.info(f"Gemini generate_content success: prompt_len={len(prompt)}, output_len={len(text)}")
            except Exception:
                pass
            return text
        except Exception as e:
            if gex and isinstance(e, gex.ResourceExhausted):
                try:
                    logger.warning("Gemini rate-limit exceeded")
                except Exception:
                    pass
                raise RuntimeError("Gemini rate-limit exceeded")
            if "429" in str(e):
                try:
                    logger.warning("Gemini rate-limit exceeded")
                except Exception:
                    pass
                raise RuntimeError("Gemini rate-limit exceeded")

            is_network = False
            if gex and isinstance(e, (getattr(gex, "ServiceUnavailable", Exception), getattr(gex, "DeadlineExceeded", Exception), getattr(gex, "Aborted", Exception), getattr(gex, "Unknown", Exception))):
                is_network = True
            if any(s in str(e).lower() for s in ["connection", "timed out", "socket", "temporarily unavailable", "transport"]):
                is_network = True

            if is_network and attempt < max_retries:
                wait_time = base_wait * (2 ** attempt)
                try:
                    logger.debug(f"Gemini retry attempt={attempt+1}, wait={wait_time}s")
                except Exception:
                    pass
                time.sleep(wait_time)
                continue
            raise RuntimeError(str(e))

# ================================================
# HÀM SINH GIẢI THÍCH (HÀM DÙNG TRONG CONTROLLER)
# ================================================
def generate_explanation(facts, rule_conclusions, bayes_output, fired_rules, final_class):
    prompt = build_prompt(
        facts=facts,
        rule_conclusions=rule_conclusions,
        bayes_output=bayes_output,
        fired_rules=fired_rules,
        final_class=final_class,
    )
    return call_gemini(prompt)


# ================================================
# TEST THỬ
# ================================================
if __name__ == "__main__":
    sample_facts = {
        "income_expense_ratio": 1.4,
        "debt_ratio": 0.25,
        "late_payments_12m": 2,
        "credit_history_length_years": 6,
        "new_credit_accounts": 1,
        "credit_mix": "fair"
    }

    sample_rule = {
        "financial_capacity": "stable",
        "debt_risk": "medium",
        "payment_behavior": "average",
        "credit_history_quality": "medium",
        "overall_risk": "medium",
        "rule_credit_class": "fair"
    }

    sample_bayes = {
        "bayes_class": "fair",
        "confidence": 0.65,
        "bayes_score": 670
    }

    sample_fired = ["R2_income_stable", "R5_debt_medium", "R8_few_late", "R11_history_medium", "R20_mediumrisk_combination"]

    result = generate_explanation(
        facts=sample_facts,
        rule_conclusions=sample_rule,
        bayes_output=sample_bayes,
        fired_rules=sample_fired,
        final_class="fair"
    )

    print(result)
