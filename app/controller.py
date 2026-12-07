import os
import time
import hashlib
import json
import logging
from inference.reasoning_manager import ReasoningManager, build_facts
from llm.explanation_service import PROMPT_VERSION, generate_explanation
from app.database import DatabaseManager


# ================================
#  CONTROLLER CLASS
# ================================
class CreditController:
    def __init__(self):
        self.reasoning = ReasoningManager()
        self.db = DatabaseManager()
        self.db.export_copy()
        self.logger = logging.getLogger(__name__)

    # ---------------------------------------
    # TIỀN XỬ LÝ INPUT TỪ FORM
    # ---------------------------------------
    def build_facts(self, payload):
        return build_facts(payload)

    def _make_cache_key(self, facts, final_class, score):
        model_name = os.environ.get("GEMINI_MODEL", "")
        fields = {
            "job": facts.get("job"),
            "income_monthly": facts.get("income_monthly"),
            "expense_monthly": facts.get("expense_monthly"),
            "debt_amount": facts.get("debt_amount"),
            "income_expense_ratio": facts.get("income_expense_ratio"),
            "debt_ratio": facts.get("debt_ratio"),
            "late_payments_12m": facts.get("late_payments_12m"),
            "credit_history_length_years": facts.get("credit_history_length_years"),
            "new_credit_accounts": facts.get("new_credit_accounts"),
            "credit_mix": facts.get("credit_mix"),
            "model": model_name,
            "final_class": final_class,
            "score": score,
            "prompt_version": PROMPT_VERSION,
        }
        s = json.dumps(fields, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        h = hashlib.sha256(s.encode("utf-8")).hexdigest()
        return h

    def _get_cached_explanation(self, key):
        return self.db.get_cached_explanation(key)

    def _set_cached_explanation(self, key, value):
        self.db.save_cached_explanation(key, value)

    # ---------------------------------------
    #  HÀM XỬ LÝ CHÍNH
    #----------------------------------------
    def process(self, payload):
        start_time = time.time()
        # (1) Chuẩn hóa input → facts
        facts = self.build_facts(payload)
        try:
            self.logger.debug(f"facts summary: job={facts.get('job')}, income={facts.get('income_monthly')}, expense={facts.get('expense_monthly')}, debt={facts.get('debt_amount')}")
        except Exception:
            pass

        # (2) Luật phân mức -> Bayesian tính điểm -> luật xếp loại
        evaluation = self.reasoning.evaluate(facts)
        rule_conclusions = evaluation["rule_conclusions"]
        fired_rules = evaluation["fired_rules"]
        bayes_output = evaluation["bayesian"]
        final_class = evaluation["final_class"]
        self.logger.info(f"final_class={final_class}, score={bayes_output['bayes_score']}")

        key = self._make_cache_key(facts, final_class, bayes_output["bayes_score"])
        cached = self._get_cached_explanation(key)
        if cached is not None:
            explanation = cached
        else:
            try:
                explanation = generate_explanation(
                    facts=facts,
                    rule_conclusions=rule_conclusions,
                    bayes_output=bayes_output,
                    fired_rules=fired_rules,
                    final_class=final_class
                )
                self._set_cached_explanation(key, explanation)
            except Exception as e:
                explanation = f"Lỗi Gemini: {str(e)}"

        # (6) Trả về kết quả cho UI
        result_dict = {
            "facts": facts,
            "rule_conclusions": rule_conclusions,
            "fired_rules": fired_rules,
            "bayesian": bayes_output,
            "final_class": final_class,
            "warnings": evaluation["warnings"],
            "llm_explanation": explanation
        }
        
        # (7) Log vào DB
        duration = time.time() - start_time
        
        # Thêm cache_key vào facts để log nếu cần
        facts["cache_key"] = key
        
        pred_id = self.db.log_prediction(facts, result_dict, duration)
        if pred_id:
            self.db.log_fired_rules(pred_id, fired_rules)
            self.db.export_copy()
        
        return result_dict


# ================================
#  TEST CONTROLLER
# ================================
if __name__ == "__main__":
    controller = CreditController()

    sample_input = {
        "job": "IT Engineer",
        "income_monthly": 20000000,
        "expense_monthly": 12000000,
        "debt_amount": 6000000,
        "late_payments_12m": 1,
        "credit_history_length_years": 6,
        "new_credit_accounts": 2,
        "credit_mix": "fair"
    }

    result = controller.process(sample_input)
    print(result)
