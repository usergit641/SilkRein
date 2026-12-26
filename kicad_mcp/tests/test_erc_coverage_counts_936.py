"""#936 — enhanced_erc_report says what it looked at; 0 is no pass."""
from __future__ import annotations

from pathlib import Path

from silkrein.server import verify_summary as vs
from silkrein.server.command import verdict
from silkrein.server.tools import analysis

ROOT = Path("board.kicad_sch")

# One passive part, no regulator, no enable or reset pin.
DESCRIBED = {
    "components": [{"ref": "R1", "value": "10k", "lib_id": "Device:R",
                    "description": ""}],
    "nets": [
        {"code": "1", "name": "SIG",
         "nodes": [{"ref": "R1", "pin": "1", "pinfunction": "passive",
                    "pintype": "passive"}]},
        {"code": "2", "name": "GND",
         "nodes": [{"ref": "R1", "pin": "2", "pinfunction": "passive",
                    "pintype": "passive"}]},
    ],
}


def test_three_tools_agree_when_there_is_nothing_to_assess(monkeypatch):
    monkeypatch.setattr(analysis, "describe_project", lambda _path: DESCRIBED)

    bundled = analysis.enhanced_erc_report(str(ROOT))
    enable = analysis.analyze_enable_tree(str(ROOT))
    cycles = analysis.check_power_cycles_tool(str(ROOT))

    assert bundled["control_pins"] == enable["control_pins"] == 0
    assert bundled["dependencies"] == cycles["dependencies"] == 0
    assert bundled["cycles"]["cycle_count"] == cycles["cycle_count"] == 0

    # Empty contention / floating / cycles lists are not a pass (#936).
    _word, why, code = verdict.judge("enhanced_erc_report", bundled)
    assert code == 3
    assert "control pins: none, so nothing was looked at" in why
    assert "dependencies: none, so nothing was looked at" in why


def test_docstring_says_zero_is_no_pass():
    doc = analysis.enhanced_erc_report.__doc__ or ""
    assert "0 is no pass" in doc and "exits 3" in doc


def test_verify_summary_agrees_with_the_bundled_counts(monkeypatch):
    monkeypatch.setattr(analysis, "describe_project", lambda _path: DESCRIBED)
    bundled = analysis.enhanced_erc_report(str(ROOT))
    checks = vs.bring_up(ROOT, lambda _path: DESCRIBED)["checks"]
    assert checks["floating_control_pins"]["status"] == "not_assessed"
    assert checks["power_cycles"]["status"] == "not_assessed"
    assert bundled["control_pins"] == 0 and bundled["dependencies"] == 0
