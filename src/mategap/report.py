"""Print the comparison as plain text."""

from mategap.stats import STEADY_MAPS, by_map, compare


def _show(value, digits):
    return "-" if value is None else f"{value:.{digits}f}"


def render(maps, title):
    rows = compare(maps)
    rounds = sum(int(m.me["rounds"]) for m in maps)
    lines = [title, f"{len(maps)} maps, {rounds} rounds. Teammates are averaged together.", ""]
    lines.append(f"{'':<27}{'You':>8}{'Mates':>8}{'Gap':>8}   Worse than mates")
    for row in rows:
        m = row.metric
        gap = "-"
        if row.me is not None and row.mates is not None:
            gap = f"{row.me - row.mates:+.{m.digits}f}"
        worse = f"{row.worse} of {row.compared} maps" if row.compared else ""
        lines.append(f"{m.label:<27}{_show(row.me, m.digits):>8}{_show(row.mates, m.digits):>8}"
                     f"{gap:>8}   {worse}".rstrip())

    lines += ["", f"{'Map':<16}{'Played':>7}{'ADR':>7}{'Mates':>7}{'K/R':>7}{'Mates':>7}"]
    for name, count, adr, mates_adr, kr, mates_kr in by_map(maps):
        lines.append(f"{name:<16}{count:>7}{_show(adr, 0):>7}{_show(mates_adr, 0):>7}"
                     f"{_show(kr, 2):>7}{_show(mates_kr, 2):>7}")

    lines.append("")
    steady = [row.metric.label for row in rows if row.steady]
    if len(maps) < STEADY_MAPS:
        lines.append(f"Fewer than {STEADY_MAPS} maps: too few to call any gap steady.")
    elif steady:
        lines.append("Steady gaps, worse than your teammates on at least 3 of every 4 maps:")
        lines += [f"  - {label}" for label in steady]
    else:
        lines.append("No steady gap: nothing is worse than your teammates on 3 of every 4 maps.")
    return "\n".join(lines)
