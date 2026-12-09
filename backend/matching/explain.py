def recommend(total: float | None, reasons: list[str]) -> str:
    if reasons:
        return "Disqualified: " + "; ".join(reasons)
    if total is None:
        return "Insufficient evidence to score this job."
    if total >= 75:
        return "Worth a closer look based on the available evidence."
    return "Review the gaps before applying."
