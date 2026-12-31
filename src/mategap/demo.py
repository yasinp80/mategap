"""Invented matches for trying mategap without an API key. No real player is in here."""

import random

DEMO_ID = "demo-player"
MAPS = ("de_mirage", "de_dust2", "de_ancient", "de_nuke")


def _player(rng, player_id, rounds, skill):
    kills = max(0, round(rng.gauss(0.68 * skill, 0.12) * rounds))
    flashes = rng.randint(3, 14)
    entries = rng.randint(1, 7)
    clutches = rng.randint(0, 3)
    doubles = min(kills // 2, rng.randint(1, 5))
    return {"player_id": player_id, "nickname": player_id, "player_stats": {
        "Kills": str(kills),
        "Deaths": str(max(1, round(rng.gauss(0.68 / skill, 0.08) * rounds))),
        "Headshots": str(round(kills * rng.uniform(0.3, 0.6))),
        "ADR": f"{max(20, rng.gauss(76 * skill, 10)):.1f}",
        "Double Kills": str(doubles),
        "Triple Kills": str(rng.randint(0, 1)),
        "Quadro Kills": "0",
        "Penta Kills": "0",
        "Entry Count": str(entries),
        "Entry Wins": str(rng.randint(0, entries)),
        "Flash Count": str(flashes),
        "Enemies Flashed": str(round(flashes * rng.uniform(0.3, 0.9))),
        "Utility Damage": str(rng.randint(10, 160)),
        "1v1Count": str(clutches),
        "1v1Wins": str(rng.randint(0, clutches)),
        "1v2Count": "0",
        "1v2Wins": "0",
    }}


def matches(count=12):
    rng = random.Random(7)
    out = []
    for i in range(count):
        rounds = rng.randint(16, 24)
        team = [_player(rng, DEMO_ID, rounds, 0.85)]
        team += [_player(rng, f"demo-mate-{n}", rounds, 1.0) for n in range(1, 5)]
        rivals = [_player(rng, f"demo-rival-{n}", rounds, 1.0) for n in range(1, 6)]
        out.append({"rounds": [{
            "round_stats": {"Map": MAPS[i % len(MAPS)], "Rounds": str(rounds)},
            "teams": [{"players": rivals}, {"players": team}],
        }]})
    return out
