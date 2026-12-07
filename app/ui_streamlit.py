import json
import logging
import os
import sys
import time
from logging.handlers import RotatingFileHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pandas as pd
import streamlit as st

from app import ui_components as ui
from app.controller import CreditController
from app.utils import RateLimitFilter
from visualization.causal_graph import build_causal_dot

JOB_OPTIONS = [
    "Công nghệ thông tin (IT)",
    "Phân tích dữ liệu (Data Analyst)",
    "Kỹ sư",
    "Giáo viên / Giảng viên",
    "Y tá / Điều dưỡng",
    "Bác sĩ",
    "Kế toán",
    "Nhân viên văn phòng",
    "Nhân viên kinh doanh / Sales",
    "Marketing / Truyền thông",
    "Thiết kế đồ họa / Designer",
    "Freelancer / Làm việc tự do",
    "Thợ cơ khí / Kỹ thuật viên",
    "Công nhân",
    "Sinh viên",
    "Hộ kinh doanh cá thể",
    "Quản lý / Trưởng nhóm",
    "Khác",
]
LLM_ERROR_PREFIX = "Lỗi Gemini:"


@st.cache_resource
def setup_logging():
    level = getattr(logging, os.environ.get("LOG_LEVEL", "INFO").upper(), logging.INFO)
    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    rate_filter = RateLimitFilter(
        window_seconds=float(os.environ.get("LOG_RATE_WINDOW", "5")),
        max_records=int(os.environ.get("LOG_RATE_MAX", "3")),
    )
    handlers = [
        logging.StreamHandler(sys.stdout),
        RotatingFileHandler("app.log", maxBytes=5_000_000, backupCount=3, encoding="utf-8"),
    ]
    for handler in handlers:
        handler.setFormatter(formatter)
        handler.addFilter(rate_filter)
    root_logger = logging.getLogger()
    root_logger.handlers = handlers
    root_logger.setLevel(level)


@st.cache_resource
def get_controller():
    return CreditController()


def million_input(label, value):
    return st.number_input(label, min_value=0.0, max_value=100_000.0, value=value, step=1.0, format="%.1f")


def input_form():
    """Trả về payload khi người dùng bấm nút, ngược lại trả về None."""
    with st.form("credit_form", border=False):
        job = st.selectbox("Nghề nghiệp", JOB_OPTIONS, help="Chỉ dùng trong phần giải thích, chưa tính vào điểm.")
        left, right = st.columns(2)
        with left:
            income = million_input("Thu nhập (triệu/tháng)", 20.0)
        with right:
            expense = million_input("Chi tiêu (triệu/tháng)", 12.0)
        debt = million_input("Tổng nợ hiện tại (triệu đồng)", 5.0)
        left, right = st.columns(2)
        with left:
            late = st.number_input("Trả chậm (lần/12 tháng)", min_value=0, max_value=20)
        with right:
            history = st.number_input("Lịch sử tín dụng (năm)", min_value=0, max_value=40, value=3)
        new_accounts = st.number_input("Tài khoản tín dụng mới mở", min_value=0, max_value=10)
        mix = st.segmented_control(
            "Cơ cấu tín dụng",
            list(ui.MIX_LABELS),
            default="fair",
            required=True,
            format_func=ui.MIX_LABELS.get,
            help="Mức độ đa dạng của các loại tín dụng đang có, như thẻ, vay tiêu dùng, vay mua nhà.",
        )
        submitted = st.form_submit_button("Xem điểm tín dụng", type="primary", width="stretch")

    if not submitted:
        return None
    if income <= 0:
        st.error("Nhập thu nhập lớn hơn 0 để tính được tỷ lệ nợ.")
        return None
    return {
        "job": job,
        "income_monthly": round(income * 1_000_000),
        "expense_monthly": round(expense * 1_000_000),
        "debt_amount": round(debt * 1_000_000),
        "late_payments_12m": late,
        "credit_history_length_years": history,
        "new_credit_accounts": new_accounts,
        "credit_mix": mix,
    }


def update_result(payload):
    """Tính kết quả mới, trừ khi người dùng bấm quá nhanh với thông tin khác."""
    state = st.session_state
    key = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    waited = time.time() - state.get("last_call_at", 0)
    wait = float(os.environ.get("LLM_MIN_INTERVAL_SEC", "5")) - waited
    if wait > 0:
        if key != state.get("last_key"):
            state.pop("result", None)
            st.warning(f"Vui lòng đợi {wait:.0f} giây rồi bấm lại.")
        return
    with st.spinner("Đang chấm điểm và viết giải thích…"):
        # Lời giải thích đã có được controller lấy lại từ cache trong database
        state["result"] = get_controller().process(payload)
    state["last_key"] = key
    state["last_call_at"] = time.time()


