"""Deterministic checks with explicit missing-field and type handling."""
from dataclasses import dataclass
from typing import Any
from .contracts import canonical

@dataclass(frozen=True)
class Check:
    id: str
    path: tuple[str, ...]
    op: str
    expected: Any = None

    def evaluate(self, artifact: Any) -> dict:
        value = artifact
        for key in self.path:
            if not isinstance(value, dict) or key not in value:
                return {"id": self.id, "passed": False, "path": list(self.path), "reason": "missing field"}
            value = value[key]
        if self.op == "present":
            ok = True
        elif self.op == "equals":
            ok = canonical(value) == canonical(self.expected)
        elif self.op == "nonempty":
            ok = isinstance(value, (str, list, dict)) and len(value) > 0
        else:
            raise ValueError(f"unknown check operation: {self.op}")
        record = {"id": self.id, "path": list(self.path), "passed": ok, "reason": "verified" if ok else f"{self.op} failed"}
        if self.op == "equals":
            record.update({"expected": self.expected, "observed": value})
        return record
