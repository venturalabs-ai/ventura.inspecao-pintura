"""Command-line interface for deterministic inspection assessments."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from ..application.agent import InspectionAgent
from ..domain.models import Inspection


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ventura-inspecao-pintura",
        description="Avalia dados de inspeção de pintura industrial.",
    )
    parser.add_argument("inspection", type=Path, help="Arquivo JSON da inspeção")
    parser.add_argument(
        "--nominal-dft",
        type=float,
        required=True,
        help="DFT nominal em micrômetros",
    )
    parser.add_argument("--minimum-delta-t", type=float, default=3.0)
    parser.add_argument("--maximum-rh", type=float)
    return parser


def run_assessment(args: argparse.Namespace) -> dict[str, Any]:
    payload = json.loads(args.inspection.read_text(encoding="utf-8"))
    inspection = Inspection.model_validate(payload)
    assessment = InspectionAgent().assess(
        inspection,
        nominal_dft_micrometers=args.nominal_dft,
        minimum_delta_t_c=args.minimum_delta_t,
        maximum_relative_humidity_percent=args.maximum_rh,
    )
    return {
        "inspection_id": str(inspection.inspection_id),
        "final_decision": assessment.final_decision.value,
        "environmental": {
            "decision": assessment.environmental.decision.value,
            "reason": assessment.environmental.reason,
            "evidence": assessment.environmental.evidence,
        },
        "dft": {
            "decision": assessment.dft.decision.value,
            "reason": assessment.dft.reason,
            "evidence": assessment.dft.evidence,
        },
        "requires_human_review": assessment.final_decision.value == "human_review",
    }


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = run_assessment(args)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"success": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps({"success": True, "assessment": result}, ensure_ascii=False, indent=2))
    return 0
