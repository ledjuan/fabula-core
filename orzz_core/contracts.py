"""Small, provider-neutral contracts. Extensions are trusted local Python code."""
from dataclasses import dataclass
from typing import Protocol, Any
import json
import hashlib

def canonical(value: Any) -> str:
    """Canonical JSON for reproducible evidence, not a signature."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)

def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()

@dataclass(frozen=True)
class ProduceRequest:
    task_id: str
    attempt: int
    context_json: str
    feedback: tuple[str, ...]

@dataclass(frozen=True)
class ReviewRequest:
    task_id: str
    artifact_json: str
    context_json: str

@dataclass(frozen=True)
class Verdict:
    passed: bool
    observation: str

class Producer(Protocol):
    def produce(self, request: ProduceRequest) -> Any: ...

class Reviewer(Protocol):
    def review(self, request: ReviewRequest) -> Verdict: ...
