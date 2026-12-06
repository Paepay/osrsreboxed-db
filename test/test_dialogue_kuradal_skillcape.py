"""Kuradal sells the Slayer cape the way Duradel does (PaeScape/PaeScape_Issues#358).

The cached Transcript:Kuradal (revision 15284912) sent "Great; I've always wanted
one!" straight to "Well, come back and see me when you do.", so the cape could never
be bought. The Wiki fixed the page on 2 November 2026; refresh it with
``python -m scripts.dialogues.update --offline --refresh-page "Transcript:Kuradal"``.
"""

import json

import config

OPTION = "Great; I've always wanted one!"
CONDITIONS = [
    "If the player does not have at least 99,000 coins:",
    "If the player has at least 99,000 coins but not enough inventory space:",
    "If the player has at least 99,000 coins and enough inventory space:",
]


def records():
    return json.loads(
        (config.DOCS_PATH / "npc-dialogues.json").read_text(encoding="utf-8")
    )


def options(value, text):
    if isinstance(value, dict):
        if value.get("text") == text and "steps" in value:
            yield value
        for child in value.values():
            yield from options(child, text)
    elif isinstance(value, list):
        for child in value:
            yield from options(child, text)


def purchase(name):
    (option,) = options(records()[name], OPTION)
    return option


def test_duradel_checks_coins_then_space_then_hands_over_the_cape():
    steps = purchase("Duradel")["steps"]
    assert [s["text"] for s in steps if s.get("type") == "condition"] == CONDITIONS


def test_kuradal_has_the_same_three_conditions():
    steps = purchase("Kuradal")["steps"]
    assert [s["text"] for s in steps if s.get("type") == "condition"] == CONDITIONS
    (handed,) = [s for s in steps if s.get("text") == CONDITIONS[2]]
    assert any(
        step.get("action") == "receive" and "Slayer cape" in step.get("text", "")
        for step in handed["steps"]
    )


def test_kuradal_is_cached_from_a_revision_after_the_fix():
    pages = json.loads(
        (config.DATA_PATH / "dialogues" / "wiki-pages.json").read_text(encoding="utf-8")
    )
    assert pages["Transcript:Kuradal"]["revision"] >= 15390034
