import argparse
import concurrent.futures
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.error import URLError
from urllib.request import urlopen

from test_suites.common import TestCase, make_case, mock_customer, run_case, write_report


ROOT = Path(__file__).resolve().parents[2]
WEB_ROOT = ROOT / "smart volt web"
PAGES = [
    "index.html", "login.html", "register.html", "forgot.html", "dashboard.html",
    "appliances.html", "analytics.html", "monthly_bill.html", "profile.html",
]


def create_cases() -> list[TestCase]:
    return [
        make_case(
            "LOAD", i, "Concurrent page delivery for %s customer" % customer["home_type"],
            "GET the local %s page; record HTTP status, response size, and elapsed time." % PAGES[i % len(PAGES)],
            customer, "HTTP 200, non-empty HTML, and response time below 5 seconds.", "High",
        )
        for i in range(300)
        for customer in [mock_customer(i)]
    ]


def fetch_page(base_url: str, case: TestCase) -> tuple[bool, str]:
    case_index = int(case.test_case_id.rsplit("-", 1)[1]) - 1
    page = PAGES[case_index % len(PAGES)]
    started = time.perf_counter()
    with urlopen(base_url + "/" + page, timeout=10) as response:
        body = response.read()
        elapsed_ms = (time.perf_counter() - started) * 1000
        passed = response.status == 200 and bool(body) and elapsed_ms < 5000
        return passed, "HTTP %d; %d bytes; %.1f ms" % (response.status, len(body), elapsed_ms)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 300 bounded load checks against a loopback-only SmartVolt fixture.")
    parser.add_argument("--report", default="test-reports/load-testing.xlsx")
    args = parser.parse_args()

    class QuietHandler(SimpleHTTPRequestHandler):
        def __init__(self, *handler_args, **handler_kwargs):
            super().__init__(*handler_args, directory=str(WEB_ROOT), **handler_kwargs)

        def log_message(self, fmt, *values):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    server_thread = Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    base_url = "http://127.0.0.1:%d" % server.server_address[1]
    cases = create_cases()
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
            futures = {pool.submit(fetch_page, base_url, case): case for case in cases}
            for future, case in futures.items():
                run_case(case, future.result)
    except (OSError, URLError) as exc:
        for case in cases:
            if case.status == "Not Run":
                case.actual_result = "Load fixture request failed: %s" % exc
                case.status = "Fail"
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)

    output = Path(args.report)
    write_report(cases, output, "Load Testing")
    failed = sum(case.status != "Pass" for case in cases)
    print("Load suite: %d cases, %d failed; report: %s" % (len(cases), failed, output))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
