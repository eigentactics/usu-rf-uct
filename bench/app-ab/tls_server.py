#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""HTTP(S) test server on the rig host for the round-5 IoT apps (stdlib only).

    tls_server.py --make-certs DIR --ip 10.42.0.1      # test CA + server certificate (P-256)
    tls_server.py --bind 10.42.0.1 --port 8443 --certs DIR --log requests.jsonl [--firmware F.bin]
    tls_server.py --bind 10.42.0.1 --port 8080 --log requests.jsonl                # plain HTTP

Endpoints (HTTP/1.1, keep-alive):
  GET  /blob?kb=N    N KiB of blob_byte(offset), with Content-Length
  POST /upload?kb=N  checks every byte against blob_byte and answers "ok n=LEN bad=BAD"
  POST /echo         the body, unchanged
  GET  /hello        a short text reply
  GET  /fw.bin       --firmware (OTA)
One JSON line per request (and per TLS handshake) goes to --log: peer, connection id,
TLS version and cipher, server-side handshake time, bytes and duration.
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import itertools
import json
from pathlib import Path
import ssl
import subprocess
import threading
import time
from urllib.parse import parse_qs, urlparse


def blob_bytes(length, offset=0):
    return bytes((((i * 31) ^ (i >> 8) ^ (i >> 16)) & 0xFF) for i in range(offset, offset + length))


BLOB_CACHE = {}


def blob(length):
    if length not in BLOB_CACHE:
        BLOB_CACHE[length] = blob_bytes(length)
    return BLOB_CACHE[length]


def make_certs(directory, ip):
    """A throwaway CA and server certificate for one rig host's isolated test network."""
    directory.mkdir(parents=True, exist_ok=True)
    d = str(directory)

    def openssl(*args):
        subprocess.run(["openssl", *args], check=True, capture_output=True)
    openssl("req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-keyout",
            f"{d}/ca.key", "-out", f"{d}/ca.pem", "-days", "3650", "-subj", "/CN=c3-app-ab test CA")
    openssl("req", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-keyout",
            f"{d}/server.key", "-out", f"{d}/server.csr", "-subj", f"/CN={ip}")
    (directory / "server.ext").write_text(f"subjectAltName=IP:{ip}\nbasicConstraints=CA:FALSE\n")
    openssl("x509", "-req", "-in", f"{d}/server.csr", "-CA", f"{d}/ca.pem", "-CAkey", f"{d}/ca.key",
            "-CAcreateserial", "-out", f"{d}/server.pem", "-days", "3650", "-extfile", f"{d}/server.ext")
    (directory / "ca.key").chmod(0o600)
    (directory / "server.key").chmod(0o600)


class Log:
    def __init__(self, path):
        self.stream = open(path, "a", buffering=1) if path else None
        self.lock = threading.Lock()

    def write(self, **row):
        row["wall"] = round(time.time(), 3)
        if self.stream:
            with self.lock:
                self.stream.write(json.dumps(row) + "\n")


CONNECTIONS = itertools.count(1)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 16

    def __init__(self, address, context, log, firmware):
        self.context, self.log, self.firmware = context, log, firmware
        super().__init__(address, Handler)

    def get_request(self):
        sock, peer = super().get_request()
        if self.context:
            sock = self.context.wrap_socket(sock, server_side=True, do_handshake_on_connect=False)
        return sock, peer


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30

    def setup(self):
        self.conn_id = next(CONNECTIONS)
        if isinstance(self.request, ssl.SSLSocket):
            self.request.settimeout(30)
            start = time.perf_counter()
            try:
                self.request.do_handshake()
            except (OSError, ssl.SSLError) as exc:
                self.server.log.write(event="handshake_failed", conn=self.conn_id, peer=self.client_address[0],
                                      error=f"{type(exc).__name__}: {exc}")
                raise
            self.server.log.write(event="handshake", conn=self.conn_id, peer=self.client_address[0],
                                  ms=round((time.perf_counter() - start) * 1e3, 2), version=self.request.version(),
                                  cipher=self.request.cipher()[0])
        super().setup()

    def log_message(self, *args):
        pass

    def _reply(self, status, body, content_type="application/octet-stream"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _query(self):
        url = urlparse(self.path)
        return url.path, {k: v[0] for k, v in parse_qs(url.query).items()}

    def do_GET(self):
        start = time.perf_counter()
        path, query = self._query()
        if path == "/blob":
            body = blob(int(query.get("kb", "1")) * 1024)
            self._reply(200, body)
        elif path == "/hello":
            body = b"hello from rig host\n"
            self._reply(200, body, "text/plain")
        elif path == "/fw.bin" and self.server.firmware:
            body = self.server.firmware.read_bytes()
            self._reply(200, body)
        else:
            body = b"not found\n"
            self._reply(404, body, "text/plain")
        self.server.log.write(event="get", conn=self.conn_id, peer=self.client_address[0], path=self.path,
                              bytes=len(body), ms=round((time.perf_counter() - start) * 1e3, 2))

    def do_POST(self):
        start = time.perf_counter()
        path, query = self._query()
        length = int(self.headers.get("Content-Length", "0"))
        data = self.rfile.read(length)
        if path == "/upload":
            expected = blob(length)
            bad = sum(a != b for a, b in zip(data, expected)) + abs(len(data) - length)
            want = int(query.get("kb", "0")) * 1024
            if want and want != len(data):
                bad += 1
            body = f"ok n={len(data)} bad={bad}\n".encode()
            self._reply(200, body, "text/plain")
            self.server.log.write(event="upload", conn=self.conn_id, peer=self.client_address[0], bytes=len(data),
                                  bad=bad, ms=round((time.perf_counter() - start) * 1e3, 2))
        elif path == "/echo":
            self._reply(200, data)
            self.server.log.write(event="echo", conn=self.conn_id, peer=self.client_address[0], bytes=len(data),
                                  ms=round((time.perf_counter() - start) * 1e3, 2))
        else:
            self._reply(404, b"not found\n", "text/plain")


def serve(bind, port, certs=None, log=None, firmware=None):
    """Start a server thread; returns the server (call .shutdown())."""
    context = None
    if certs:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(Path(certs) / "server.pem", Path(certs) / "server.key")
    server = Server((bind, port), context, Log(log), Path(firmware) if firmware else None)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--make-certs", type=Path, metavar="DIR")
    parser.add_argument("--ip", default="10.42.0.1")
    parser.add_argument("--bind", default="10.42.0.1")
    parser.add_argument("--port", type=int, default=8443)
    parser.add_argument("--certs", type=Path, help="directory with server.pem and server.key (TLS); omit for HTTP")
    parser.add_argument("--log", type=Path)
    parser.add_argument("--firmware", type=Path)
    args = parser.parse_args()
    if args.make_certs:
        make_certs(args.make_certs, args.ip)
        return
    serve(args.bind, args.port, args.certs, args.log, args.firmware)
    print(f"serving on {args.bind}:{args.port}", flush=True)
    threading.Event().wait()


if __name__ == "__main__":
    main()
