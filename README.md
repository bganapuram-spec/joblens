# JobLens

**Reads a messy job posting and returns ten clean fields, using a small AI model that runs on a laptop.**

It answers what a job seeker wants to know: Is it open to new grads? Do they sponsor visas? Is it remote? Which skills are required, and which are only nice to have?

## Example

> **Senior Backend Engineer, Orders**, Austin, Texas, $140,000 - $170,000. We work in the office Tuesday, Wednesday and Thursday. 4+ years with Python, plus PostgreSQL and Docker. Nice to have: Kafka and Terraform. We are not able to sponsor visas for this role.

```json
{"title": "Backend Engineer, Orders", "seniority": "senior", "min_yoe": 4.0, "new_grad_eligible": false,
 "visa_sponsorship": "no", "work_mode": "hybrid", "locations": ["Austin, TX"],
 "salary_min": 140000, "salary_max": 170000, "required_skills": ["Python", "PostgreSQL", "Docker"]}
```

Kafka is left out because it is only nice to have, and three office days a week becomes "hybrid".

## How it works

1. **The model reads.** Qwen3.5 4B runs through Ollama and is forced to answer in a fixed JSON format.
2. **Code checks.** Rules that must always hold are written in Python, because a small model doesn't follow them every time.
3. **Everything is saved.** Results go into SQLite one by one. A stopped run picks up where it left off, repeats are skipped, and one bad posting can't stop the rest.

## Results

Scored once on 246 postings kept aside until the end, from employers not used while building it:

| | Score |
|---|---|
| Model alone | 0.819 |
| Model + rules | **0.891** |

Strongest: salary (0.99) and visa sponsorship (0.97). Weakest: job title (0.67, exact match only) and skills (0.75).

In its largest run it finished 496 of 496 postings with no failures, at about 17 seconds each on a Mac.

**Limits.** The labels for those 246 postings were made by a larger AI model with automatic checks, not by people, so the score means "agrees with a stronger model". On 79 postings from a different source, an earlier version of the rules scored 0.851.

## What didn't work

I first fine-tuned a smaller model on postings I generated. It scored **0.97 on synthetic data and 0.10 on real postings**. It had learned my templates, not the task, so I dropped it. A better prompt, a fixed output format and a few rules worked much better.

## Run it

Needs Python 3.11 and [Ollama](https://ollama.com).

```bash
pip install -r requirements.txt
ollama pull qwen3.5:4b
python -m joblens.batch examples/postings.jsonl
python -m pytest          # no model needed
```

| File | What it does |
|---|---|
| `joblens/prompt.py` | The instructions and one made-up example |
| `joblens/schema.py` | The ten fields |
| `joblens/rules.py` | The checks applied after the model |
| `joblens/batch.py` | Runs many postings safely |
| `joblens/metrics.py` | Scoring |

The postings used for testing aren't included, because they belong to the companies that wrote them. The two examples here are made up.
