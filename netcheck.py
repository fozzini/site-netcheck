"""Check the network of a site from an inventory file and write a Markdown report."""
import argparse
import json
import socket
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path


def load_inventory(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    for i, device in enumerate(data["devices"], 1):
        if not device.get("name") or not device.get("host") or not device.get("ports"):
            raise ValueError(f"device {i} needs a name, a host and at least one port")
    return data


def check_port(host, port, timeout=2.0):
    """Return (status, latency in ms or None). A refusal proves the host is alive."""
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return "open", (time.perf_counter() - start) * 1e3
    except socket.gaierror:
        return "name not resolved", None
    except ConnectionRefusedError:
        return "host up, port closed", None
    except TimeoutError:
        return "no answer", None
    except OSError as e:
        return f"unreachable ({e.strerror or e})", None


def run(inventory, timeout=2.0):
    jobs = [(d, port) for d in inventory["devices"] for port in d["ports"]]
    with ThreadPoolExecutor(max_workers=32) as pool:
        results = list(pool.map(lambda j: check_port(j[0]["host"], j[1], timeout), jobs))
    return [{"name": d["name"], "host": d["host"], "port": port, "status": status, "ms": ms}
            for (d, port), (status, ms) in zip(jobs, results)]


def report(site, rows, when=None):
    when = when or datetime.now()
    faults = [r for r in rows if r["status"] != "open"]
    lines = [f"# Network check: {site}", "", f"{when:%Y-%m-%d %H:%M} · {len(rows)} checks · {len(faults)} faults", "",
             "| Device | Address | Port | Result | Latency |", "|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: r["status"] == "open"):
        latency = f"{r['ms']:.1f} ms" if r["ms"] is not None else ""
        lines.append(f"| {r['name']} | {r['host']} | {r['port']} | {r['status']} | {latency} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inventory")
    p.add_argument("-o", "--output", help="report file (default: screen)")
    p.add_argument("--timeout", type=float, default=2.0)
    a = p.parse_args(argv)
    try:
        inventory = load_inventory(a.inventory)
    except (OSError, ValueError, KeyError) as e:
        p.error(f"inventory: {e}")
    rows = run(inventory, a.timeout)
    text = report(inventory.get("site", "site"), rows)
    if a.output:
        Path(a.output).write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0 if all(r["status"] == "open" for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
