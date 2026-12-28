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
