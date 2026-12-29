import argparse
from pathlib import Path
from time import sleep

from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.webdriver.common.appiumby import AppiumBy

from test_suites.common import TestCase, make_case, mock_customer, run_case, write_report


def create_cases() -> list[TestCase]:
    return [
        make_case(
            "APP", i, "Android login form remains usable for a mock %s account" % customer["home_type"],
            "Locate the login fields, enter the mock email and a non-production password, and confirm the email value.",
            customer, "The native login form is visible and the email field retains the entered mock value.", "High",
        )
        for i in range(300)
        for customer in [mock_customer(i)]
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 300 Appium UI checks on the configured Android emulator.")
    parser.add_argument("--report", default="test-reports/appium-testing.xlsx")
    parser.add_argument("--appium-url", default="http://127.0.0.1:4723")
    parser.add_argument("--app-id", default="com.smartvolt.app")
    parser.add_argument("--activity", default="com.smartvolt.app.MainActivity")
    args = parser.parse_args()
    cases = create_cases()
    driver = None

    try:
        options = UiAutomator2Options()
        options.platform_name = "Android"
        options.automation_name = "UiAutomator2"
        options.device_name = "Android Emulator"
        options.app_package = args.app_id
        options.app_activity = args.activity
        options.no_reset = True
        driver = webdriver.Remote(args.appium_url, options=options)
        driver.implicitly_wait(10)

        # The app has an intentional two-second splash before the sign-in form.
        sleep(3)
        for index, case in enumerate(cases):
            customer = mock_customer(index)

            def check():
                fields = driver.find_elements(AppiumBy.ANDROID_UIAUTOMATOR,
                                              'new UiSelector().className("android.widget.EditText")')
                if len(fields) < 2:
                    return False, "Expected two editable login fields; found %d." % len(fields)
                email, password = fields[0], fields[1]
                welcome_visible = bool(driver.find_elements(AppiumBy.ANDROID_UIAUTOMATOR,
                                                             'new UiSelector().text("Welcome back")'))
                password_visible = bool(driver.find_elements(AppiumBy.ANDROID_UIAUTOMATOR,
                                                              'new UiSelector().text("Password")'))
                email.click()
                email.clear()
                email.send_keys(customer["email"])
                password.click()
                password.clear()
                password.send_keys(customer["mock_password"])
                entered = email.get_attribute("text")
                password_entered = password.get_attribute("text") == customer["mock_password"]
                passed = entered == customer["email"] and password_entered and welcome_visible and password_visible
                return passed, "Login fields=%d; welcome heading=%s; email and mock password accepted=%s." % (
                    len(fields), welcome_visible, entered == customer["email"] and password_entered)

            run_case(case, check)
    except Exception as exc:
        for case in cases:
            if case.status == "Not Run":
                case.actual_result = "Appium setup or UI check failed: %s: %s" % (type(exc).__name__, exc)
                case.status = "Fail"
    finally:
        if driver is not None:
            driver.quit()

    output = Path(args.report)
    write_report(cases, output, "Appium Mobile Application Testing")
    failed = sum(case.status != "Pass" for case in cases)
    print("Appium suite: %d cases, %d failed; report: %s" % (len(cases), failed, output))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
