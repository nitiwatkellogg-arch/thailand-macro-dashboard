"""Thailand Macroeconomic & International Finance Monitor - command-line entry point.

Usage (run from this folder):
  python dashboard.py refresh [--only gdp cpi ...]   retrieve latest data, update dashboard, log results
  python dashboard.py serve [--no-browser]           launch local web server (http://127.0.0.1:8765)
  python dashboard.py verify                         independent verification vs official tables
  python dashboard.py changes [OLD_ID NEW_ID]        what changed since the previous refresh
  python dashboard.py summary                        rule-based summary of the current situation
  python dashboard.py status                         per-source refresh status
  python dashboard.py bundle                         rebuild web/data.js from stored data (no download)
"""
from __future__ import annotations

import argparse
import http.server
import json
import socket
import sys
import threading
import webbrowser
from functools import partial

sys.stdout.reconfigure(encoding="utf-8")  # Thai text / symbols on Windows consoles

from pipeline.common import WEB_DIR, settings  # noqa: E402


def cmd_refresh(a):
    from pipeline.refresh import run_refresh
    print("Refreshing Thailand economic dashboard ...")
    s = run_refresh(only=a.only)
    return 0 if s["status"] != "failed" else 1


def _port_in_use(host, port) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def cmd_serve(a):
    host, port = settings()["server"]["host"], settings()["server"]["port"]
    url = f"http://{host}:{port}/"
    if _port_in_use(host, port):
        print(f"Dashboard server already running at {url}")
        if not a.no_browser:
            webbrowser.open(url)
        return 0
    if not (WEB_DIR / "data.js").exists():
        from pipeline.bundle import build_bundle
        build_bundle()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def end_headers(self):  # always serve the freshest data after a refresh
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def log_message(self, *args):
            pass

    httpd = http.server.ThreadingHTTPServer((host, port), partial(Handler, directory=str(WEB_DIR)))
    print(f"Thailand Macroeconomic & International Finance Monitor running at {url}  (Ctrl+C to stop)")
    if not a.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


def cmd_verify(a):
    from pipeline.verify import run_verification
    return 0 if run_verification() else 1


def cmd_changes(a):
    from pipeline.compare import compare, format_report
    print(format_report(compare(*(a.ids or []))))
    return 0


def cmd_summary(a):
    from pipeline.outlook import build_outlook
    o = build_outlook()
    print("THAILAND - CURRENT ECONOMIC SITUATION (rule-based, from stored data)\n")
    for it in o["assessments"]:
        print(f"* {it['topic']}: {it['status'].upper()}\n    {it['statement']}\n    [comparison: {it['comparison']}]")
    print("\nOverall assessment:")
    for p in o["overall"]:
        print(f"  [{p['type']}] {p['text']}")
    print("\n" + o["disclaimer"])
    return 0


def cmd_status(a):
    from pipeline.refresh import STATE_FILE, load_json
    st = load_json(STATE_FILE, {})
    print(json.dumps({k: st.get(k) for k in ("last_attempt", "last_full_success", "timezone")}, indent=2))
    for k, v in st.get("indicators", {}).items():
        print(f"{k:8} {v.get('status', '?'):8} latest_obs={v.get('latest_observation', '')} "
              f"last_success={v.get('last_success', '')} {('ERROR ' + v['error']) if v.get('error') else ''}")
    return 0


def cmd_bundle(a):
    from pipeline.bundle import build_bundle
    build_bundle()
    print(f"Rebuilt {WEB_DIR / 'data.js'}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("refresh"); r.add_argument("--only", nargs="+"); r.set_defaults(f=cmd_refresh)
    s = sub.add_parser("serve"); s.add_argument("--no-browser", action="store_true"); s.set_defaults(f=cmd_serve)
    sub.add_parser("verify").set_defaults(f=cmd_verify)
    c = sub.add_parser("changes"); c.add_argument("ids", nargs="*"); c.set_defaults(f=cmd_changes)
    sub.add_parser("summary").set_defaults(f=cmd_summary)
    sub.add_parser("status").set_defaults(f=cmd_status)
    sub.add_parser("bundle").set_defaults(f=cmd_bundle)
    a = p.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
