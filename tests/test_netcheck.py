import json
import socket
import pytest
import netcheck


@pytest.fixture
def server():
    with socket.create_server(("127.0.0.1", 0)) as s:
        yield s.getsockname()[1]


@pytest.fixture
def closed_port():
    with socket.create_server(("127.0.0.1", 0)) as s:
        port = s.getsockname()[1]
    return port


def test_open_and_closed(server, closed_port):
    status, ms = netcheck.check_port("127.0.0.1", server)
    assert status == "open" and ms >= 0
    assert netcheck.check_port("127.0.0.1", closed_port) == ("host up, port closed", None)


def test_report_lists_faults_first(server, closed_port, tmp_path):
    inv = tmp_path / "inv.json"
    inv.write_text(json.dumps({"site": "Lab", "devices": [
        {"name": "good", "host": "127.0.0.1", "ports": [server]},
        {"name": "bad", "host": "127.0.0.1", "ports": [closed_port]}]}))
    out = tmp_path / "r.md"
    assert netcheck.main([str(inv), "-o", str(out)]) == 1
    text = out.read_text()
    assert "2 checks · 1 faults" in text and text.index("| bad") < text.index("| good")


def test_bad_inventory(tmp_path):
    inv = tmp_path / "inv.json"
    inv.write_text('{"devices": [{"name": "x"}]}')
    with pytest.raises(ValueError):
        netcheck.load_inventory(inv)


def test_changes_since_the_previous_check(server, closed_port, tmp_path, capsys):
    inv, state, page = (tmp_path / n for n in ("inv.json", "state.json", "r.html"))

    def inventory(*ports):
        inv.write_text(json.dumps({"site": "Lab <1>", "devices": [{"name": "pc", "host": "127.0.0.1", "ports": ports}]}))

    inventory(server)
    assert netcheck.main([str(inv), "--save", str(state)]) == 0
    assert netcheck.main([str(inv), "--previous", str(state)]) == 0
    assert "previous check\n\nNone." in capsys.readouterr().out
    inventory(closed_port)
    assert netcheck.main([str(inv), "--previous", str(state), "-o", str(page)]) == 1
    text = page.read_text()
    assert f"pc port {closed_port}: host up, port closed, was not checked" in text
    assert f"pc port {server}: no longer checked" in text
    assert "<title>Lab &lt;1&gt;</title>" in text and text.count("<table>") == text.count("</table>") == 1
