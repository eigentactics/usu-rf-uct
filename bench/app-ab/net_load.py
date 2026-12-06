#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""HTTP load against one base URL with every byte verified; prints one JSON object (stdlib only).

    net_load.py http://10.42.0.1:8080 --hello 20 --blob 10 --blob-kb 256 --echo 30 [--label fwd]

iot_ab.py's AP+STA scenario runs it inside the network namespace of the host's second card
(a client of the board's SoftAP), so its traffic crosses the board's NAPT, and in the root
namespace against the board's station address. Every request uses a new TCP connection.
/hello replies must start with "hello"; /blob?kb=N must be blob_byte(0..N*1024); /echo must
return the random body unchanged.
"""
import argparse
import http.client
import json
import random
import statistics
import time
from urllib.parse import urlparse


def blob_bytes(length):
    return bytes(((i * 31) ^ (i >> 8) ^ (i >> 16)) & 0xFF for i in range(length))


def pct(values):
    if not values:
        return {}
    ordered = sorted(values)

    def at(q):
        return ordered[min(len(ordered) - 1, max(0, round(q * (len(ordered) - 1))))]
    return {"n": len(ordered), "p50_ms": round(at(0.5) * 1e3, 2), "p90_ms": round(at(0.9) * 1e3, 2),
            "max_ms": round(ordered[-1] * 1e3, 2)}


def request(host, port, method, path, body=None, timeout=30):
    start = time.perf_counter()
    connection = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        connection.request(method, path, body=body,
                           headers={"Content-Type": "application/octet-stream"} if body is not None else {})
        response = connection.getresponse()
        data = response.read()
        return response.status, data, time.perf_counter() - start
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("base")
    parser.add_argument("--label", default="")
    parser.add_argument("--hello", type=int, default=0)
    parser.add_argument("--blob", type=int, default=0)
    parser.add_argument("--blob-kb", type=int, default=256)
    parser.add_argument("--echo", type=int, default=0)
    parser.add_argument("--echo-bytes", type=int, default=4096)
    parser.add_argument("--seed", type=int, default=5)
    args = parser.parse_args()
    url = urlparse(args.base)
    host, port = url.hostname, url.port or 80
    result = {"label": args.label, "base": args.base, "started": round(time.time(), 3)}
    for kind, count in (("hello", args.hello), ("blob", args.blob), ("echo", args.echo)):
        if not count:
            continue
        ok, failures, latencies, rates = 0, [], [], []
        expected = blob_bytes(args.blob_kb * 1024) if kind == "blob" else None
        rng = random.Random(args.seed)
        for i in range(count):
            try:
                if kind == "hello":
                    status, data, seconds = request(host, port, "GET", "/hello")
                    good = status == 200 and data.startswith(b"hello")
                elif kind == "blob":
                    status, data, seconds = request(host, port, "GET", f"/blob?kb={args.blob_kb}", timeout=60)
                    good = status == 200 and data == expected
                    if good:
                        rates.append(len(data) / seconds / 1024)
                else:
                    body = rng.randbytes(args.echo_bytes)
                    status, data, seconds = request(host, port, "POST", "/echo", body=body)
                    good = status == 200 and data == body
                if good:
                    ok += 1
                    latencies.append(seconds)
                else:
                    failures.append({"i": i, "status": status, "length": len(data)})
            except (OSError, http.client.HTTPException) as exc:
                failures.append({"i": i, "error": f"{type(exc).__name__}: {exc}"})
        entry = {"requests": count, "ok": ok, "failure_count": len(failures), "failures": failures[:10],
                 "latency": pct(latencies)}
        if kind == "blob":
            entry["kb"] = args.blob_kb
            entry["kib_s_median"] = round(statistics.median(rates), 1) if rates else None
        result[kind] = entry
    result["seconds"] = round(time.time() - result["started"], 2)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
