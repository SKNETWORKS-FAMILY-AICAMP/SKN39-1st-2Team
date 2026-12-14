"""Export public Danawa Auto used-car listings to a CSV."""
# 브라우저 스냅샷 변환·지정 페이지 수집·전체 목록 이어받기 지원

import argparse
import csv
from datetime import date, datetime
import json
import math
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import time
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit

from bs4 import BeautifulSoup

from crawl_vehicles import PageCache, ROOT, SEOUL, clean, write_csv

HOST = "auto.danawa.com"
SOURCE = f"https://{HOST}/usedcar/list?Tab=list"
ROWS = 'ul[aria-label="중고차 검색 결과"] > li'
DETAILS = 'a[href^="/usedcar/loading-bridge?"]'
EMPTY_MESSAGE = "매물 검색결과가 없습니다."
MIN_DELAY = 10.0
DEFAULT_PAGES = 20
PAGE_SIZE = 30
FULL_SCOPE = "전체 검색 등록일순"
# 공식 제원과 비교할 수 있도록 제조사명 통일 및 다나와 원래 표기 보존
BRANDS = {
    "KG모빌리티(쌍용)": "쌍용(KGM)",
    "KG모빌리티": "쌍용(KGM)",
    "KGM": "쌍용(KGM)",
    "쉐보레(GM대우)": "쉐보레",
    "쉐보레(대우)": "쉐보레",
    "르노(삼성)": "르노",
    "르노코리아(삼성)": "르노",
    "르노코리아": "르노",
}
COLS = (
    "매물 ID", "제조사", "다나와 표기 브랜드", "모델", "트림", "매물 표시명",
    "연식", "주행거리(km)", "표시가격(원)", "표시가격 원문", "연료", "변속기",
    "색상", "지역", "매매단지", "등록일", "매물 상세 URL", "목록 URL",
    "수집 구간", "수집 방법", "수집일시(KST)",
)


def listing_url(source, page):
    # 다나와 목록 주소 검증과 기존 검색 조건을 보존한 페이지 번호 지정
    url = urlsplit(source)
    if url.scheme != "https" or url.netloc != HOST or url.path != "/usedcar/list":
        raise ValueError(f"Expected an official Danawa listing URL: {source}")
    query = parse_qs(url.query)
    return url._replace(query=urlencode({**query, "Page": [page]}, doseq=True), fragment="").geturl()


def parsed_amount(value, pattern, factor=1):
    # 원본 전체가 예상 형식과 일치할 때만 숫자 변환 · 세 자리 연식은 공란 처리
    match = re.fullmatch(pattern, value)
    return int(match[1].replace(",", "")) * factor if match else ""


def normalise(raw, source, page, scope, method, collected):
    # CSV 컬럼 순서 적용과 주행거리 km·가격 원 단위 변환
    href, label, title, fuel, transmission, color, year, mileage, price, complex_name, area, listed = map(clean, raw)
    url = urlsplit(urljoin(source, href))
    if url.scheme != "https" or url.netloc != HOST or url.path != "/usedcar/loading-bridge":
        raise ValueError(f"Unexpected detail URL on page {page}: {href}")
    params = parse_qs(url.query)
    # 제휴사 코드와 매물 번호를 조합한 고유 ID 생성
    company = params.get("sCompany", [""])[0]
    number = params.get("sDemoNo", [""])[0]
    if not company or not number or not label or not title:
        raise ValueError(f"Listing ID or model is missing on page {page}")
    brand, _, model = label.partition(" ")
    trim = title.removeprefix(label).strip() if title.startswith(label + " ") else ""
    date_match = re.fullmatch(r"(\d{4})\s*\.\s*(\d{1,2})\s*\.\s*(\d{1,2})\s*\.?", listed)
    listed_date = date(*map(int, date_match.groups())).isoformat() if date_match else ""
    return (
        f"{company}:{number}", BRANDS.get(brand, brand), brand, model, trim, title, parsed_amount(year, r"(\d{4})"),
        parsed_amount(mileage, r"([\d,]+)\s*km"), parsed_amount(price, r"([\d,]+)\s*만\s*원", 10_000),
        price, fuel, transmission, color, area, "" if complex_name == "N" else complex_name, listed_date,
        url.geturl(), listing_url(source, page), scope, method, collected,
    )


