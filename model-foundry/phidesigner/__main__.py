"""Local structured CLI for Operation First Canvas."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from foundry import canonical, digest, parse, propose, read_bytes
from .corpus import brief
from .design import critique
from .ir import svg, validate
from .network import Designer


def json_write(path, content):
    data = canonical(content) + b"\n"
    if path is None:
        print(data.decode("ascii").rstrip())
    else:
        with path.open("xb") as fp:
            fp.write(data)


def read_json(path, limit=2_000_000):
    return parse(read_bytes(path, limit))


def read_artifact(path):
    item = read_json(path)
    if isinstance(item, dict) and "artifact" in item:
        if item.get("artifact_sha256") != digest(canonical(item["artifact"])):
            raise ValueError("artifact fingerprint mismatch")
        item = item["artifact"]
    return validate(item)


def render(doc, output):
    raw = svg(doc)
    if output.suffix.lower() == ".svg":
        with output.open("x", encoding="utf-8", newline="\n") as fp:
            fp.write(raw)
    elif output.suffix.lower() == ".png":
        with TemporaryDirectory() as folder:
            source = Path(folder) / "input.svg"
            png = Path(folder) / "output.png"
            source.write_text(raw, encoding="utf-8")
            subprocess.run(["inkscape", str(source), f"--export-filename={png}"],
                           check=True, timeout=30, capture_output=True)
            with output.open("xb") as fp:
                fp.write(png.read_bytes())
    else:
        raise ValueError("render accepts .svg or .png")


def main():
    parser = argparse.ArgumentParser(prog="phidesigner", description=__doc__)
    parser.add_argument("--run", type=Path, default=Path("runs/first-canvas"))
    parser.add_argument("--native", type=Path, help="explicit operator-selected Rust binary")
    parser.add_argument("--checkpoint-sha256", help="optional operator-supplied checkpoint pin")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("generate", "render", "critique", "refine", "inspect", "benchmark",
                    "serve", "parity"):
        sub = commands.add_parser(command)
        if command in {"generate", "refine"}:
            sub.add_argument("--brief", type=Path, required=True)
        if command == "critique":
            sub.add_argument("--brief", type=Path)
        if command in {"render", "critique", "refine"}:
            sub.add_argument("artifact", type=Path)
        if command in {"generate", "render", "refine", "benchmark", "parity"}:
            sub.add_argument("--output", type=Path, required=(command == "render"))
        if command == "serve":
            sub.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    try:
        if args.command == "render":
            render(read_artifact(args.artifact), args.output)
            return
        if args.command == "critique":
            intent = brief(read_json(args.brief, 8192)) if args.brief else None
            json_write(None, critique(read_artifact(args.artifact), intent))
            return
        model = Designer(args.run, args.native, args.checkpoint_sha256)
        if args.command == "inspect":
            json_write(None, {**model.manifest, "backend": "rust" if model.native else "numpy"})
        elif args.command == "generate":
            intent = brief(read_json(args.brief, 8192))
            json_write(args.output, propose(model, intent).to_dict())
        elif args.command == "refine":
            intent, doc = brief(read_json(args.brief, 8192)), read_artifact(args.artifact)
            refined, trace = model.refine(doc, intent)
            json_write(args.output, {"schema": "phidesign.refinement.v1", "state": "PROPOSED",
                                     "authority": "none", "trace": trace,
                                     "artifact": refined, "artifact_sha256": digest(canonical(refined)),
                                     "parent_sha256": digest(canonical(doc)),
                                     "brief_sha256": digest(canonical(intent)),
                                     "checkpoint_sha256": model.checkpoint_sha256})
        elif args.command == "serve":
            from .observatory import serve
            serve(model, args.port)
        else:
            from .benchmark import evaluate, parity
            if args.command == "parity":
                if not args.native:
                    raise ValueError("parity requires --native")
                reference = Designer(args.run, expected_checkpoint=model.checkpoint_sha256)
                json_write(args.output, parity(reference, model))
            else:
                json_write(args.output, evaluate(model, args.run))
    except (ValueError, OSError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"phidesigner: {exc}\n")


if __name__ == "__main__":
    main()
