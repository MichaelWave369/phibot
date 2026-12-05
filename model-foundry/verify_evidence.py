"""Verify First Canvas receipt files and the local chained ledger."""
import argparse
from pathlib import Path

from foundry import canonical, digest, parse, read_bytes

KINDS = ("dataset", "training", "model", "evaluation", "native-parity", "replay", "browser-smoke")
FILES = dict(zip(KINDS, ("dataset.json", "training.json", "manifest.json", "evaluation.json",
                        "native-parity.json", "replay.json", "browser-smoke.json")))


def verify(root, run=None):
    ledger = parse(read_bytes(root / "ledger.json"))
    if ledger["schema"] != "phidesign.evidence-ledger.v1":
        raise ValueError("invalid ledger schema")
    previous = "0"*64
    events = ledger["events"]
    if len(events) != len(KINDS):
        raise ValueError("incomplete receipt chain")
    expected_sums = []
    for index, (kind, event) in enumerate(zip(KINDS, events), start=1):
        file = FILES[kind]
        actual = digest(read_bytes(root / file))
        body = {"sequence": index, "kind": kind, "file": file, "sha256": actual,
                "previous_sha256": previous}
        previous = digest(canonical(body))
        if event != {**body, "event_sha256": previous}:
            raise ValueError(f"ledger entry failed verification: {file}")
        expected_sums.append(f"{actual}  {file}\n")
    if ledger["head_sha256"] != previous:
        raise ValueError("ledger head mismatch")
    expected_sums.append(f"{digest(read_bytes(root / 'ledger.json'))}  ledger.json\n")
    if read_bytes(root / "SHA256SUMS").decode("ascii") != "".join(expected_sums):
        raise ValueError("receipt checksum manifest mismatch")
    manifest = parse(read_bytes(root / "manifest.json"))
    weights_hash = manifest["checkpoint_sha256"]
    for receipt, field in (("dataset.json", "dataset_sha256"),
                           ("training.json", "training_receipt_sha256")):
        if digest(read_bytes(root / receipt)) != manifest[field]:
            raise ValueError(f"model manifest digest mismatch: {receipt}")
    for receipt in ("training.json", "evaluation.json", "native-parity.json",
                    "replay.json", "browser-smoke.json"):
        if parse(read_bytes(root / receipt))["checkpoint_sha256"] != weights_hash:
            raise ValueError(f"checkpoint link mismatch: {receipt}")
    if run is not None:
        for file, expected in (("weights.json", weights_hash),
                               ("train-config.json", manifest["train_config_sha256"])):
            if digest(read_bytes(run / file)) != expected:
                raise ValueError(f"packaged run digest mismatch: {file}")
    return previous


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, help="also verify serialized weights and configuration")
    args = parser.parse_args()
    try:
        print(verify(Path(__file__).with_name("evidence"), args.run))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, f"evidence: {exc}\n")


if __name__ == "__main__":
    main()
