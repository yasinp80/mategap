"""Command line entry point."""

import argparse
import getpass
import os
import sys
import time
import warnings

from mategap import __version__, demo
from mategap.api import ApiError, Client
from mategap.report import render
from mategap.stats import read_match

KEY_VARIABLE = "FACEIT_API_KEY"


def _between(low, high):
    def parse(text):
        if not text.isdecimal() or not low <= int(text) <= high:
            raise argparse.ArgumentTypeError(f"give a whole number from {low} to {high}")
        return int(text)
    return parse


def parser():
    p = argparse.ArgumentParser(
        prog="mategap",
        description="Compare your CS2 stats with your own teammates' in the same FACEIT matches.",
        epilog=f"The API key is read from {KEY_VARIABLE}, or asked for and hidden. "
               "It is never saved. Not affiliated with FACEIT.",
    )
    p.add_argument("nickname", nargs="?", help="your FACEIT nickname (case-sensitive)")
    p.add_argument("-n", "--matches", type=_between(1, 50), default=20, metavar="N",
                   help="how many recent matches to read, 1 to 50 (default 20)")
    p.add_argument("--days", type=_between(1, 365), metavar="N",
                   help="how far back to look (FACEIT's own default is about a month)")
    p.add_argument("--demo", action="store_true", help="show a report on invented data, no key")
    p.add_argument("--version", action="version", version=f"mategap {__version__}")
    return p


def read_key():
    key = os.environ.get(KEY_VARIABLE, "").strip()
    if not key:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            try:
                key = getpass.getpass("FACEIT API key (hidden while you paste): ").strip()
            except getpass.GetPassWarning:
                sys.exit(f"This window can't hide the key. Set {KEY_VARIABLE} instead.")
            except EOFError:
                sys.exit(f"No key given. Set {KEY_VARIABLE} or run it in a terminal.")
    if not key or not key.isascii() or not key.isprintable() or " " in key:
        sys.exit("That does not look like an API key. Copy it again.")
    return key


def collect(client, nickname, count, days=None):
    player_id = client.player_id(nickname)
    since = time.time() - days * 86400 if days else None
    ids = client.match_ids(player_id, count, since)
    maps, skipped = [], 0
    for i, match_id in enumerate(ids, 1):
        print(f"\rReading match {i} of {len(ids)}", end="", file=sys.stderr, flush=True)
        try:
            found = read_match(client.match_stats(match_id), player_id)
        except ApiError as e:
            if e.status != 404:  # 404: cancelled, or its stats aren't there yet
                print(file=sys.stderr)
                raise
            found = []
        maps += found
        skipped += not found
    if ids:
        print(file=sys.stderr)
    return maps, skipped


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    if args.demo:
        maps = [m for match in demo.matches() for m in read_match(match, demo.DEMO_ID)]
        print(render(maps, "DEMO: invented data, not a real player"))
        return
    if not args.nickname:
        p.error("give your FACEIT nickname, or use --demo")
    try:
        maps, skipped = collect(Client(read_key()), args.nickname, args.matches, args.days)
    except ApiError as e:
        sys.exit(f"Stopped: {e}")
    except (AttributeError, KeyError, TypeError):
        sys.exit("Stopped: FACEIT's answer had an unexpected shape. Please open an issue.")
    except KeyboardInterrupt:
        sys.exit("\nCancelled.")
    if skipped:
        print(f"{skipped} match(es) had no usable stats and were left out.", file=sys.stderr)
    if not maps:
        sys.exit("No CS2 matches with stats were found. Try --days with a larger number.")
    print(render(maps, f"{args.nickname}: you and your teammates"))
