"""One differential-pair name recogniser for the whole product (#852).

Signal nets can spell polarity in many ways (``USB_DP/USB_DN``, ``CANH/CANL``,
``HDMI_D0+/HDMI_D0-``, ``/USB_DP``, ``Net-(U6-DP1)/Net-(U6-DM1)``, …). This
module owns the spelling table so length-match analysis, annotation, impedance
and review all agree on the same pairs.

``POLARITY_SUBS`` is ordered most-specific first. A net's canonical key is its
name with the last matching polarity token replaced by ``<POL>`` plus rank 0
(positive) or 1 (negative). Two nets pair when they share the canonical base
and have opposite ranks, and the base is not a known non-pair signal family.
"""
from __future__ import annotations

import re
from collections import defaultdict

POLARITY_SUBS: list[tuple[str, str]] = [
    ("_DP_CONN", "_DN_CONN"),  # USB_DP_CONN / USB_DN_CONN
    ("_DP", "_DN"),            # ETH_TX_DP / ETH_TX_DN, PCIE_TX_DP / DN
    ("_DP", "_DM"),            # USB_DP / USB_DM
    ("DP", "DN"),              # DP / DN
    ("DP", "DM"),              # USB_DP / USB_DM, Net-(U6-DP1) / DM1
    ("_POS", "_NEG"),          # CLK_POS / CLK_NEG
    ("POS", "NEG"),
    ("D+", "D-"),              # USB D+ / D-
    ("+", "-"),                # HDMI_D0+ / HDMI_D0-, TX0+ / TX0-
    ("TX_P", "TX_N"),          # LVDS_TX_P / LVDS_TX_N
    ("RX_P", "RX_N"),
    ("CLK_P", "CLK_N"),
    ("TXP", "TXN"),            # LVDS_CLKP / CLKN, ETH_TXP / TXN
    ("RXP", "RXN"),
    ("CLKP", "CLKN"),
    ("TX+", "TX-"),
    ("RX+", "RX-"),
    ("CAN_H", "CAN_L"),
    ("CANH", "CANL"),
    ("_H", "_L"),
    ("_P", "_N"),              # generic _P / _N (strip leading / first)
    ("RS485_A", "RS485_B"),
]

# Families that carry P/N or H/L suffixes but are not differential pairs.
_FORBIDDEN_BASES = frozenset({"EN", "RST", "CS", "OE", "A", "B"})


def canonical_pair_key(name: str) -> tuple[str, int] | None:
    """Return ``(canonical_base, polarity_rank)`` for ``name``, else ``None``."""
    s = name.lstrip("/")
    for pos, neg in POLARITY_SUBS:
        for token, rank in ((pos, 0), (neg, 1)):
            i = s.rfind(token)
            if i < 0:
                continue
            # Anchor at the name's tail (allowing a trailing pin number and
            # closing parens, as in ``Net-(U6-DP1)``) so ``DM`` inside ``HDMI``
            # is never mistaken for polarity.
            tail = s[i + len(token):]
            if tail and not re.fullmatch(r"[\d)]*", tail):
                continue
            base = (s[:i] + "<POL>" + tail).upper()
            if base.replace("<POL>", "").strip("_") in _FORBIDDEN_BASES:
                return None
            return (base, rank)
    return None


def find_diff_pairs(net_names: list[str]) -> list[tuple[str, str]]:
    """Pair differential nets by name convention; positive leg first.

    Returns ``[(positive_name, negative_name), ...]`` in deterministic order.
    A name pair only when both sides resolve to the same canonical base with
    opposite polarity ranks; names that do not pair are ignored.
    """
    by_base: dict[str, dict[int, str]] = defaultdict(dict)
    for name in sorted(set(net_names)):
        key = canonical_pair_key(name)
        if key is not None:
            base, rank = key
            by_base[base].setdefault(rank, name)
    return [(legs[0], legs[1]) for _base, legs in sorted(by_base.items())
            if 0 in legs and 1 in legs and legs[0] != legs[1]]


def half_pairs(net_names: list[str]) -> list[str]:
    """Names that look like one half of a differential pair but have no partner."""
    paired = {n for pair in find_diff_pairs(net_names) for n in pair}
    return [n for n in sorted(set(net_names))
            if n not in paired and canonical_pair_key(n) is not None]


def no_pair_reason(
    net_names: list[str],
    base: str = "no differential pair recognised",
) -> str:
    """A review/measurement reason that names unpaired polarity-looking nets."""
    halves = half_pairs(net_names)
    if not halves:
        return base
    return (f"{base}. Nets that look like one half: "
            + ", ".join(sorted(halves)[:8])
            + ". Pass groups=[...] or name the pair in the spec.")


__all__ = ["POLARITY_SUBS", "canonical_pair_key", "find_diff_pairs",
           "half_pairs", "no_pair_reason"]
