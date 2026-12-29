# SmartVolt test suites

Each suite has its own GitHub Actions workflow (`workflow_dispatch`) and produces an
Excel report containing 300 data-driven cases. Reports are uploaded as downloadable
workflow artifacts, including when a test step fails.
Each workbook includes Test Case ID, Test Scenario, Test Steps, Test Data, Expected
Result, Actual Result, Status, and Priority columns.

## Run locally

Install the shared report dependency:

```powershell
python -m pip install -r test_suites\requirements-test.txt
```

Run the load or passive security suite independently:

```powershell
python -m test_suites.load.run
python -m test_suites.vulnerability.run
```

For browser automation, install Chrome and the Selenium dependencies:

```powershell
python -m pip install -r test_suites\requirements-selenium.txt
python -m test_suites.selenium.run
```

For mobile automation, install the Appium dependencies, start an Appium server with
the UiAutomator2 driver, install the SmartVolt Android app on a running emulator,
then run:

```powershell
python -m pip install -r test_suites\requirements-appium.txt
python -m test_suites.appium.run
```

The four workflow files build/provision their own required environments. Generated
workbooks are written to `test-reports\` and are excluded from source control.

## Test safety and data

All account, contact, usage, billing, and password values are deterministic synthetic
fixtures. Addresses use the reserved `example.com` domain. Browser and mobile tests
exercise only local UI forms and do not submit credentials. The load suite binds its
fixture server exclusively to loopback and caps concurrency at 12 workers. The
vulnerability suite performs passive source checks only; it does not send probes or
attempt exploitation. Its findings make the workflow fail while preserving the report.
