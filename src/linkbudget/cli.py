"""Command-line interface: evaluate a link budget defined in a YAML file."""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml

from .budget import Downlink, compute

AVAILABILITIES = [99.0, 99.5, 99.7, 99.9, 99.95, 99.97, 99.99]


def load(path: Path) -> Downlink:
    return Downlink(**yaml.safe_load(path.read_text()))


def availability_plot(link: Downlink, path: Path) -> list:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    results = [compute(link, round(100 - a, 4)) for a in AVAILABILITIES]
    labels = [f"{a:g}%" for a in AVAILABILITIES]
    x = range(len(AVAILABILITIES))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    bottom = [0.0] * len(results)
    for key, label in [("Gaseous absorption", "Gas"), ("Cloud attenuation", "Cloud"),
                       ("Rain attenuation", "Rain")]:
        values = [r.value(key) for r in results]
        ax1.bar(x, values, bottom=bottom, label=label, width=0.7)
        bottom = [b + v for b, v in zip(bottom, values)]
    # P.618 combines scintillation with rain and cloud by root-sum-square, so it is
    # shown through the combined total rather than as another stacked bar.
    totals = [r.value("Total atmospheric loss") for r in results]
    ax1.plot(list(x), totals, "k_", ms=22, mew=2, label="Total incl. scintillation")
    ax1.set_xticks(list(x), labels)
    ax1.set_xlabel("Availability (share of the year)")
    ax1.set_ylabel("Attenuation (dB)")
    ax1.set_title("Atmospheric attenuation (ITU-R P.618)")
    ax1.legend(frameon=False, fontsize=8)

    margins = [r.margin_db for r in results]
    ax2.plot(list(x), margins, "o-", color="#1f77b4")
    ax2.axhline(0, color="#d62728", lw=1, ls="--", label="Zero margin")
    ax2.set_xticks(list(x), labels)
    ax2.set_xlabel("Availability (share of the year)")
    ax2.set_ylabel("Link margin (dB)")
    ax2.set_title("Link margin vs availability")
    ax2.legend(frameon=False, fontsize=8)
    for ax in (ax1, ax2):
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(link.name)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return results


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="linkbudget", description=__doc__)
    parser.add_argument("config", type=Path, help="YAML file with Downlink parameters")
    parser.add_argument("--availability", type=float, default=99.9, help="Target availability in percent")
    parser.add_argument("--out", type=Path, help="Folder for the report and availability plot")
    args = parser.parse_args(argv)

    link = load(args.config)
    result = compute(link, round(100 - args.availability, 4))
    title = f"{link.name}: link budget at {args.availability:g}% availability"
    print(title + "\n")
    print(result.to_markdown())

    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        sweep = availability_plot(link, args.out / "availability.png")
        rows = "\n".join(f"| {r.availability:g}% | {r.value('Total atmospheric loss'):.2f} | {r.margin_db:.2f} |" for r in sweep)
        (args.out / "report.md").write_text(
            f"# {title}\n\n{result.to_markdown()}\n\n## Availability sweep\n\n"
            "| Availability | Atmospheric loss (dB) | Margin (dB) |\n| --- | ---: | ---: |\n"
            f"{rows}\n\n![Availability](availability.png)\n"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
