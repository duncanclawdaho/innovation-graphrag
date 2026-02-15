def score_whitespace(science_momentum: float, patent_crowding: float, translation_gap: float, feasibility: float, risk: float) -> float:
    return science_momentum - patent_crowding + translation_gap + feasibility - risk
