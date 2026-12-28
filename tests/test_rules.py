from joblens.rules import apply_rules

BASE = {"title": "Engineer", "seniority": "unknown", "min_yoe": None, "new_grad_eligible": None,
        "visa_sponsorship": "unknown", "work_mode": "unknown", "locations": [], "salary_min": None,
        "salary_max": None, "required_skills": []}


def fix(posting, **label):
    return apply_rules({**BASE, **label}, posting)


def test_level_comes_from_the_title():
    out = fix("title: Senior Data Engineer", title="Senior Data Engineer")
    assert (out["title"], out["seniority"], out["new_grad_eligible"]) == ("Data Engineer", "senior", False)


def test_tech_lead_is_a_role():
    assert fix("title: Tech Lead, Payments", title="Tech Lead, Payments")["title"] == "Tech Lead, Payments"


def test_years_decide_eligibility():
    assert fix("title: Engineer", min_yoe=3)["new_grad_eligible"] is False
    assert fix("title: Engineer", min_yoe=2)["new_grad_eligible"] is None
    assert fix("title: Engineer", min_yoe=1)["new_grad_eligible"] is True


def test_not_a_new_grad_role():
    assert fix("title: Engineer\nThis is not a new grad role.", new_grad_eligible=True)["new_grad_eligible"] is False


def test_nice_to_have_skills_are_dropped():
    posting = "title: Engineer\nRequirements:\nPython\n\nNice to have:\nKafka\n"
    assert fix(posting, required_skills=["Python", "Kafka"])["required_skills"] == ["Python"]


def test_office_days_mean_hybrid():
    assert fix("title: Engineer\nThree days a week in the office.", work_mode="onsite")["work_mode"] == "hybrid"


def test_sponsorship_needs_a_mention():
    assert fix("title: Engineer", visa_sponsorship="no")["visa_sponsorship"] == "unknown"
    assert fix("title: Engineer\nWe cannot sponsor visas.", visa_sponsorship="no")["visa_sponsorship"] == "no"


def test_locations_use_one_format():
    posting = "title: Engineer\nlocation: Austin, Texas\nDescription:\nHello"
    assert fix(posting)["locations"] == ["Austin, TX"]
    assert fix(posting, locations=["Remote", "NYC"])["locations"] == ["New York, NY"]
