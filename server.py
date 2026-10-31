"""Local-only research dashboard. Start: python server.py"""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import json
from risk_engine import Config, run_analysis

ROOT = Path(__file__).resolve().parent


@lru_cache(maxsize=32)
def cached(cfg):
    return json.dumps(run_analysis(cfg), allow_nan=False).encode()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "web"), **kwargs)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path != "/api/analysis":
            return super().do_GET()
        try:
            q = {k: v[0] for k,v in parse_qs(url.query).items()}
            cfg = Config(confidence=float(q.get("confidence", .99)), window=int(q.get("window", 250)),
                         simulations=int(q.get("simulations", 20000)), seed=int(q.get("seed", 42)),
                         notional=float(q.get("notional", 10000000)),
                         weights=tuple(float(v) for v in q.get("weights", ".6,.25,.15").split(",")),
                         start=q.get("start", "2019-01-01"), end=q.get("end", "2021-12-31"), df=int(q.get("df", 5)))
            payload = cached(cfg)
            self.send_response(200)
        except (ValueError, TypeError, OverflowError) as exc:
            payload = json.dumps({"error": str(exc)}).encode()
            self.send_response(400)
        except Exception:
            payload = json.dumps({"error": "Analysis failed. Check the data files and server console."}).encode()
            self.send_response(500)
            import traceback
            traceback.print_exc()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    print("TailRisk research dashboard: http://127.0.0.1:8765", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
