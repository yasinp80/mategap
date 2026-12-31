"""Turn FACEIT match stats into a comparison between one player and their teammates."""

import math
from collections import Counter
from dataclasses import dataclass

# FACEIT's stat name -> the short name used here.
FIELDS = {
    "Kills": "kills",
    "Deaths": "deaths",
    "Headshots": "headshots",
    "Double Kills": "double",
    "Triple Kills": "triple",
    "Quadro Kills": "quadro",
    "Penta Kills": "penta",
    "Entry Count": "entries",
    "Entry Wins": "entry_wins",
    "Flash Count": "flashes",
    "Enemies Flashed": "flashed",
    "Utility Damage": "utility_damage",
    "1v1Count": "v1",
    "1v1Wins": "v1_wins",
    "1v2Count": "v2",
    "1v2Wins": "v2_wins",
}


@dataclass(frozen=True)
class Metric:
    label: str
    top: tuple  # totals added up above the line
    bottom: tuple  # totals added up below the line
    scale: float = 1.0
    better: int = 0  # 1: higher is better, -1: lower is better, 0: a matter of role
    digits: int = 2
    per_map: bool = False  # enough of it in one map to compare map by map


METRICS = (
    Metric("Kills per round", ("kills",), ("rounds",), better=1, per_map=True),
    Metric("Deaths per round", ("deaths",), ("rounds",), better=-1, per_map=True),
    Metric("Damage per round (ADR)", ("damage",), ("rounds",), better=1, digits=1, per_map=True),
    Metric("Multi-kill rounds per 100", ("double", "triple", "quadro", "penta"), ("rounds",),
           scale=100, better=1, digits=1, per_map=True),
    Metric("Headshots, % of kills", ("headshots",), ("kills",), scale=100, digits=0),
    Metric("Entry duels per round", ("entries",), ("rounds",)),
    Metric("Entry duels won, %", ("entry_wins",), ("entries",), scale=100, better=1, digits=0),
    Metric("Flashes per round", ("flashes",), ("rounds",)),
    Metric("Enemies blinded per flash", ("flashed",), ("flashes",), better=1),
    Metric("Utility damage per round", ("utility_damage",), ("rounds",), better=1, digits=1,
           per_map=True),
    Metric("1v1 and 1v2 won, %", ("v1_wins", "v2_wins"), ("v1", "v2"), scale=100, better=1,
           digits=0),
)

# A gap is called steady only with this many maps, on this share of them.
STEADY_MAPS = 8
STEADY_SHARE = 0.75


@dataclass(frozen=True)
class MapResult:
    name: str
    me: dict
    mates: tuple


@dataclass(frozen=True)
class Row:
    metric: Metric
    me: float | None
    mates: float | None
    worse: int
    compared: int

    @property
    def steady(self):
        return self.compared >= STEADY_MAPS and self.worse >= STEADY_SHARE * self.compared


def number(value):
    """FACEIT sends numbers as text. Anything that isn't one becomes None, never 0."""
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _totals(stats, rounds):
    totals = {"rounds": rounds}
    for name, short in FIELDS.items():
        value = number(stats.get(name))
        if value is not None:
            totals[short] = value
    adr = number(stats.get("ADR"))
    if adr is not None:
        totals["damage"] = adr * rounds
    return totals


def read_match(match_stats, player_id):
    """The maps of one match that can be compared. Names and ids are dropped here."""
    results = []
    for played in match_stats.get("rounds") or []:
        info = played.get("round_stats") or {}
        rounds = number(info.get("Rounds"))
        if not rounds or rounds < 0:
            continue
        for team in played.get("teams") or []:
            players = team.get("players") or []
            mine = [p for p in players if p.get("player_id") == player_id]
            mates = [p for p in players if p.get("player_id") != player_id]
            if mine and mates:
                name = "".join(c for c in str(info.get("Map") or "unknown") if c.isprintable())
                results.append(MapResult(
                    name=name.removeprefix("de_")[:20],
                    me=_totals(mine[0].get("player_stats") or {}, rounds),
                    mates=tuple(_totals(p.get("player_stats") or {}, rounds) for p in mates),
                ))
    return results


def ratio(metric, lines):
    """One metric over many lines. Lines that lack any part of it are left out."""
    top = bottom = 0.0
    used = False
    for line in lines:
        if all(k in line for k in metric.top + metric.bottom):
            top += sum(line[k] for k in metric.top)
            bottom += sum(line[k] for k in metric.bottom)
            used = True
    return metric.scale * top / bottom if used and bottom else None


def compare(maps):
    rows = []
    for metric in METRICS:
        worse = compared = 0
        if metric.per_map and metric.better:
            for m in maps:
                me, mates = ratio(metric, [m.me]), ratio(metric, m.mates)
                if me is not None and mates is not None:
                    compared += 1
                    worse += (me - mates) * metric.better < 0
        rows.append(Row(
            metric=metric,
            me=ratio(metric, [m.me for m in maps]),
            mates=ratio(metric, [line for m in maps for line in m.mates]),
            worse=worse,
            compared=compared,
        ))
    return rows


def by_map(maps):
    """(map, times played, your ADR, teammates' ADR, your K/R, teammates' K/R)"""
    kills, adr = METRICS[0], METRICS[2]
    out = []
    for name, count in Counter(m.name for m in maps).most_common():
        chosen = [m for m in maps if m.name == name]
        mine = [m.me for m in chosen]
        mates = [line for m in chosen for line in m.mates]
        out.append((name, count, ratio(adr, mine), ratio(adr, mates),
                    ratio(kills, mine), ratio(kills, mates)))
    return out
