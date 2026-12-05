"""Operate ΦFoundry specialists on local structured artifacts."""

import argparse
from pathlib import Path
import subprocess

from foundry import PROTOCOL, canonical, digest, parse, propose, read_bytes
from phidesigner.__main__ import json_write
from .evaluate import evaluate, parity
from .registry import DOMAINS
from .runtime import Specialist


def read_json(path, limit=2_000_000):
    return parse(read_bytes(path, limit))


def artifact(domain, value, intent):
    if isinstance(value, dict) and value.get("schema") == PROTOCOL:
        expected = {
            "specialist": domain.name,
            "authority": "none",
            "state": "PROPOSED",
            "input_sha256": digest(canonical(intent)),
        }
        if any(value.get(key) != wanted for key, wanted in expected.items()) or value.get(
            "artifact_sha256"
        ) != digest(canonical(value.get("artifact"))):
            raise ValueError("proposal envelope does not bind this artifact and brief")
        value = value["artifact"]
    return value


def main():
    parser = argparse.ArgumentParser(prog="specialists", description=__doc__)
    parser.add_argument("--run", type=Path, default=Path("runs/foundry-second-wave"))
    parser.add_argument("--native", type=Path, help="explicit operator-selected Rust binary")
    parser.add_argument(
        "--checkpoint-sha256", help="optional checkpoint pin for a single specialist"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("infer", "validate", "export", "inspect", "evaluate", "parity"):
        sub = commands.add_parser(name)
        all_available = name in {"evaluate", "parity", "inspect"}
        sub.add_argument("specialist", choices=[*DOMAINS, *(["all"] if all_available else [])])
        if name in {"infer", "validate", "export"}:
            sub.add_argument("--brief", type=Path, required=True)
        if name in {"validate", "export"}:
            sub.add_argument("artifact", type=Path)
        sub.add_argument("--output", type=Path, required=name == "export")
    args = parser.parse_args()
    try:
        name = args.specialist
        if name == "all":
            if args.checkpoint_sha256:
                raise ValueError("--checkpoint-sha256 requires one specialist")
            reports = {}
            for name, domain in DOMAINS.items():
                model = Specialist(domain, args.run / name, args.native)
                reports[name] = report(args.command, model)
            json_write(args.output, reports)
            return
        domain = DOMAINS[name]
        if args.command in {"validate", "export"}:
            intent = domain.validate(read_json(args.brief, 8192))
            data = artifact(domain, read_json(args.artifact), intent)
            metrics = domain.check(intent, data)
            if args.command == "validate":
                json_write(
                    args.output,
                    {"structurally_valid": True, "metrics": metrics, "authority": "none"},
                )
            else:
                if not domain.export:
                    raise ValueError("this specialist exports native JSON")
                encoded = domain.export(data, args.output.suffix.lower())
                with args.output.open("xb") as stream:
                    stream.write(encoded)
            return
        model = Specialist(domain, args.run / name, args.native, args.checkpoint_sha256)
        if args.command == "infer":
            intent = domain.validate(read_json(args.brief, 8192))
            result = propose(model, intent).to_dict()
            domain.check(intent, result["artifact"])
        else:
            result = report(args.command, model)
        json_write(args.output, result)
    except (ValueError, OSError, KeyError, RecursionError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"specialists: {exc}\n")


def report(command, model):
    if command == "inspect":
        return {**model.manifest, "backend": "rust" if model.native else "numpy"}
    return evaluate(model) if command == "evaluate" else parity(model)


if __name__ == "__main__":
    main()
