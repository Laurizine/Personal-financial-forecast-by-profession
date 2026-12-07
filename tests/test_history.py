import sqlite3

from app.database import DatabaseManager

FACTS = {"job": "Kỹ sư", "income_monthly": 20_000_000, "expense_monthly": 1, "debt_amount": 0}
RESULT = {"bayesian": {"bayes_score": 680}, "final_class": "fair"}


def test_export_contains_latest_search(tmp_path, monkeypatch):
    export = tmp_path / "export"
    export.mkdir()
    monkeypatch.setenv("HISTORY_EXPORT_DIR", str(export))
    db = DatabaseManager(str(tmp_path / "live.db"))
    for expected in (1, 2):
        db.log_prediction(FACTS, RESULT)
        db.export_copy()
        copy = sqlite3.connect(export / "lich_su_tra_cuu.db")
        assert copy.execute("SELECT COUNT(*) FROM predictions").fetchone()[0] == expected
        copy.close()
    assert [p.name for p in export.iterdir()] == ["lich_su_tra_cuu.db"]


def test_export_failure_does_not_break_search(tmp_path, monkeypatch):
    monkeypatch.setenv("HISTORY_EXPORT_DIR", str(tmp_path / "missing"))
    DatabaseManager(str(tmp_path / "live.db")).export_copy()


def test_history_marks_old_scoring_method(tmp_path):
    db = DatabaseManager(str(tmp_path / "live.db"))
    db.log_fired_rules(db.log_prediction(FACTS, RESULT), ["R20_mediumrisk_combination"])
    db.log_fired_rules(db.log_prediction(FACTS, RESULT), ["R20_score_mediumrisk"])
    assert [r["current_method"] for r in db.get_history()] == [1, 0]
