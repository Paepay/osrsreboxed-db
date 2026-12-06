"""The Wilderness Slayer Cave's supply pool, ``{{WildernessSlayerCaveDropTable}}``.

Backport of master's e34b0cb68b3 pool export to the tsps pin line: the template was never read, so
the cave monsters had no blighted supplies, Justine's stuff or scrolls (PaeScape/PaeScape_Issues#362).
"""

import json
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

from scripts.drops import drops_tables, drops_wikitext, included_tables

DATA = Path(__file__).parents[1] / "data"


def item(item_id, name):
    return SimpleNamespace(
        id=item_id,
        name=name,
        wiki_name=name,
        tradeable_on_ge=True,
        duplicate=False,
        noted=False,
        placeholder=False,
        stacked=None,
    )


def corpus():
    monsters = DATA / "monsters/monsters-wiki-page-text.json"
    includes = DATA / "drops/included-templates-wiki-page-text.json"
    pages = json.loads(monsters.read_text(encoding="utf-8"))
    templates = {
        title.split(":", 1)[1]: text
        for title, text in json.loads(includes.read_text(encoding="utf-8")).items()
    }
    return pages, templates


def test_without_the_template_source_a_page_is_read_as_before():
    pages, _ = corpus()
    tables = drops_wikitext.parse_all_drop_tables(pages["Black demon"])
    assert not any(d.roll_group for t in tables for d in t.drops)


def test_every_cave_supply_pool_drops_one_row_at_the_pages_access_chance():
    pages, templates = corpus()
    chances = {}
    for title, page in pages.items():
        if not included_tables.exclusive_tertiary_titles(page):
            continue
        for table in drops_wikitext.parse_all_drop_tables(
            page, included_templates=templates, page_title=title
        ):
            rows = [d for d in table.drops if d.roll_group]
            if rows:
                assert title not in chances, title
                assert len(rows) == 23, title
                assert all(d.section == drops_wikitext.SECTION_TERTIARY for d in rows)
                chances[title] = (
                    sum(Fraction(d.rarity) for d in rows),
                    table.npc_ids,
                )

    assert {title: chance for title, (chance, _) in chances.items()} == {
        "Abyssal demon": Fraction(80, 100),
        "Ankou": Fraction(66, 100),
        "Black demon": Fraction(91, 100),
        "Black dragon": Fraction(91, 100),
        "Dust devil": Fraction(64, 100),
        "Greater Nechryael": Fraction(92, 100),
        "Greater demon": Fraction(68, 100),
        "Green dragon": Fraction(62, 100),
        "Hellhound": Fraction(85, 100),
        "Ice giant": Fraction(73, 100),
        "Jelly": Fraction(76, 100),
        "Lesser demon": Fraction(64, 100),
    }
    # Only the cave's own versions roll it.
    assert chances["Black demon"][1] == [7874, 7875, 7876]
    assert chances["Green dragon"][1] == [7868, 7869, 7870]


def test_the_pool_is_exported_as_one_exclusive_tertiary_group():
    pages, templates = corpus()
    (table,) = [
        t
        for t in drops_wikitext.parse_all_drop_tables(
            pages["Black demon"],
            included_templates=templates,
            page_title="Black demon",
        )
        if 7874 in t.npc_ids
    ]
    pool = [d for d in table.drops if d.roll_group]
    lookup = drops_tables.ItemIdLookup(
        [item(i, name) for i, name in enumerate(sorted({d.name for d in pool}), start=100)]
    )

    spec = drops_tables.build_table_spec("Black_demon", table, lookup)

    (group,) = spec.tertiary_groups
    assert group["type"] == "exclusive"
    assert group["source_access"] == {"weight": 91, "out_of": 100}
    assert not any(entry.roll_group for entry in spec.tertiary)
    rates = {
        row["name"]: Fraction(row["weight"], row["out_of"]) for row in group["entries"]
    }
    assert sum(rates.values()) == Fraction(91, 100)
    # Template weights out of 1110: anglerfish 150, trouver parchment 1.
    assert rates["Blighted anglerfish"] == Fraction(91, 100) * Fraction(150, 1110)
    assert rates["Trouver parchment"] == Fraction(91, 100) * Fraction(1, 1110)