def show_result(result):
    bayes, facts = result["bayesian"], result["facts"]
    with st.container(border=True, key="result_card"):
        st.html(ui.score_summary(bayes["bayes_score"], result["final_class"]))
        for warning in result["warnings"]:
            st.warning(warning)
        st.markdown("##### Yếu tố ảnh hưởng đến điểm")
        st.caption(f"Số điểm cộng hoặc trừ so với hồ sơ trung bình ({bayes['base_score']} điểm).")
        st.html(ui.factor_bars(bayes["contributions"], facts))

    with st.container(border=True, key="detail_card"):
        explanation, reasoning, data = st.tabs(["Giải thích", "Cách suy luận", "Dữ liệu"])
        with explanation:
            text = result["llm_explanation"]
            if text.startswith(LLM_ERROR_PREFIX):
                st.info("Chưa tạo được phần giải thích. Điểm và xếp loại ở trên không bị ảnh hưởng.")
                st.caption(text)
            else:
                st.markdown(text)
        with reasoning:
            st.caption("Luật phân mức từng yếu tố, mô hình Bayesian tính điểm, rồi luật xếp loại theo điểm.")
            st.graphviz_chart(build_causal_dot(result), width="stretch")
            st.dataframe(ui.fired_rule_rows(result["fired_rules"]), hide_index=True, width="stretch")
        with data:
            st.json(facts)


def show_history():
    rows = get_controller().db.get_history()
    if not rows:
        st.info("Chưa có lượt tra cứu nào. Chấm điểm một hồ sơ, lịch sử sẽ hiện ở đây.")
        return

    table = pd.DataFrame({
        "Thời gian": pd.to_datetime([r["created_at"] for r in rows], format="ISO8601"),
        "Nghề nghiệp": [r["job"] or "Không rõ" for r in rows],
        "Thu nhập (triệu)": [(r["income"] or 0) / 1_000_000 for r in rows],
        "Chi tiêu (triệu)": [(r["expense"] or 0) / 1_000_000 for r in rows],
        "Tổng nợ (triệu)": [(r["debt"] or 0) / 1_000_000 for r in rows],
        "Điểm": [r["bayes_score"] for r in rows],
        "Xếp loại": [ui.CLASS_LABELS.get(r["final_class"], "Không rõ") for r in rows],
        "Cách tính": ["Mới" if r["current_method"] else "Cũ" for r in rows],
    })
    with st.container(border=True, key="history_card"):
        st.markdown(f"**{len(rows)} lượt tra cứu**, mới nhất ở trên. Chọn một dòng để đọc lại phần giải thích.")
        if not all(r["current_method"] for r in rows):
            st.caption("Lượt ghi Cũ được chấm bằng cách tính trước đây, điểm không so sánh được với lượt Mới.")
        money = st.column_config.NumberColumn(format="%.1f")
        event = st.dataframe(
            table,
            hide_index=True,
            width="stretch",
            on_select="rerun",
            selection_mode="single-row",
            # Đổi key khi có lượt mới để dòng đang chọn không trỏ sang lượt khác
            key=f"history_{len(rows)}_{rows[0]['id']}",
            column_config={
                "Thời gian": st.column_config.DatetimeColumn(format="DD/MM/YYYY HH:mm"),
                "Thu nhập (triệu)": money,
                "Chi tiêu (triệu)": money,
                "Tổng nợ (triệu)": money,
                "Điểm": st.column_config.NumberColumn(format="%d"),
            },
        )
        # Đặt dưới bảng vì thanh công cụ của bảng hiện lên ở góc trên bên phải khi rê chuột
        st.download_button(
            "Tải file CSV",
            table.to_csv(index=False).encode("utf-8-sig"),  # có BOM để Excel đọc đúng dấu tiếng Việt
            file_name="lich_su_tra_cuu.csv",
            mime="text/csv",
            icon=":material/download:",
            on_click="ignore",
        )
        if event.selection.rows:
            row = rows[event.selection.rows[0]]
            st.markdown(f"##### Giải thích cho lượt {table['Thời gian'][event.selection.rows[0]]:%d/%m/%Y %H:%M}")
            if row["explanation"]:
                st.markdown(row["explanation"])
            else:
                st.caption("Lượt này không có phần giải thích, thường do Gemini lỗi lúc tra cứu.")


def show_scoring():
    form_column, result_column = st.columns([5, 7], gap="medium")
    with form_column, st.container(border=True, key="form_card"):
        payload = input_form()
    with result_column:
        if payload:
            update_result(payload)
        if "result" in st.session_state:
            show_result(st.session_state["result"])
        else:
            with st.container(border=True, key="result_card"):
                st.html(ui.empty_state())


def main():
    st.set_page_config(page_title="Chấm điểm tín dụng", page_icon=":material/speed:", layout="wide")
    setup_logging()
    st.html(ui.CSS)
    st.html(ui.EFFECTS_CSS)
    st.html(
        '<div class="app-title">Dự báo khả năng tài chính theo ngành nghề</div>'
        '<div class="app-sub">Ước tính điểm tín dụng và cho biết yếu tố nào đang kéo điểm lên hoặc xuống.</div>'
    )

    scoring, history = st.tabs(["Chấm điểm", "Lịch sử tra cứu"])
    with scoring:
        show_scoring()
    with history:  # chạy sau phần chấm điểm nên luôn có lượt vừa tra
        show_history()

    st.caption(
        "Mô hình học từ dữ liệu giả lập, chưa được kiểm chứng trên hồ sơ thực tế. "
        "Nghề nghiệp và chi tiêu chưa được tính vào điểm."
    )
    st.html(ui.EFFECTS_JS, unsafe_allow_javascript=True)


main()