def raw_rows(html):
    soup = BeautifulSoup(html, "html.parser")
    for card in soup.select(ROWS):
        # 매물 행에서 차량 기본 정보 및 제휴사 연결 주소 추출
        fields = card.find_all("div", recursive=False)
        if len(fields) != 5:
            continue
        car, year, mileage, price, dealer = fields
        links = car.select(DETAILS)
        if len(links) < 2:
            continue
        thumbnail, listing = links[:2]
        image = thumbnail.find("img")
        tags = listing.parent.find_next_sibling()
        # 차량 요약 첫 세 칸의 연료·변속기·색상 순서 적용
        features = [clean(v.get_text(" ", strip=True)) for v in tags.find_all("span", recursive=False)[:3]] if tags else []
        complex_image = dealer.find("img")
        location = [clean(v.get_text(" ", strip=True)) for v in dealer.find_all("span")]
        read = lambda element: clean(element.get_text("", strip=True))
        yield [
            listing["href"], image.get("alt", "") if image else "", read(listing),
            *(features + [""] * 3)[:3], read(year), read(mileage), read(price),
            complex_image.get("alt", "") if complex_image else "", *(location + [""] * 2)[:2],
        ]


def collect_live(page_limit, delay):
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait

    # 지정 페이지 수집에 공용 PageCache의 브라우저 및 대기 로직 재사용
    pages = []
    with TemporaryDirectory(prefix="danawa-used-") as folder:
        browser = PageCache(Path(folder), delay)
        try:
            driver = browser.browser()
            previous = None
            for page in range(1, page_limit + 1):
                browser.wait()
                try:
                    driver.get(listing_url(SOURCE, page))
                    if re.search(r"access denied|forbidden|too many requests|captcha", driver.title, re.I):
                        raise RuntimeError("다나와에서 브라우저 자동화 요청을 제한했습니다.")
                    WebDriverWait(driver, 13).until(lambda d: d.find_elements(By.CSS_SELECTOR, ROWS))
                    if urlsplit(driver.current_url).hostname != HOST:
                        raise RuntimeError("다나와 목록이 아닌 페이지로 이동했습니다.")
                    rows = list(raw_rows(driver.page_source))
                    # 첫 링크의 직전 페이지 결과 대조를 통한 중복 확인
                    if not rows or rows[0][0] == previous:
                        raise RuntimeError(f"{page}페이지에서 새 매물 목록을 확인하지 못했습니다.")
                    previous = rows[0][0]
                    pages.append((page, rows))
                    print(f"{page}페이지 · {len(rows)}건", flush=True)
                    if len(rows) < 30:
                        break
                finally:
                    browser.finish_visit()
        finally:
            browser.close()
    return {"source": SOURCE, "pages": pages, "method": "Selenium + BeautifulSoup", "collectedAt": datetime.now(SEOUL).isoformat()}


def export(captures, out):
    # 전체·브랜드 검색 스냅샷 병합 시 제휴사와 매물 번호가 같은 첫 행 보존
    rows = {}
    for snapshot in captures:
        source = snapshot["source"]
        timestamp = datetime.fromisoformat(snapshot["collectedAt"].replace("Z", "+00:00"))
        if timestamp.tzinfo is None:
            collected = timestamp.date().isoformat()
        else:
            collected = timestamp.astimezone(SEOUL).isoformat(timespec="seconds")
        scope = snapshot.get("scope", FULL_SCOPE)
        for page, page_rows in snapshot["pages"]:
            for raw in page_rows:
                row = normalise(raw, source, page, scope, snapshot["method"], collected)
                rows.setdefault(row[0], row)
    if not rows:
        raise ValueError("저장할 중고차 매물이 없습니다.")
    write_csv(out, COLS, rows.values())
    return len(rows)


