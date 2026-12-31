import pytest

from mategap import demo
from mategap.report import render
from mategap.stats import METRICS, by_map, compare, number, read_match

ME = "id-me"


def player(player_id, **stats):
    return {"player_id": player_id, "nickname": "name-of-" + player_id,
            "player_stats": {k.replace("_", " "): v for k, v in stats.items()}}


def match(rounds="20", map_name="de_mirage", me=None, mates=()):
    players = ([me] if me else []) + list(mates)
    rival = player("id-rival", Kills="99", Deaths="1", ADR="200")
    return {"rounds": [{"round_stats": {"Map": map_name, "Rounds": rounds},
                        "teams": [{"players": [rival]}, {"players": players}]}]}


def simple(kills="10", deaths="15", adr="60", rounds="20", map_name="de_mirage"):
    return match(rounds, map_name, player(ME, Kills=kills, Deaths=deaths, ADR=adr), [
        player("a", Kills="20", Deaths="10", ADR="80"),
        player("b", Kills="10", Deaths="14", ADR="70"),
    ])


def row(maps, label):
    return next(r for r in compare(maps) if r.metric.label == label)


def test_per_round_values_ignore_opponents():
    maps = read_match(simple(), ME)
    kills = row(maps, "Kills per round")
    assert (kills.me, kills.mates) == (pytest.approx(0.5), pytest.approx(0.75))
    assert (kills.worse, kills.compared) == (1, 1)
    assert row(maps, "Damage per round (ADR)").mates == pytest.approx(75)


def test_more_deaths_counts_as_worse_and_fewer_does_not():
    assert row(read_match(simple(deaths="15"), ME), "Deaths per round").worse == 1
    assert row(read_match(simple(deaths="9"), ME), "Deaths per round").worse == 0


def test_long_maps_weigh_more():
    maps = read_match(simple(adr="100", rounds="30"), ME) + read_match(simple(adr="40", rounds="10"), ME)
    assert row(maps, "Damage per round (ADR)").me == pytest.approx(85)


def test_missing_stat_is_unknown_not_zero():
    maps = read_match(simple(), ME)
    flashes = row(maps, "Flashes per round")
    assert flashes.me is None and flashes.mates is None
    assert "-" in render(maps, "t")


def test_no_kills_means_no_headshot_rate():
    maps = read_match(match(me=player(ME, Kills="0", Headshots="0"),
                            mates=[player("a", Kills="4", Headshots="2")]), ME)
    headshots = row(maps, "Headshots, % of kills")
    assert headshots.me is None and headshots.mates == pytest.approx(50)


@pytest.mark.parametrize("bad", [
    {}, {"rounds": None}, {"rounds": [{}]},
    match(rounds="0", me=player(ME), mates=[player("a")]),
    match(rounds="?", me=player(ME), mates=[player("a")]),
    match(mates=[player("a")]),
    match(me=player(ME)),
])
def test_unusable_matches_are_left_out(bad):
    assert read_match(bad, ME) == []


def test_best_of_three_gives_one_result_per_map():
    series = {"rounds": simple(map_name="de_nuke")["rounds"] + simple(map_name="de_train")["rounds"]}
    assert [m.name for m in read_match(series, ME)] == ["nuke", "train"]


def test_steady_needs_enough_maps_and_enough_of_them():
    bad, good = read_match(simple(adr="50"), ME), read_match(simple(adr="90"), ME)
    label = "Damage per round (ADR)"
    assert not row(bad * 7, label).steady
    assert row(bad * 6 + good * 2, label).steady
    assert not row(bad * 5 + good * 3, label).steady


def test_by_map_is_sorted_by_times_played():
    maps = read_match(simple(map_name="de_nuke"), ME) + read_match(simple(), ME) * 2
    assert [(r[0], r[1]) for r in by_map(maps)] == [("mirage", 2), ("nuke", 1)]


def test_report_never_shows_other_players():
    text = render(read_match(simple(), ME), "t")
    assert "name-of" not in text and "id-" not in text


def test_map_name_cannot_control_the_terminal():
    maps = read_match(simple(map_name="de_\x1b[2Jmirage"), ME)
    assert "\x1b" not in render(maps, "t")


@pytest.mark.parametrize("value,expected", [("1.5", 1.5), (3, 3.0), ("", None), (None, None), ("nan", None)])
def test_number(value, expected):
    assert number(value) == expected


def test_demo_is_repeatable_and_fills_every_metric():
    assert demo.matches() == demo.matches()
    maps = [m for d in demo.matches() for m in read_match(d, demo.DEMO_ID)]
    assert len(compare(maps)) == len(METRICS)
    assert all(r.me is not None and r.mates is not None for r in compare(maps))
