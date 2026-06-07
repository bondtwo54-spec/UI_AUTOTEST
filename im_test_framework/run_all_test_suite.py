#!/usr/bin/env python
# -*- coding: utf-8 -*-

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_TESTS_PATH = str(BASE_DIR / "tests")
DEFAULT_PROFILE_FILE = str(BASE_DIR / "data" / "runtime_profile.json")
DEFAULT_RESULTS_ROOT = str(BASE_DIR / "artifacts" / "allure-results")
DEFAULT_REPORT_ROOT = str(BASE_DIR / "artifacts" / "allure-report")
DEFAULT_SUMMARY_ROOT = str(BASE_DIR / "artifacts" / "run-summary")


def now_run_id() -> str:
    return time.strftime("%Y%m%d_%H%M%S")


def resolve_path(path_text: str) -> Path:
    path = Path(path_text)
    if path.is_absolute():
        return path
    return (BASE_DIR / path).resolve()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="单入口执行 IM pytest 用例并生成 Allure 报告")
    parser.add_argument(
        "--tests-path",
        default=DEFAULT_TESTS_PATH,
        help="可配置测试路径: tests / tests/channel / tests/group / tests/private",
    )
    parser.add_argument("--profile-file", default=DEFAULT_PROFILE_FILE)
    parser.add_argument("--run-id", default="")
    parser.add_argument("--results-root", default=DEFAULT_RESULTS_ROOT)
    parser.add_argument("--report-root", default=DEFAULT_REPORT_ROOT)
    parser.add_argument("--summary-root", default=DEFAULT_SUMMARY_ROOT)
    parser.add_argument(
        "--pytest-args",
        nargs="*",
        default=[],
        help="额外pytest参数，例如: --pytest-args -k smoke -m channel",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_id = args.run_id.strip() or now_run_id()

    tests_path = resolve_path(args.tests_path)
    profile_file = resolve_path(args.profile_file)
    results_root = resolve_path(args.results_root)
    report_root = resolve_path(args.report_root)
    summary_root = resolve_path(args.summary_root)

    if not tests_path.exists():
        raise FileNotFoundError(f"tests_path not found: {tests_path}")
    if not profile_file.exists():
        raise FileNotFoundError(f"profile_file not found: {profile_file}")

    results_dir = results_root / run_id
    report_dir = report_root / run_id
    log_file = summary_root / f"{run_id}_pytest.log"
    summary_file = summary_root / f"{run_id}_all_suite_summary.json"

    results_dir.mkdir(parents=True, exist_ok=True)
    report_dir.parent.mkdir(parents=True, exist_ok=True)
    summary_root.mkdir(parents=True, exist_ok=True)

    print("=" * 72)
    print("IM Single Entry Test Runner")
    print("=" * 72)
    print(f"run_id: {run_id}")
    print(f"tests_path: {tests_path}")
    print(f"profile_file: {profile_file}")
    print(f"results_dir: {results_dir}")
    print(f"report_dir: {report_dir}")
    if args.pytest_args:
        print(f"extra_pytest_args: {args.pytest_args}")
    print()

    pytest_cmd = [
        sys.executable,
        "-m",
        "pytest",
        str(tests_path),
        "--profile-file",
        str(profile_file),
        "--alluredir",
        str(results_dir),
        *args.pytest_args,
    ]
    print("pytest cmd:")
    print(" ".join(pytest_cmd))
    print()
    start_ts = time.time()
    pytest_proc = subprocess.run(pytest_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    duration_seconds = round(time.time() - start_ts, 3)
    log_file.write_text(pytest_proc.stdout, encoding="utf-8")

    allure_cmd = [
        "allure",
        "generate",
        str(results_dir),
        "-o",
        str(report_dir),
        "--clean",
    ]
    print("allure cmd:")
    print(" ".join(allure_cmd))
    print()
    allure_proc = subprocess.run(allure_cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    allure_log_file = summary_root / f"{run_id}_allure_generate.log"
    allure_log_file.write_text(allure_proc.stdout, encoding="utf-8")

    summary = {
        "run_id": run_id,
        "tests_path": str(tests_path),
        "profile_file": str(profile_file),
        "pytest_return_code": pytest_proc.returncode,
        "allure_return_code": allure_proc.returncode,
        "duration_seconds": duration_seconds,
        "pytest_log_file": str(log_file),
        "allure_log_file": str(allure_log_file),
        "allure_results_dir": str(results_dir),
        "allure_report_dir": str(report_dir),
    }
    summary_file.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=" * 72)
    print("Run Summary")
    print("=" * 72)
    print(f"pytest_return_code: {pytest_proc.returncode}")
    print(f"allure_return_code: {allure_proc.returncode}")
    print(f"summary_json: {summary_file}")
    print(f"allure_report: {report_dir / 'index.html'}")

    if pytest_proc.returncode != 0:
        sys.exit(pytest_proc.returncode)
    if allure_proc.returncode != 0:
        sys.exit(allure_proc.returncode)


if __name__ == "__main__":
    main()
