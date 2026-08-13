import json
from pathlib import Path

from ventura_inspecao_pintura.interfaces.cli import main


def test_cli_returns_human_review_for_passing_data(tmp_path: Path, capsys: object) -> None:
    payload = {
        "asset": "Pipe Rack PR-01",
        "coating_system": "Epoxy + PU",
        "specification_reference": "PIP-001",
        "environmental_conditions": [
            {
                "air_temperature_c": 29,
                "surface_temperature_c": 31,
                "relative_humidity_percent": 72,
                "dew_point_c": 25,
                "instrument_id": "TH-001",
            }
        ],
        "thickness_measurements": [
            {
                "kind": "DFT",
                "value_micrometers": 252,
                "location": "S-01",
                "coat": "final",
                "instrument_id": "DFT-001",
            }
        ],
    }
    path = tmp_path / "inspection.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    assert main([str(path), "--nominal-dft", "250"]) == 0
    output = capsys.readouterr().out  # type: ignore[attr-defined]
    assert '"final_decision": "human_review"' in output
    assert '"requires_human_review": true' in output
