"""Code that corrects the model's answer using the posting text.

The model reads the facts. Rules that must always hold are applied here, because
a small model does not follow them every time. The steps run in this order:
level_and_title, skills_and_office, director_and_principal, places_and_visa.
"""
import re

LEVELS = {
    "intern": r"\bintern(ship)?s?\b",
    "new_grad": r"\b(junior|jr|entry[- ]level|new[- ](college[- ])?grad(uate)?s?|early[- ]career|recent (college |university )?grad(uate)?s?)\b",
    "mid": r"\b(mid|mid[- ](level|senior)|intermediate)\b",
    "senior": r"\b(senior|sr|staff|principal|lead)\b",
}
EXPLICIT = r"\b((?<!under)graduates?(?![ -](degree|school|level|study|studies|program|coursework))|new[- ](college[- ])?grads?|graduating|class of 20\d\d)\b"


def has(pattern, text):
    return re.search(pattern, text or "", re.I) is not None


# --- 1. level words, title and new-grad eligibility ---
LEVEL_WORDS = (r"\b(junior|jr|senior|sr|staff|lead|interns?|internship|"
               r"entry[- ]level|new[- ](college[- ])?grad(uate)?)\b\.?")


def clean_title(title):
    t = re.sub(LEVEL_WORDS, " ", title, flags=re.I)
    t = re.sub(r"\(\s*\)|\[\s*\]", " ", t)
    t = re.sub(r"\s+([,)])", r"\1", " ".join(t.split()))
    return t.strip(" -–—,:|/") or title


def seniority(label, posting):
    """The policy needs a level word, so take it from the advertised title."""
    named = [k for k, p in LEVELS.items() if has(p, posting.split("\n", 1)[0])]
    if len(named) == 1:
        return named[0]
    if not named and label["seniority"] == "intern" and has(LEVELS["intern"], posting):
        return "intern"
    return "unknown"


def eligibility(label, posting):
    level, yoe = label["seniority"], label["min_yoe"]
    if level == "intern":
        return False
    if has(EXPLICIT, posting):
        return label["new_grad_eligible"]  # the posting may decide it itself
    if level == "senior" or (yoe is not None and yoe >= 3):
        return False
    if yoe is not None and yoe > 1:
        return None
    if level == "new_grad" or yoe is not None:
        return True
    return None


def level_and_title(label, posting):
    label = {**label, "seniority": seniority(label, posting)}
    return {**label, "title": clean_title(label["title"]),
            "new_grad_eligible": eligibility(label, posting)}


# --- 2. preferred skills and hybrid work ---
NOT_GRAD = (r"\bnot (?:a |an |for |open to |suitable for |intended for )*"
            r"(?:new|recent)[- ](?:college[- ])?grad|"
            r"\bnew[- ](?:college[- ])?grads? (?:are|is|will) not\b")
HEADING = re.compile(
    r"^[ \t•*#-]*(?:[\w'’&/, -]{0,30}\b)?(?:preferred|nice[- ]to[- ]haves?|desired|"
    r"bonus|good to have|stand out|extra credit|even better|a plus)\b[^.\n]{0,45}$", re.I | re.M)
END = re.compile(  # the next heading: short, no full stop, usual heading words
    r"^[ \t#*]*(?:about|benefits?|compensation|salary|pay|perks|why|what (?:we|you)|who|how|key"
    r"|our|responsibilities|requirements?|required|minimum|basic|must|duties|equal|location"
    r"|additional info|work|education|the role|you will|you are)\b[^.\n]{0,45}$", re.I | re.M)
DAY = r"(?:mondays?|tuesdays?|wednesdays?|thursdays?|fridays?)"
OFFICE = re.compile(
    rf"(?:on-?site|in[- ](?:the |our )?office|in[- ]person)[^.\n]{{0,40}}?{DAY}(?:,? (?:and )?{DAY}){{1,3}}"
    r"|\b(?:2|3|4|two|three|four)(?:\s*(?:-|to)\s*\d)? days?(?: (?:a|per|each|/) ?week)? (?:on-?site|in[- ](?:the |our )?office|in[- ]person)"
    r"|(?:on-?site|in[- ](?:the |our )?office|in[- ]person)[^.\n]{0,15}\b(?:2|3|4|two|three|four) days? (?:a|per|each) week",
    re.I)


def mentions(skill, text):
    parts = [p for p in re.split(r"/", skill) if p] if skill.count("/") == 1 else [skill]
    return any(re.search(rf"(?<![\w+#]){re.escape(p)}(?![\w+#])", text, re.I) for p in parts)


def preferred_only(skills, posting):
    outside, inside, end = "", "", 0
    for m in HEADING.finditer(posting):
        if m.start() < end:
            continue
        stop = END.search(posting, m.end() + 1)
        outside += posting[end:m.start()]
        end = stop.start() if stop else len(posting)
        inside += posting[m.end():end] + "\n"
    outside += posting[end:]
    return [s for s in skills if mentions(s, inside) and not mentions(s, outside)]


