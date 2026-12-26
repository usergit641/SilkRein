"""One differential-pair name recogniser for the whole product (#852)."""
from __future__ import annotations

import pytest
from silkrein.core.analysis.length_match import find_diff_pairs as length_find
from silkrein.core.diff_pair_names import canonical_pair_key, find_diff_pairs, half_pairs

SPELLINGS = [
    ("USB_DP", "USB_DN"),
    ("USB_DM", "USB_DP"),
    ("DP", "DN"),
    ("ETH_TXP", "ETH_TXN"),
    ("TX0+", "TX0-"),
    ("HDMI_D0+", "HDMI_D0-"),
    ("CANH", "CANL"),
    ("CAN_H", "CAN_L"),
    ("LVDS_CLKP", "LVDS_CLKN"),
    ("LVDS_TX_P", "LVDS_TX_N"),
    ("RS485_A", "RS485_B"),
    ("PCIE_TX_DP", "PCIE_TX_DN"),
    ("USB_DP_CONN", "USB_DN_CONN"),
    ("CLK_POS", "CLK_NEG"),
    ("/USB_DP", "/USB_DN"),
    ("Net-(U6-DP1)", "Net-(U6-DM1)"),
    ("Net-(J1-D+)", "Net-(J1-D-)"),
    ("RX_P", "RX_N"),
    ("RX+", "RX-"),
    ("CLK_P", "CLK_N"),
]

MUST_NOT_PAIR = [
    ("MOSI", "MISO"),
    ("U1_EN_P", "U2_EN_N"),
    ("BUS_A", "BUS_B"),
    ("I2C_SDA", "I2C_SCL"),
    ("EN_P", "EN_N"),
]


@pytest.mark.parametrize(("pos", "neg"), SPELLINGS)
def test_every_spelling_pairs(pos, neg):
    got = find_diff_pairs([pos, neg])
    assert len(got) == 1
    assert set(got[0]) == {pos, neg}
    assert length_find([pos, neg]) == got


@pytest.mark.parametrize(("a", "b"), MUST_NOT_PAIR)
def test_names_that_must_not_pair(a, b):
    assert find_diff_pairs([a, b]) == []


def test_half_pairs_and_canonical_keys():
    assert find_diff_pairs(["CANH", "CANL", "VCC"]) == [("CANH", "CANL")]
    assert half_pairs(["CANH", "CANL", "VCC", "USB_DP"]) == ["USB_DP"]
    assert canonical_pair_key("/USB_DP") == (canonical_pair_key("USB_DN")[0], 0)


def test_duplicate_core_recognisers_are_gone():
    from silkrein.analysis.analysis import annotate
    from silkrein.core.analysis import length_match

    assert not hasattr(annotate, "_POLARITY_SUBS")
    assert length_match.find_diff_pairs is find_diff_pairs
