import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable


@dataclass
class TestCase:
    test_case_id: str
    test_scenario: str
    test_steps: str
    test_data: str
    expected_result: str
    actual_result: str = "Not executed"
    status: str = "Not Run"
    priority: str = "Medium"


REPORT_HEADERS = {
    "test_case_id": "Test Case ID",
    "test_scenario": "Test Scenario",
    "test_steps": "Test Steps",
    "test_data": "Test Data",
    "expected_result": "Expected Result",
    "actual_result": "Actual Result",
    "status": "Status",
    "priority": "Priority",
}


def mock_customer(index: int) -> dict:
    first_names = ["Aarav", "Diya", "Ishaan", "Mira", "Kabir", "Anaya", "Rohan", "Ira", "Dev", "Sana"]
    last_names = ["Sharma", "Patel", "Rao", "Mehta", "Nair", "Kapoor", "Iyer", "Das", "Khan", "Joshi"]
    cities = [
        ("Bengaluru", "560001"),
        ("Pune", "411001"),
        ("Hyderabad", "500001"),
        ("Chennai", "600001"),
        ("Mumbai", "400001"),
        ("Delhi", "110001"),
    ]
    first = first_names[index % len(first_names)]
    last = last_names[(index // 2) % len(last_names)]
    city, postal_code = cities[index % len(cities)]
    return {
        "account": "SV-%06d" % (120001 + index),
        "name": "%s %s" % (first, last),
        "email": "%s.%s%03d@example.com" % (first.lower(), last.lower(), index),
        "mock_password": "VoltDemo-%04d!" % (index + 1),
        "phone": "+91-%05d-%05d" % (90000 + (index % 9999), 10000 + (index * 37) % 89999),
        "city": city,
        "postal_code": postal_code,
        "home_type": ["Apartment", "Independent house", "Villa"][index % 3],
        "monthly_kwh": round(110 + (index * 47 % 620) + (index % 10) / 10, 1),
        "monthly_budget_inr": 1800 + (index * 325 % 12000),
        "tariff_inr_per_kwh": [6.85, 7.2, 7.5, 8.1][index % 4],
        "billing_month": "2026-%02d" % (index % 12 + 1),
        "appliance": ["Air conditioner", "Refrigerator", "Water heater", "Washing machine", "Ceiling fan"][index % 5],
    }


def customer_json(customer: dict) -> str:
    return json.dumps(customer, ensure_ascii=True, sort_keys=True)


def make_case(suite: str, index: int, scenario: str, steps: str, customer: dict, expected: str,
              priority: str = "Medium") -> TestCase:
    return TestCase(
        test_case_id="%s-%03d" % (suite, index + 1),
        test_scenario=scenario,
        test_steps=steps,
        test_data=customer_json(customer),
        expected_result=expected,
        priority=priority,
    )


def write_report(cases: list[TestCase], output: Path, suite_name: str) -> None:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError as exc:
        raise RuntimeError("Install requirements-test.txt to generate Excel reports") from exc

    output.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = suite_name[:31]
    headers = [REPORT_HEADERS[field] for field in asdict(cases[0])]
    sheet.append(["Suite", suite_name])
    sheet.append(headers)
    for case in cases:
        sheet.append(list(asdict(case).values()))
    sheet.freeze_panes = "A3"
    sheet.auto_filter.ref = "A2:%s%d" % (get_column_letter(len(headers)), len(cases) + 2)
    for cell in sheet[2]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="145A32")
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    widths = [18, 38, 58, 60, 48, 48, 14, 14]
    for column, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(column)].width = width
    for row in sheet.iter_rows(min_row=3):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    workbook.save(output)


def run_case(case: TestCase, check: Callable[[], tuple[bool, str]]) -> bool:
    try:
        passed, actual = check()
        case.actual_result = actual
        case.status = "Pass" if passed else "Fail"
    except Exception as exc:
        case.actual_result = "%s: %s" % (type(exc).__name__, exc)
        case.status = "Fail"
    return case.status == "Pass"
