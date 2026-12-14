"""Audit or load Korean Road Traffic Authority annual road risk CSVs."""

import argparse
from collections import Counter
from contextlib import ExitStack
import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path
import os
import re

PROJECT = Path(__file__).resolve().parents[1]
INPUT = PROJECT / "data" / "safety" / "한국도로교통공단_도로위험도지수_2018-2025_원본"
YEARS = tuple(range(2018, 2026))
HEADER = (
    "세분화링크아이디", "기준년도", "사망사고건수", "중상사고건수", "경상사고건수", "부상신고사고건수",
    "사망자수", "중상자수", "경상자수", "부상신고자수", "세분화된 링크의 길이(m)", "세분화된 링크 값",
    "도로위험도 지수 변환 값",
)
COLUMNS = (
    "segment_link_id", "stat_year", "fatal_accident_count", "serious_injury_accident_count",
    "minor_injury_accident_count", "reported_injury_accident_count", "death_count", "serious_injury_count",
    "minor_injury_count", "reported_injury_count", "link_length_m", "geometry_wkt", "road_risk_index",
)
SHAPE = re.compile(r"(LINESTRING|MULTILINESTRING)\s*\((.+)\)", re.S)
MULTI = re.compile(r"\([^()]+\)(?:\s*,\s*\([^()]+\))*")
GROUP = re.compile(r"\(([^()]*)\)")
POINT = re.compile(r"[+-]?\d+(?:\.\d+)?\s+[+-]?\d+(?:\.\d+)?")
LINK_ID = re.compile(r"[0-9]+(?:_[0-9]+)+")


def valid_wkt(value):
    shape = SHAPE.fullmatch(value)
    if not shape:
        return False
    if shape[1] == "LINESTRING":
        lines = [shape[2]]
    elif MULTI.fullmatch(shape[2].strip()):
        lines = GROUP.findall(shape[2])
    else:
        return False
    for line in lines:
        points = line.split(",")
        if len(points) < 2 or not all(POINT.fullmatch(point.strip()) for point in points):
            return False
    return True


def normalize(row, year):
    if len(row) != len(HEADER):
        return None, "열 개수 불일치"
    fields = tuple(value.strip() for value in row)
    if fields[1] != str(year):
        return None, "기준연도 불일치"
    if len(fields[0]) > 64 or not LINK_ID.fullmatch(fields[0]):
        return None, "세분화링크 ID 형식 오류"
    counts = fields[2:10]
    if any(not x.isascii() or not x.isdecimal() or int(x) > 4294967295 for x in counts):
        return None, "사고·인명 수치 오류"

    try:
        length = Decimal(fields[10])
        risk = Decimal(fields[12])
    except InvalidOperation:
        return None, "길이·위험도 숫자 형식 오류"
    if not (
        length.is_finite() and 0 < length < 10_000_000_000 and length.as_tuple().exponent >= -8
        and risk.is_finite() and 0 <= risk < 10_000_000_000 and risk.as_tuple().exponent >= -4
    ):
        return None, "길이·위험도 범위 오류"
    if not valid_wkt(fields[11]):
        return None, "도로 선형 WKT 오류"

    return (fields[0], year, *map(int, counts), length, fields[11], risk), None


def process_year(path, year, cursor=None, report=None):
    summary = Counter()
    seen_ids = set()
    batch = []
    quoted = [chr(96) + name + chr(96) for name in COLUMNS]
    insert = (
        f"INSERT INTO road_segment_safety_risk ({', '.join(quoted)}) "
        f"VALUES ({', '.join(['%s'] * len(quoted))}) AS incoming ON DUPLICATE KEY UPDATE "
        + ", ".join(f"{name}=incoming.{name}" for name in quoted[2:])
    )
    with path.open(encoding="cp949", newline="") as stream:
        reader = csv.reader(stream)
        if tuple(next(reader, ())) != HEADER:
            raise ValueError(f"예상한 헤더와 다릅니다. {path.name}")
        for row in reader:
            record, problem = normalize(row, year)
            if problem is None and record[0] in seen_ids:
                raise ValueError(f"{path.name} {reader.line_num}행: 같은 연도의 구간 ID가 중복됩니다.")
            if problem:
                summary[problem] += 1
                if report:
                    get = lambda n: row[n].strip()[:120] if n < len(row) else ""
                    report.writerow([path.name, reader.line_num, problem, get(0), get(1), get(12)])
                continue
            seen_ids.add(record[0])
            summary["정상"] += 1
            if cursor is not None:
                batch.append(record)
                if len(batch) >= 500:
                    cursor.executemany(insert, batch)
                    batch.clear()
    if batch:
        cursor.executemany(insert, batch)
    return summary


def connect():
    from dotenv import dotenv_values
    import mysql.connector

    file_values = dotenv_values(PROJECT / ".env", encoding="utf-8-sig", interpolate=False)
    def setting(name, default=None):
        return os.environ.get(name) or file_values.get(name) or default

    host = setting("SAFETY_DB_HOST")
    user = setting("SAFETY_DB_USER")
    password = setting("SAFETY_DB_PASSWORD")
    if not all((host, user, password)):
        raise SystemExit("SAFETY_DB_HOST, SAFETY_DB_USER, SAFETY_DB_PASSWORD를 설정하세요.")
    return mysql.connector.connect(
        host=host, user=user, password=password,
        port=int(setting("SAFETY_DB_PORT", 3306)), database="safetydb",
        charset="utf8mb4", autocommit=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", type=int, choices=YEARS, nargs="+", default=YEARS)
    parser.add_argument("--report", type=Path, help="제외 행 CSV 작성 위치")
    parser.add_argument("--load", action="store_true", help="연결한 safetydb에 정상 행 적재")
    args = parser.parse_args()
    with ExitStack() as stack:
        report = None
        if args.report:
            report = csv.writer(stack.enter_context(args.report.open("w", encoding="utf-8-sig", newline="")))
            report.writerow(["원본파일", "원본행번호", "제외사유", "구간ID", "원본기준년도", "원본위험도"])
        connection = stack.enter_context(connect()) if args.load else None
        cursor = stack.enter_context(connection.cursor()) if connection else None
        for year in sorted(set(args.years)):
            path = INPUT / f"road_segment_risk_{year}.csv"
            if not path.is_file():
                (path,) = INPUT.glob(f"*_{year}.csv")
            try:
                result = process_year(path, year, cursor, report)
                if connection:
                    connection.commit()
            except Exception:
                if connection:
                    connection.rollback()
                raise
            print(f"{year}: 정상 {result.pop('정상', 0):,}행, 제외 {sum(result.values()):,}행", flush=True)
            for reason, count in result.items():
                print(f"  {reason}: {count:,}", flush=True)


if __name__ == "__main__":
    main()
