from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest

SCRIPT = "app/ui_streamlit.py"


@pytest.fixture
def app():
    return AppTest.from_file("../" + SCRIPT, default_timeout=30).run()


def html(app):
    return "".join(e.proto.body for e in app.get("html"))


def submit(app, **explanation):
    with patch("app.controller.generate_explanation", **explanation):
        return app.button[0].click().run()


def test_first_load_shows_empty_state(app):
    assert not app.exception
    assert "Kết quả sẽ hiện ở đây" in html(app)


def test_submit_converts_millions_and_shows_result(app):
    app.number_input[0].set_value(25.5)
    submit(app, return_value="Báo cáo thử")
    assert not app.exception
    result = app.session_state["result"]
    assert result["facts"]["income_monthly"] == 25_500_000
    assert str(result["bayesian"]["bayes_score"]) in html(app)


def test_llm_error_keeps_score(app):
    app.number_input[0].set_value(27.7)
    submit(app, side_effect=RuntimeError("hết hạn mức"))
    assert not app.exception
    assert any("Chưa tạo được phần giải thích" in i.value for i in app.info)
    assert 'class="score-num"' in html(app)


def test_zero_income_is_rejected(app):
    app.number_input[0].set_value(0.0)
    submit(app, return_value="")
    assert app.error
    assert "result" not in app.session_state


def test_search_is_recorded_in_history(app):
    app.number_input[0].set_value(23.4)
    submit(app, return_value="Báo cáo thử")
    assert not app.exception
    newest = app.dataframe[-1].value.iloc[0]
    assert newest["Thu nhập (triệu)"] == 23.4
    assert newest["Điểm"] == app.session_state["result"]["bayesian"]["bayes_score"]
