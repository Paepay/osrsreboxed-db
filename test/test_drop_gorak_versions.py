"""Gorak's two drop tables, under headings that say "drop table" rather than "drops".

The Gorak page keeps only prose under ``==Drops==`` and puts its tables under
``==Gorak gem drop table==`` and ``=="Full" Gorak drop table==``; its infobox
gives both ids ``dropversion = Gems,Full``. The dumper found neither table, so
goraks dropped nothing (PaeScape/PaeScape_Issues#337).
"""

from types import SimpleNamespace

from scripts.drops import drops_tables, drops_wikitext

# Trimmed from the Gorak page: the same headings, infobox fields and templates.
GORAK = """{{Infobox Monster
|version1 = Level 145
|version2 = GWD
|name = Gorak
|combat1 = 145
|combat2 = 149
|dropversion = Gems,Full
|id1 = 1834
|id2 = 3141
}}
==Drops==
The gorak drop table is very unusual. In most situations, goraks will always give a roll on the [[gem drop table]] instead of their more expansive table.

==Gorak gem drop table==
===100%===
{{DropsTableHead|dropversion=Gems}}
{{DropsLine|name=Big bones|quantity=1|rarity=Always}}
{{DropsTableBottom}}

===Other===
{{DropsTableHead|dropversion=Gems}}
{{DropsLine|name=Gorak claws|quantity=1|rarity=1/3|gemw=No}}
{{DropsTableBottom}}

===Gem drop table===
{{GemDropTable|1|naturetalisman=yes|dropversion=Gems|override=The [[gem drop table]] is always rolled, provided the player is not performing an uninterruptible action.}}

===Tertiary===
{{DropsTableHead|dropversion=Gems}}
{{DropsLine|name=Long bone|quantity=1|rarity=1/400|gemw=No}}
{{DropsTableBottom}}

=="Full" Gorak drop table==
===100%===
{{DropsTableHead|dropversion=Full}}
{{DropsLine|name=Big bones|quantity=1|rarity=Always}}
{{DropsTableBottom}}

===Weapons and armour===
{{DropsTableHead|dropversion=Full}}
{{DropsLine|name=Rune chainbody|quantity=1|rarity=1/128}}
{{DropsTableBottom}}

===Herbs===
{{HerbDropTableInfo|16/128}}
{{DropsTableHead|dropversion=Full}}
{{HerbDropLines|16/128}}
{{DropsTableBottom}}

===Coins===
{{DropsTableHead|dropversion=Full}}
{{DropsLine|name=Coins|quantity=104|rarity=29/128|gemw=No}}
{{DropsTableBottom}}

===Gem drop table===
{{GemDropTable|5/128|chaostalisman=yes|naturetalisman=yes|dropversion=Full}}

==Changes==
"""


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


def gorak_tables():
    return {
        table.drop_variant: table
        for table in drops_wikitext.parse_all_drop_tables(GORAK)
        if table.drops
    }


def test_each_gorak_drop_table_heading_is_its_drop_versions_table():
    tables = gorak_tables()

    assert sorted(tables) == ["Full", "Gems"]
    assert tables["Gems"].table_name == "Gorak gem drop table"
    assert tables["Full"].table_name == '"Full" Gorak drop table'
    # Every gorak, Gorak Plane (1834) and God Wars (3141), rolls either table.
    assert tables["Gems"].npc_ids == [1834, 3141]
    assert tables["Full"].npc_ids == [1834, 3141]
    assert [d.name for d in tables["Gems"].drops] == [
        "Big bones",
        "Gorak claws",
        "Long bone",
    ]
    assert "Rune chainbody" in [d.name for d in tables["Full"].drops]


def test_the_gem_table_is_rolled_on_every_gems_kill():
    tables = gorak_tables()

    assert [
        (a.table_key, a.numerator, a.denominator)
        for a in tables["Gems"].subtable_accesses
    ] == [("gem", 1, 1)]
    assert [
        (a.table_key, a.numerator, a.denominator)
        for a in tables["Full"].subtable_accesses
    ] == [("herb", 16, 128), ("gem", 5, 128)]


def test_the_exported_gems_table_always_reaches_the_gem_table():
    lookup = drops_tables.ItemIdLookup(
        [item(532, "Big bones"), item(9016, "Gorak claws"), item(10976, "Long bone")]
    )
    spec = drops_tables.build_table_spec("Gorak", gorak_tables()["Gems"], lookup)
    table = drops_tables.build_table_json(spec)

    (gem,) = [e for e in table["entries"] if e.get("shared_table") == "gem"]
    assert (gem["weight"], gem["out_of"]) == (1, 1)
    # Its own roll beside the claws' 1/3, not a slot that halves both.
    assert gem["separate_roll"] is True
    (claws,) = [e for e in table["entries"] if e.get("name") == "Gorak claws"]
    assert (claws["weight"], claws["out_of"], table["main_max_roll"]) == (1, 3, 3)
    assert "separate_roll" not in claws


def test_a_gem_table_slot_in_the_pool_stays_a_slot():
    lookup = drops_tables.ItemIdLookup([item(532, "Big bones")])
    spec = drops_tables.build_table_spec("Gorak", gorak_tables()["Full"], lookup)
    table = drops_tables.build_table_json(spec)

    (gem,) = [e for e in table["entries"] if e.get("shared_table") == "gem"]
    assert (gem["weight"], gem["out_of"]) == (5, 128)
    assert "separate_roll" not in gem


def test_a_combined_dropversion_stays_whole_without_a_heading_for_a_part():
    # Only a heading that names one part splits the value: ==Drops== alone
    # keeps both ids on the page's one table.
    page = GORAK.split("==Gorak gem drop table==")[0] + (
        "===Other===\n"
        "{{DropsTableHead}}\n"
        "{{DropsLine|name=Big bones|quantity=1|rarity=Always}}\n"
        "{{DropsTableBottom}}\n"
    )

    (table,) = drops_wikitext.parse_all_drop_tables(page)

    assert table.drop_variant == ""
    assert table.npc_ids == [1834, 3141]


def test_a_level_2_heading_without_drop_or_drop_table_is_not_a_drop_section():
    assert not drops_wikitext.LOOSE_DROP_TABLE_HEADING.search("==Dropping hints==")
    assert drops_wikitext.LOOSE_DROP_TABLE_HEADING.search("==Gorak gem drop table==")
    assert drops_wikitext.LOOSE_DROP_TABLE_HEADING.search("==Members' worlds drops==")
