"""Generate validated examples and an offline gallery from loaded checkpoints."""

import argparse
from html import escape
from pathlib import Path

from foundry import canonical, parse, propose, read_bytes
from .registry import DOMAINS
from .runtime import Specialist

BRIEFS = Path(__file__).resolve().parents[1] / "examples" / "specialists"
EXPORTS = {
    "architect": ".svg",
    "composer": ".mid",
    "engineer": ".cir",
    "animator": ".svg",
    "sculptor": ".obj",
    "developer": ".diff",
}
TITLES = {
    "architect": "Studio floor plan",
    "composer": "Eight-beat minor-key phrase",
    "engineer": "Ideal RC low-pass filter",
    "animator": "Arc and squash motion study",
    "sculptor": "Fluted radial mesh",
    "developer": "Pure integer helper patch",
    "scientist": "Damped signal sampling study",
    "orchestrator": "Five-task work schedule",
}

STYLE = """
:root { color-scheme: dark; font: 16px/1.5 system-ui, sans-serif; color: #edf3ec;
  background: #122322; }
body { max-width: 1050px; margin: 0 auto; padding: clamp(1rem,4vw,3rem); }
h1 { font-size: clamp(2rem,6vw,3.8rem); margin: 0; line-height: 1.1; }
header p, dt { color: #bbccc0; }
main { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,255px),1fr));
  gap: 1rem; }
article { background: #1c3331; border: 1px solid #42605a; border-radius: .7rem; padding: 1rem; }
h2 { margin: 0; font-size: 1.28rem; }
h3 { font-size: .95rem; font-weight: 500; margin: .3rem 0; }
img { width: 100%; height: 11.5rem; object-fit: contain; margin: .55rem 0; }
nav { display: flex; flex-wrap: wrap; gap: .6rem; font-size: .88rem; }
a { color: #d7ed94; }
dl { font-size: .85rem; }
dd { margin: 0 0 .4rem; overflow-wrap: anywhere; }
"""


def gallery(cards, backend):
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>PhiBot Foundry · Specialist examples</title><style>"
        + STYLE
        + "</style></head><body><header><h1>PhiBot Model Foundry</h1>"
        + f"<p>Eight specialist proposals generated with {backend} inference.</p></header><main>"
        + "".join(cards)
        + "</main></body></html>\n"
    )


def example_card(name, metrics, extension):
    preview = ""
    if extension == ".svg":
        preview = f'<img src="{name}.svg" alt="{escape(TITLES[name])}">'
    download = (
        f' <a href="{name}{extension}" download>{extension[1:].upper()}</a>' if extension else ""
    )
    summary = "".join(
        f"<dt>{escape(key.replace('_', ' ').capitalize())}</dt><dd>{value:.6g}</dd>"
        for key, value in metrics.items()
    )
    return (
        f"<article><h2>Φ{name.capitalize()}</h2><h3>{escape(TITLES[name])}</h3>{preview}"
        f'<nav aria-label="{name} artifacts"><a href="{name}.brief.json">Brief</a>'
        f'<a href="{name}.proposal.json">Proposal</a>{download}</nav><dl>{summary}</dl></article>'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, default=Path("runs/foundry-second-wave"))
    parser.add_argument("--native", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        args.out.mkdir(parents=True, exist_ok=False)
        cards = []
        for name, domain in DOMAINS.items():
            intent = domain.validate(parse(read_bytes(BRIEFS / f"{name}.json", 8192)))
            model = Specialist(domain, args.run / name, args.native)
            proposal = propose(model, intent)
            metrics = domain.check(intent, proposal.artifact)
            for suffix, data in (
                ("brief", intent),
                ("proposal", proposal.to_dict()),
                ("metrics", metrics),
            ):
                (args.out / f"{name}.{suffix}.json").write_bytes(canonical(data) + b"\n")
            extension = EXPORTS.get(name)
            if extension:
                (args.out / f"{name}{extension}").write_bytes(
                    domain.export(proposal.artifact, extension)
                )
            cards.append(example_card(name, metrics, extension))
        (args.out / "index.html").write_text(
            gallery(cards, "Rust" if args.native else "NumPy"), encoding="utf-8", newline="\n"
        )
    except (ValueError, OSError) as exc:
        parser.exit(2, f"specialists demo: {exc}\n")


if __name__ == "__main__":
    main()
