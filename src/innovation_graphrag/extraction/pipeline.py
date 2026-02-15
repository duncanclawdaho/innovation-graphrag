from dataclasses import dataclass


@dataclass
class ExtractedFact:
    subject: str
    predicate: str
    obj: str
    confidence: float


def extract_stub(text: str) -> list[ExtractedFact]:
    if not text:
        return []
    return [ExtractedFact("method-x", "IMPROVES", "metric-y", 0.73)]
