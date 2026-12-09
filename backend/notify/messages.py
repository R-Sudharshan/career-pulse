from dataclasses import dataclass

MESSAGE_BUDGET = (
    3900  # Leave room for the subject under Telegram's 4096-character limit.
)
MAX_FIELD = 160


@dataclass(frozen=True)
class Entry:
    job_id: int
    title: str
    company: str
    score: float
    recommendation: str
    url: str

    def render(self) -> str:
        title = " ".join(self.title.split())[:MAX_FIELD]
        company = " ".join(self.company.split())[:MAX_FIELD]
        return f"{title} · {company} · {self.score:g}/100\n{self.recommendation[:MAX_FIELD]}\n{self.url}"


def batch(entries: list[Entry], telegram: bool) -> tuple[list[int], str]:
    ids, lines = [], []
    remaining = MESSAGE_BUDGET
    for entry in entries:
        line = entry.render()
        if telegram:
            size = len((line + "\n\n").encode("utf-16-le")) // 2
            if size > remaining:
                continue
            remaining -= size
        ids.append(entry.job_id)
        lines.append(line)
    return ids, "\n\n".join(lines)