def saved_pages(out, checkpoint):
    # 기존 체크포인트 우선 사용과 미존재 시 CSV에서 페이지 복원
    if checkpoint.exists():
        state = json.loads(checkpoint.read_text(encoding="utf-8"))
        return {int(page): rows for page, rows in state.items()}
    pages = {}
    if out.exists():
        with out.open(encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                # 전체 검색에서 등록일순으로 수집한 행만 진행 내역으로 사용
                if row.get("수집 구간") != FULL_SCOPE:
                    continue
                url = urlsplit(row["목록 URL"])
                params = parse_qs(url.query)
                if url.hostname == HOST and url.path == "/usedcar/list" and set(params) == {"Tab", "Page"}:
                    page = int(params["Page"][0])
                    pages.setdefault(page, []).append([row[field] for field in COLS])
    return pages


def save_checkpoint(path, pages):
    # 페이지 확인 후 진행 파일 전체 갱신으로 이어받기 지원
    draft = path.with_suffix(".part")
    draft.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
    draft.replace(path)


def collect_complete(out, delay):
    from selenium import webdriver
    from selenium.common.exceptions import TimeoutException
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait

    checkpoint = out.with_name("." + out.stem + "-progress.json")
    saved = saved_pages(out, checkpoint)
    # 전체 목록 수집용 Chrome 창 설정
    options = webdriver.ChromeOptions()
    options.page_load_strategy = "eager"
    options.add_experimental_option("prefs", {"profile.managed_default_content_settings.images": 2})
    out.parent.mkdir(parents=True, exist_ok=True)

    with webdriver.Chrome(options=options) as driver:
        driver.set_page_load_timeout(24)
        last_visit = 0.0

        def visit(page):
            nonlocal last_visit
            for attempt in range(2):
                # 이전 탐색 시작 시점 기준 요청 간격 적용 · 타임아웃 재시도 포함
                time.sleep(max(0, delay + 0.15 - (time.monotonic() - last_visit)))
                last_visit = time.monotonic()
                try:
                    driver.get(listing_url(SOURCE, page))

                    def ready(browser):
                        # 접근 제한 시 중단 · 요청 페이지 결과 또는 빈 결과 확인 대기
                        if re.search(r"access denied|forbidden|too many requests|captcha", browser.title, re.I):
                            raise RuntimeError(f"다나와 접근 제한 · {page}페이지")
                        if urlsplit(browser.current_url).hostname != HOST:
                            raise RuntimeError(f"다나와 목록이 아닌 페이지 · {page}페이지")
                        selected = browser.find_elements(By.CSS_SELECTOR, 'a[aria-current="page"]')
                        if page > 1 and not selected and EMPTY_MESSAGE in browser.find_element(By.TAG_NAME, "body").text:
                            return True
                        return browser.find_elements(By.CSS_SELECTOR, ROWS) and (
                            not selected and page == 1 or selected and selected[0].text.strip() == str(page)
                        )

                    WebDriverWait(driver, 18).until(ready)
                    html = driver.page_source
                    total = re.search(r"([\d,]+)\s*대의\s*모델이\s*검색되었습니다", BeautifulSoup(html, "html.parser").get_text(" ", strip=True))
                    if not total:
                        raise RuntimeError(f"전체 매물 수가 표시되지 않았습니다 · {page}페이지")
                    timestamp = datetime.now(SEOUL).isoformat(timespec="seconds")
                    rows = [
                        normalise(raw, SOURCE, page, FULL_SCOPE, "Chrome + Selenium + BeautifulSoup", timestamp)
                        for raw in raw_rows(html)
                    ]
                    # 빈 결과가 표시된 뒤쪽 페이지를 확인 완료로 처리
                    if not rows and page > 1 and EMPTY_MESSAGE in BeautifulSoup(html, "html.parser").get_text(" ", strip=True):
                        return None, []
                    if not rows:
                        raise RuntimeError(f"매물을 읽지 못했습니다 · {page}페이지")
                    return int(total[1].replace(",", "")), rows
                except TimeoutException as error:
                    if attempt:
                        raise RuntimeError(f"다나와 {page}페이지 응답 시간이 초과됐습니다.") from error
                    print(f"{page}페이지 지연 · 10초 간격으로 한 번 재시도", flush=True)

        def ids(rows):
            return [row[0] for row in rows]

        total, first = visit(1)
        last = math.ceil(total / PAGE_SIZE)
        # 등록일순 목록의 페이지 경계 확인을 위한 첫 페이지·저장 구간 끝의 ID 순서 대조
        boundary = next((n - 1 for n in range(1, last + 1) if not saved.get(n)), last)
        if boundary and ids(saved[1]) == ids(first):
            if boundary > 1:
                count, end = visit(boundary)
                if count != total or ids(saved[boundary]) != ids(end):
                    boundary = 0
        else:
            boundary = 0
        pages = {page: saved[page] for page in range(1, boundary + 1)}
        pages[1] = first
        save_checkpoint(checkpoint, pages)
        print(f"총 {total:,}건 · {last}페이지 · 이어서 {max(2, boundary + 1)}페이지부터", flush=True)

        for page in range(max(2, boundary + 1), last + 1):
            count, batch = visit(page)
            if batch and count != total:
                raise RuntimeError(f"수집 중 전체 매물 수가 {total:,}건에서 {count:,}건으로 바뀌었습니다. 체크포인트에서 다시 시작할 수 있습니다.")
            # 예상 건수와 달라도 마지막 페이지까지 확인 후 실제 수집 행 기록
            expected = min(PAGE_SIZE, total - (page - 1) * PAGE_SIZE)
            if len(batch) != expected:
                print(f"{page}페이지 표시 매물 {len(batch)}건 · 페이지당 예상 {expected}건", flush=True)
            pages[page] = batch
            save_checkpoint(checkpoint, pages)
            print(f"{page}/{last}페이지 · 누적 {sum(map(len, pages.values())):,}/{total:,}건", flush=True)

        # 수집 시작과 완료 시점의 최신 매물 목록 및 전체 건수 비교
        count, latest = visit(1) if last > 1 else (total, first)
        if count != total or ids(latest) != ids(first):
            raise RuntimeError("수집 중 최신 매물 목록이 변경되었습니다. 전체 범위를 다시 대조해야 합니다.")

    rows = [row for page in sorted(pages) for row in pages[page]]
    # 전체 수집에서 페이지 경계 이상을 확인하기 위한 중복 검사 및 저장 중단
    unique = len({row[0] for row in rows})
    if unique != len(rows):
        raise RuntimeError(f"{len(rows):,}행 중 고유 매물 {unique:,}건을 읽었습니다. 중복 페이지를 대조해야 합니다.")
    if len(rows) != total:
        print(f"사이트 표기 {total:,}건 · 전체 {last}페이지에서 실제 표시된 매물 {unique:,}건", flush=True)
    # 검증을 마친 CSV 저장 후에만 진행 파일 삭제
    write_csv(out, COLS, rows)
    checkpoint.unlink()
    return unique


# 옵션에 따른 스냅샷 변환·지정 페이지 수집·전체 수집 실행
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=int, default=DEFAULT_PAGES)
    parser.add_argument("--delay", type=float, default=MIN_DELAY)
    parser.add_argument("--capture", type=Path, action="append", help="Convert a saved browser snapshot. May be repeated.")
    parser.add_argument("--complete", action="store_true", help="Use visible Chrome to collect the entire list, resuming verified pages.")
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "danawa_used_cars.csv")
    args = parser.parse_args()
    if args.pages < 1 or not math.isfinite(args.delay) or args.delay < MIN_DELAY:
        parser.error("--pages must be positive and --delay must be at least 10 seconds.")
    if args.complete and args.capture:
        parser.error("--complete and --capture cannot be combined.")
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        if args.complete:
            print(f"{collect_complete(args.out, args.delay):,}개 전체 매물 저장 · {args.out}")
            return
        if args.capture:
            captures = [json.loads(path.read_text(encoding="utf-8-sig")) for path in args.capture]
        else:
            captures = [collect_live(args.pages, args.delay)]
        print(f"{export(captures, args.out):,}개 매물 저장 · {args.out}")
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
