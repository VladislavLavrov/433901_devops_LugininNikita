"""End-to-end check of the application, PostgreSQL insert and readback."""
import json
import os
from urllib.request import Request, urlopen

base = os.environ.get("TRAFFIC_API", "http://127.0.0.1:18067")


def request(path, method="GET"):
    with urlopen(Request(base + path, method=method), timeout=12) as response:
        return response.status, json.load(response)


assert request("/health") == (200, {"database": "ok"})
status, report = request("/analyses", "POST")
assert status == 201
assert report["packets"] == 69
assert report["protocols"] == {"TCP": 31, "UDP": 38}
assert len(report["flows"]) == 2
assert report["alerts"] == [{"second": 3, "address": "192.0.2.90", "packets": 38}]
assert request("/analyses/" + str(report["id"])) == (200, report)
assert request("/analyses")[1][0]["id"] >= report["id"]
print(f"PostgreSQL: insert/read OK, analysis #{report['id']}")
print(f"Packets: {report['packets']}; bidirectional flows: 2; anomaly: 38 packets/s")

