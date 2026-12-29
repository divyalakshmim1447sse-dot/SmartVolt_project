import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from test_suites.common import TestCase, make_case, mock_customer, run_case, write_report


ROOT = Path(__file__).resolve().parents[2]
WEB_ROOT = ROOT / "smart volt web"


def create_cases() -> list[TestCase]:
    return [
        make_case(
            "SEL", i, "Login form accepts a mock account for %s" % customer["city"],
            "Open the local login page, enter the mock email and password, and verify both values without submitting.",
            customer, "Login page and required controls remain available; entered values match the test data.", "High",
        )
        for i in range(300)
        for customer in [mock_customer(i)]
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 300 Selenium UI checks against the local SmartVolt web client.")
    parser.add_argument("--report", default="test-reports/selenium-testing.xlsx")
    args = parser.parse_args()
    cases = create_cases()
    server = None
    driver = None

    class QuietHandler(SimpleHTTPRequestHandler):
        def __init__(self, *handler_args, **handler_kwargs):
            super().__init__(*handler_args, directory=str(WEB_ROOT), **handler_kwargs)

        def log_message(self, fmt, *values):
            pass

    try:
        server = ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
        Thread(target=server.serve_forever, daemon=True).start()
        options = webdriver.ChromeOptions()
        options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        driver = webdriver.Chrome(options=options)
        driver.set_page_load_timeout(20)
        driver.get("http://127.0.0.1:%d/login.html" % server.server_address[1])
        wait = WebDriverWait(driver, 10)
        email = wait.until(lambda browser: browser.find_element(By.ID, "email"))
        password = driver.find_element(By.ID, "password")
        button = driver.find_element(By.ID, "login-btn")

        for index, case in enumerate(cases):
            customer = mock_customer(index)

            def check():
                email.clear()
                email.send_keys(customer["email"])
                password.clear()
                password.send_keys(customer["mock_password"])
                valid = (
                    driver.title == "Login - SmartVolt+"
                    and email.get_attribute("value") == customer["email"]
                    and password.get_attribute("value") == customer["mock_password"]
                    and button.is_displayed()
                    and button.is_enabled()
                )
                return valid, "Title=%r; email field populated; password field populated; login button enabled." % driver.title

            run_case(case, check)
    except Exception as exc:
        for case in cases:
            if case.status == "Not Run":
                case.actual_result = "Browser setup or UI check failed: %s: %s" % (type(exc).__name__, exc)
                case.status = "Fail"
    finally:
        if driver is not None:
            driver.quit()
        if server is not None:
            server.shutdown()
            server.server_close()

    output = Path(args.report)
    write_report(cases, output, "Selenium Automation Testing")
    failed = sum(case.status != "Pass" for case in cases)
    print("Selenium suite: %d cases, %d failed; report: %s" % (len(cases), failed, output))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
