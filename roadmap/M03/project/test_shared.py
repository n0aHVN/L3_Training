"""The shared tests: both sides together, and the server against the recorded response."""
import json
from pathlib import Path

from client import show_price
from server import price_response

RECORDED = json.loads((Path(__file__).parent / "recorded_response.json").read_text(encoding="utf-8"))


def test_client_understands_server():
    assert show_price(price_response({"id": 7, "price": "12.50"})) == "$12.50"


def test_server_matches_the_recorded_response():
    assert price_response(RECORDED["request"]) == RECORDED["response"]
