#!/usr/bin/env python3
"""Redacted, read-only Tailscale snapshot diagnostics."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

MAX_INPUT = 16 * 1024 * 1024


def object_json(raw):
    if len(raw) > MAX_INPUT:
        raise ValueError("snapshot exceeds 16 MiB")
    try:
        data = json.loads(raw)
    except (ValueError, UnicodeError):
        raise ValueError("invalid JSON snapshot") from None
    if not isinstance(data, dict):
        raise ValueError("snapshot must be a JSON object")
    return data


def read(path, command):
    if path:
        with Path(path).open("rb") as source:
            return object_json(source.read(MAX_INPUT + 1))
    binary = shutil.which("tailscale")
    if not binary:
        raise ValueError("tailscale CLI not found; use --input with a capture")
    try:
        result = subprocess.run(
            [binary, *command], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            check=True, timeout=25, stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        raise ValueError(f"tailscale {command[0]} unavailable or failed; use --input with a capture") from None
    return object_json(result.stdout)


def flag(value):
    return value if type(value) is bool else None


def endpoint(value):
    return isinstance(value, str) and bool(value.strip())


def route(peer, running):
    if running is not True or peer.get("Active") is not True or peer.get("Online") is False:
        return "unknown"
    if endpoint(peer.get("CurAddr")):
        return "direct"
    if endpoint(peer.get("PeerRelay")):
        return "peer-relay"
    if endpoint(peer.get("Relay")):
        return "derp"
    return "unknown"


def status(data):
    states = {"Running", "Starting", "Stopped", "NoState", "NeedsLogin", "NeedsMachineAuth"}
    state = data.get("BackendState")
    if not isinstance(state, str) or state not in states:
        raise ValueError("unknown or missing Tailscale BackendState")
    peers = data.get("Peer")
    if peers is None:
        peers = {}
    if not isinstance(peers, dict) or any(not isinstance(p, dict) for p in peers.values()):
        raise ValueError("invalid Tailscale Peer map")
    output = []
    counts = dict.fromkeys(("direct", "derp", "peer-relay", "unknown"), 0)
    for index, peer in enumerate((peers[k] for k in sorted(peers)), start=1):
        kind = route(peer, state == "Running")
        row = {"peer": f"peer-{index}", "path": kind,
               "online": flag(peer.get("Online")), "active": flag(peer.get("Active"))}
        counts[kind] += 1
        output.append(row)
    return {"schema_version": 1, "source": "tailscale status", "backend_state": state,
            "path_counts": counts, "peers": output}


def netcheck(data):
    latencies = data.get("RegionLatency")
    if latencies is None:
        latencies = {}
    if (not isinstance(latencies, dict)
            or not any(k in data for k in ("RegionLatency", "UDP", "PreferredDERP"))):
        raise ValueError("invalid Tailscale netcheck snapshot")
    results = []
    for region, nanos in latencies.items():
        if not re.fullmatch(r"[1-9][0-9]{0,5}", region) or type(nanos) is not int or not 0 < nanos <= 120_000_000_000:
            raise ValueError("unrecognized DERP latency value (expected integer nanoseconds)")
        results.append({"region_id": int(region), "probe_ms": nanos / 1_000_000})
    results.sort(key=lambda item: (item["probe_ms"], item["region_id"]))
    preferred = data.get("PreferredDERP")
    return {"schema_version": 1, "source": "tailscale netcheck", "udp": flag(data.get("UDP")),
            "ipv6": flag(data.get("IPv6")),
            "preferred_derp_region_id": preferred if type(preferred) is int and 0 < preferred <= 999999 else None,
            "probe_to_derp_only": True, "regions": results}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    for name, help_text in (
        ("status", "local peer path snapshot, without additional network probes"),
        ("netcheck", "opt-in network probes or offline DERP measurements"),
    ):
        sub = subs.add_parser(name, help=help_text)
        sub.add_argument("--input", metavar="FILE", help="read capture offline; does not call Tailscale")
    args = parser.parse_args(argv)
    try:
        if args.action == "status":
            output = status(read(args.input, ["status", "--json"]))
        else:
            output = netcheck(read(args.input, ["netcheck", "--format=json"]))
    except OSError:
        print("TailBento: cannot read the capture", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"TailBento: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(output, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