def skills_and_office(label, posting):
    out = level_and_title(label, posting)
    if has(NOT_GRAD, posting):
        out["new_grad_eligible"] = False
    drop = set(preferred_only(out["required_skills"], posting))
    out["required_skills"] = [s for s in out["required_skills"] if s not in drop]
    if out["work_mode"] == "onsite" and OFFICE.search(posting):
        out["work_mode"] = "hybrid"
    return out


# --- 3. two more title words ---
DIRECTOR = r"(?<!to )(?<!to the )\bdirector\b"
PRINCIPAL = re.compile(r"\bprincipal\s+(?=\w)(?!investigator)", re.I)


def director_and_principal(label, posting):
    out = skills_and_office(label, posting)
    out["title"] = PRINCIPAL.sub("", out["title"])
    first = posting.split("\n", 1)[0]
    if out["seniority"] == "unknown" and first.lower().startswith("title:") and has(DIRECTOR, first):
        out["seniority"] = "senior"
        if not has(EXPLICIT, posting):  # same exception as the other senior titles
            out["new_grad_eligible"] = False
    return out


# --- 4. locations, sponsorship and remote ---
STATES = dict(p.split(":") for p in """alabama:AL alaska:AK arizona:AZ arkansas:AR california:CA colorado:CO
connecticut:CT delaware:DE florida:FL georgia:GA hawaii:HI idaho:ID illinois:IL indiana:IN iowa:IA kansas:KS
kentucky:KY louisiana:LA maine:ME maryland:MD massachusetts:MA michigan:MI minnesota:MN mississippi:MS missouri:MO
montana:MT nebraska:NE nevada:NV new_hampshire:NH new_jersey:NJ new_mexico:NM new_york:NY north_carolina:NC
north_dakota:ND ohio:OH oklahoma:OK oregon:OR pennsylvania:PA rhode_island:RI south_carolina:SC south_dakota:SD
tennessee:TN texas:TX utah:UT vermont:VT virginia:VA washington:WA west_virginia:WV wisconsin:WI wyoming:WY""".split())
STATES = {k.replace("_", " "): v for k, v in STATES.items()}
CITIES = {"new york": "New York, NY", "nyc": "New York, NY", "new york city": "New York City, NY",
          "san francisco": "San Francisco, CA", "san francisco bay area": "San Francisco, CA",
          "los angeles": "Los Angeles, CA", "seattle": "Seattle, WA", "boston": "Boston, MA",
          "chicago": "Chicago, IL", "austin": "Austin, TX", "dallas": "Dallas, TX", "denver": "Denver, CO",
          "atlanta": "Atlanta, GA", "houston": "Houston, TX", "philadelphia": "Philadelphia, PA",
          "san diego": "San Diego, CA", "san jose": "San Jose, CA", "washington dc": "Washington, DC",
          "washington, d.c.": "Washington, DC"}
COUNTRY = r"(?:united states(?: of america)?|u\.?s\.?a?\.?)"
VISA = re.compile(r"sponsor|visas?\b|h-?1b|citizen|work authori[sz]ation|authori[sz]ed to work|right to work"
                  r"|green card|permanent resident|clearance|\bopt\b|\bcpt\b|u\.?s\.? persons?\b|\bitar\b"
                  r"|immigration", re.I)
TECH_LEAD = re.compile(r"\b(tech(?:nical)?|team) lead\b", re.I)


def place(loc):
    """One location as "City, ST", "United States", or None when it is not a place."""
    t = re.sub(r"\s*\((?:remote|hybrid|on-?site)\)|\b(?:remote|hybrid)\b\s*[-–,:]?\s*", "", loc, flags=re.I)
    t = re.sub(r"\s+metro(?:politan)? area$", "", t.strip(" -–,"), flags=re.I)
    if not t:
        return None
    if re.fullmatch(COUNTRY, t, re.I):
        return "United States"
    t = re.sub(rf",\s*{COUNTRY}$", "", t, flags=re.I)
    if t.lower() in CITIES:
        return CITIES[t.lower()]
    city, _, state = t.rpartition(", ")
    return f"{city}, {STATES[state.lower()]}" if city and state.lower() in STATES else t


def locations(found, posting):
    out = list(dict.fromkeys(p for p in map(place, found) if p))
    head = re.search(r"^location: (.+)$", posting.split("\nDescription:", 1)[0], re.M)
    home = place(head.group(1)) if head else None
    if home and re.fullmatch(r"[^,;]+, [A-Z]{2}", home) and home.rsplit(" ", 1)[1] in STATES.values():
        # A model answer that is only the state ("TX") is replaced by the full place.
        out = [p for p in out if not (p.upper() == home[-2:] or p.lower() == home[:-4].lower()
                                      or STATES.get(p.lower()) == home[-2:])]
        if not out:
            out = [home]
    return out


def apply_rules(label, posting):
    title = TECH_LEAD.sub(lambda m: m.group(1) + "Leadkeep", label["title"])
    out = director_and_principal({**label, "title": title}, posting)
    out["title"] = out["title"].replace("Leadkeep", " Lead")
    out["locations"] = locations(out["locations"], posting)
    if not VISA.search(posting):
        out["visa_sponsorship"] = "unknown"
    if re.search(r"^workplace_type: remote\s*$", posting.split("\nDescription:", 1)[0], re.I | re.M):
        out["work_mode"] = "remote"
    return out
