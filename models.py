from datetime import date
from typing import Literal
from pydantic import BaseModel


Action = Literal[
    "CORRECT_AND_RESUBMIT",
    "APPEAL",
    "WRITE_OFF_REQUEST",
    "NO_ACTION"
]

C = "CORRECT_AND_RESUBMIT"
A = "APPEAL"
W = "WRITE_OFF_REQUEST"
N = "NO_ACTION"


class Result(BaseModel):
    line_id: str
    action: Action | None = None
    deadline: date | None = None

    status: Literal[
        "READY",
        "PENDING_APPROVAL",
        "NEEDS_REVIEW"
    ]

    reason: str
    citations: list[str]
