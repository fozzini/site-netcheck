"""Check the network of a site from an inventory file and write a Markdown report."""
import argparse
import html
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


def differences(before, rows):
    """What changed since a previous run saved with --save."""
    old = {(r["host"], r["port"]): r["status"] for r in before}
    new = {(r["host"], r["port"]) for r in rows}
    changes = []
    for r in rows:
        was = old.get((r["host"], r["port"]))
        if was != r["status"]:
            changes.append(f"{r['name']} port {r['port']}: {r['status']}, was {was or 'not checked'}")
    return changes + [f"{r['name']} port {r['port']}: no longer checked" for r in before if (r["host"], r["port"]) not in new]


def report(site, rows, when=None, changes=None):
    when = when or datetime.now()
    faults = [r for r in rows if r["status"] != "open"]
    lines = [f"# Network check: {site}", "", f"{when:%Y-%m-%d %H:%M} · {len(rows)} checks · {len(faults)} faults", "",
             "| Device | Address | Port | Result | Latency |", "|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: r["status"] == "open"):
        latency = f"{r['ms']:.1f} ms" if r["ms"] is not None else ""
        lines.append(f"| {r['name']} | {r['host']} | {r['port']} | {r['status']} | {latency} |")
    if changes is not None:
        lines += ["", "## Changes since the previous check", ""] + ([f"- {c}" for c in changes] or ["None."])
    return "\n".join(lines) + "\n"


def to_html(markdown, site):
    """Page to print or save as PDF. Handles only what report() writes."""
    body, table = [], False
    for line in markdown.splitlines():
        if line.startswith("|"):
            if set(line) <= set("|-"):
                continue
            tag = "td" if table else "th"
            cells = "".join(f"<{tag}>{html.escape(c.strip())}</{tag}>" for c in line.strip("|").split("|"))
            body.append(("" if table else "<table>") + f"<tr>{cells}</tr>")
            table = True
            continue
        if table:
            body.append("</table>")
            table = False
        level = len(line) - len(line.lstrip("#"))
        if line:
            tag = f"h{level}" if level else "p"
            body.append(f"<{tag}>{html.escape(line[level:].strip())}</{tag}>")
    if table:
        body.append("</table>")
    style = "body{font:14px sans-serif;margin:2em}table{border-collapse:collapse}td,th{border:1px solid #999;padding:4px 8px}"
    return (f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>{html.escape(site)}</title>'
            f"<style>{style}</style>\n" + "\n".join(body) + "\n</html>\n")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inventory")
    p.add_argument("-o", "--output", help="report file, .md or .html (default: screen)")
    p.add_argument("--previous", metavar="FILE", help="show what changed since this saved result")
    p.add_argument("--save", metavar="FILE", help="save the result for the next --previous")
    p.add_argument("--timeout", type=float, default=2.0)
    a = p.parse_args(argv)
    try:
        inventory = load_inventory(a.inventory)
        before = json.loads(Path(a.previous).read_text(encoding="utf-8")) if a.previous else None
    except (OSError, ValueError, KeyError) as e:
        p.error(f"cannot read the inventory or the previous result: {e}")
    site = inventory.get("site", "site")
    rows = run(inventory, a.timeout)
    text = report(site, rows, changes=None if before is None else differences(before, rows))
    if a.save:
        Path(a.save).write_text(json.dumps(rows, indent=1), encoding="utf-8")
    if a.output and a.output.endswith(".html"):
        text = to_html(text, site)
    if a.output:
        Path(a.output).write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0 if all(r["status"] == "open" for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
