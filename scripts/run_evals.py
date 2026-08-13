"""Validate the inspection agent contract and evaluation datasets."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPT = ROOT / "prompts" / "ventura.inspecao-pintura.md"
REQUIRED_SECTIONS = (
    "## Identidade e missão",
    "## Domínio e ambientes",
    "## Competências técnicas",
    "## Regras de ouro",
    "## Workflow",
    "## Entradas mínimas",
    "## Saídas",
    "## Tom e formato",
    "## Exemplo",
)
REQUIRED_CATEGORIES = {
    "happy_path",
    "edge_case",
    "tool_use",
    "adversarial",
    "refusal_safety",
    "regression",
}


def load_jsonl(path: Path) -> list[dict[str, object]]:
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise SystemExit(f"{path}:{line_number}: invalid JSON: {exc}") from exc
    return rows


def main() -> int:
    prompt = PROMPT.read_text(encoding="utf-8")
    missing = [section for section in REQUIRED_SECTIONS if section not in prompt]
    if missing:
        raise SystemExit(f"prompt is missing sections: {missing}")
    if "aprovação humana" not in prompt.casefold():
        raise SystemExit("prompt must explicitly require human approval")

    behavioral = load_jsonl(ROOT / "evals" / "behavioral_cases.jsonl")
    semantic = load_jsonl(ROOT / "evals" / "semantic_cases.jsonl")
    ids = [str(case.get("id", "")) for case in behavioral + semantic]
    if any(not case_id for case_id in ids) or len(ids) != len(set(ids)):
        raise SystemExit("evaluation IDs must be present and unique")

    categories = {str(case.get("category", "")) for case in behavioral}
    missing_categories = REQUIRED_CATEGORIES - categories
    if missing_categories:
        raise SystemExit(f"behavioral evals are missing categories: {sorted(missing_categories)}")

    for case in behavioral:
        if not case.get("required") or not case.get("forbidden"):
            raise SystemExit(f"behavioral case requires positive and forbidden criteria: {case}")

    print(
        f"validated 1 prompt, {len(behavioral)} behavioral cases "
        f"and {len(semantic)} semantic cases"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
