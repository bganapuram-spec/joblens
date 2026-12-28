"""The extraction prompt: rules, one made-up worked example, then the posting."""
import json

RULES = '''Extract facts from a job posting into JSON. Use only what the posting states. When the description and the metadata lines at the top disagree, trust the description.

FIELDS
title (string): the advertised role, keeping its specialization or team. Remove level words: Junior, Entry Level, New Grad, Senior, Sr, Staff, Lead, Intern, Internship.
seniority (string): "intern", "new_grad", "mid", "senior" or "unknown". Decide only from level words:
  - Intern or Internship -> "intern"
  - Junior, Entry Level, New Grad -> "new_grad"
  - Mid-level or Intermediate -> "mid"
  - Senior, Sr, Staff, Principal, Lead -> "senior"
  - no level word, or conflicting level words -> "unknown". Years of experience are NOT a level word.
min_yoe (number or null): minimum mandatory years.
  - "2-4 years" -> 2; "3+ years" -> 3; "0-1 year" -> 0
  - several requirements that all apply -> the largest
  - alternatives, such as fewer years with a higher degree -> the smallest
  - preferred experience, or no number stated -> null. Never write 0 unless the posting states it.
new_grad_eligible (true, false or null): check in this order:
  1. internship -> false
  2. posting welcomes or excludes graduates -> true or false
  3. senior role, or min_yoe of 3 or more -> false
  4. min_yoe above 1 and below 3 -> null
  5. entry-level role, or min_yoe of 0 to 1 -> true
  6. otherwise -> null
  Citizenship and visa rules never affect this field.
visa_sponsorship (string, always quoted): "yes" if sponsorship is offered or possible; "no" if it is denied, or citizenship or permanent residence is required; otherwise "unknown". Being "authorized to work" is "unknown".
work_mode (string, always quoted): "remote", "hybrid", "onsite" or "unknown". Regular required office days with remote days -> "hybrid".
locations (list of strings): where this job is based, written "City, ST". [] if not stated.
salary_min, salary_max (integer or null): ANNUAL base pay in dollars. One fixed salary goes in both. Hourly, daily or monthly pay -> null for both. Never convert hourly pay to annual.
required_skills (list of strings): mandatory technical skills only, not preferred ones.
  - one short name per item: "MySQL/Oracle" -> "MySQL", "Oracle"; "frameworks (e.g., Spring)" -> "Spring"
  - drop versions and filler: "Java 11+" -> "Java"
  - no soft skills, degrees or spoken languages
'''

_POSTING = '''title: Junior Data Platform Engineer, Payments
company: Example Co
location: United States
salary_range: $41/hr - $48/hr
Description:
Hybrid role in Tulsa, OK, three days a week in the office. You need at least 1 year of SQL and 2 years of Python 3.10+ development, plus streaming tools (Kafka/Flink). Terraform is a plus. You must be authorized to work in the US.'''

_LABEL = {
    "title": "Data Platform Engineer, Payments",
    "seniority": "new_grad",
    "min_yoe": 2,
    "new_grad_eligible": None,
    "visa_sponsorship": "unknown",
    "work_mode": "hybrid",
    "locations": ["Tulsa, OK"],
    "salary_min": None,
    "salary_max": None,
    "required_skills": ["SQL", "Python", "Kafka", "Flink"],
}

_LABEL_TASK = '''
Return one JSON object with exactly these ten keys, in this order. Strings must be in double quotes, including "unknown".
'''


def build_prompt(posting):
    return (
        f"{RULES}{_LABEL_TASK}\nEXAMPLE POSTING\n{_POSTING}\n\nEXAMPLE JSON\n"
        f"{json.dumps(_LABEL)}\n\nPOSTING\n{posting}\n\nJSON\n"
    )
