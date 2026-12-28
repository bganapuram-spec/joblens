"""The ten fields, and the JSON schema the model is forced to follow."""
import copy
from enum import Enum

from pydantic import BaseModel, Field


class Seniority(str, Enum):
    intern='intern'; new_grad='new_grad'; mid='mid'; senior='senior'; unknown='unknown'


class Sponsorship(str, Enum):
    yes='yes'; no='no'; unknown='unknown'


class WorkMode(str, Enum):
    remote='remote'; hybrid='hybrid'; onsite='onsite'; unknown='unknown'


class JobExtraction(BaseModel):
    title: str
    seniority: Seniority
    min_yoe: float | None = None
    new_grad_eligible: bool | None = None
    visa_sponsorship: Sponsorship = Sponsorship.unknown
    work_mode: WorkMode = WorkMode.unknown
    locations: list[str] = Field(default_factory=list)
    salary_min: int | None = None
    salary_max: int | None = None
    required_skills: list[str] = Field(default_factory=list)


FIELDS = list(JobExtraction.model_fields)


def label_schema():
    """Every field is required, and lists are bounded so the model cannot loop forever."""
    s = copy.deepcopy(JobExtraction.model_json_schema())
    s["required"] = list(JobExtraction.model_fields)
    s["additionalProperties"] = False
    for prop in s["properties"].values():
        prop.pop("default", None)
    s["properties"]["locations"]["maxItems"] = 15
    s["properties"]["required_skills"]["maxItems"] = 40
    return s
