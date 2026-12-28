"""The batch runner, with a fake model so no download is needed."""
import json

from joblens.batch import open_db, results, run

ANSWER = {"title": "Engineer", "seniority": "unknown", "min_yoe": None, "new_grad_eligible": None,
          "visa_sponsorship": "unknown", "work_mode": "unknown", "locations": [], "salary_min": None,
          "salary_max": None, "required_skills": []}


def test_same_posting_is_processed_once(tmp_path):
    calls = []
    ask = lambda text: calls.append(text) or json.dumps(ANSWER)
    db = open_db(tmp_path / "jobs.sqlite")
    run(["title: A", "title: A", "title: B"], db, ask)
    run(["title: A", "title: B", "title: C"], db, ask)
    assert calls == ["title: A", "title: B", "title: C"]


def test_stopped_run_keeps_finished_work(tmp_path):
    path = tmp_path / "jobs.sqlite"

    def stops_at_b(text):
        if text == "title: B":
            raise KeyboardInterrupt
        return json.dumps(ANSWER)

    try:
        run(["title: A", "title: B"], open_db(path), stops_at_b)
    except KeyboardInterrupt:
        pass
    calls = []
    run(["title: A", "title: B"], open_db(path), lambda t: calls.append(t) or json.dumps(ANSWER))
    assert calls == ["title: B"]


def test_failure_is_tried_twice_recorded_and_skipped(tmp_path):
    calls = []

    def ask(text):
        calls.append(text)
        return "not json" if text == "title: bad" else json.dumps(ANSWER)

    db = open_db(tmp_path / "jobs.sqlite")
    run(["title: bad", "title: good"], db, ask)
    assert calls == ["title: bad", "title: bad", "title: good"]
    assert dict(db.execute("SELECT text, status FROM jobs")) == {"title: bad": "failed", "title: good": "ok"}
    assert len(list(results(db))) == 1
