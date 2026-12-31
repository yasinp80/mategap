# mategap

See how your CS2 stats compare with your own teammates' in the same FACEIT matches.

Most stat pages show your averages, or set you against players everywhere. mategap asks a
narrower question: when you and your teammates played the same rounds, on the same maps, against
the same opponents, what did you do less of?

This is a report on invented data (`mategap --demo`):

```
DEMO: invented data, not a real player
12 maps, 240 rounds. Teammates are averaged together.

                                You   Mates     Gap   Worse than mates
Kills per round                0.60    0.64   -0.04   8 of 12 maps
Deaths per round               0.79    0.68   +0.11   11 of 12 maps
Damage per round (ADR)         64.7    77.3   -12.5   11 of 12 maps
Multi-kill rounds per 100      15.4    18.5    -3.1   6 of 12 maps
Headshots, % of kills            46      43      +3
Entry duels per round          0.21    0.20   +0.01
Entry duels won, %               47      50      -3
Flashes per round              0.44    0.42   +0.01
Enemies blinded per flash      0.54    0.58   -0.04
Utility damage per round        4.5     3.5    +0.9   4 of 12 maps
1v1 and 1v2 won, %               64      39     +25

Map              Played    ADR  Mates    K/R  Mates
mirage                3     60     74   0.62   0.67
dust2                 3     72     78   0.50   0.62
ancient               3     65     79   0.64   0.67
nuke                  3     62     78   0.62   0.58

Steady gaps, worse than your teammates on at least 3 of every 4 maps:
  - Deaths per round
  - Damage per round (ADR)
```

"Worse than mates" counts the maps where you were behind your teammates' average. That helps
tell a habit from one bad evening.

## Install

You need Python 3.10 or newer. There is nothing else to install with it.

```
pip install git+https://github.com/yasinp80/mategap
mategap --demo
```

## Use it on your matches

1. Sign in at [developers.faceit.com](https://developers.faceit.com), make an app in App Studio
   and create a **server-side** API key.
2. Run it with your FACEIT nickname and paste the key when it asks:

```
mategap YourNickname
mategap YourNickname -n 40 --days 90
```

To skip the question, put the key in the `FACEIT_API_KEY` environment variable. Don't share the
key or commit it anywhere.

## What it can't tell you

- **It isn't a rating.** The numbers come from FACEIT's scoreboard, not from demos. There is
  nothing about positions, timing, aim or trades.
- **Your role matters.** A lurker or an AWPer should differ from the team. Entry duels, flashes
  and headshots are shown without a verdict for that reason.
- **Small samples mislead.** By chance alone you are behind the average on about half your maps.
  mategap calls a gap steady only from 8 maps, when you are behind on at least 3 of every 4. That
  is a rule of thumb, not a statistical test.
- **Some matches are missing.** Cancelled matches have no stats, and FACEIT looks back about a
  month unless you use `--days`.

For demo-based analysis, [Leetify](https://leetify.com) goes much deeper. For an HLTV-style
rating on FACEIT matches, see [faceitperf](https://github.com/sansblues/faceitperf).

## Privacy

mategap runs on your computer and talks only to FACEIT's Data API. It sends your key, the
nickname you type and the ids of the matches it reads. It saves nothing, has no analytics, and
never shows other players' names or individual numbers.

## Development

```
pip install pytest
python -m pytest
```

The tests use invented data and a stand-in server, so they need no key.

## Licence

[MIT](LICENSE). The licence covers this code only. Your use of the API is under
[FACEIT's own terms](https://developers.faceit.com/terms), with your own key.

mategap is an independent project. It is not affiliated with, sponsored or endorsed by FACEIT,
Valve or Leetify.
