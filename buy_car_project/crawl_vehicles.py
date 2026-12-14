"""Collect publicly listed Korean-market vehicle specifications."""
# 수집 설정 기반 모델 URL 확인 및 웹·공식 PDF 제원의 CSV 통합

import argparse
from collections import defaultdict
import csv
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import sys
from threading import Lock
import time
from urllib.parse import urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup

from vehicle_extract import extract, pdf_facts


ROOT = Path(__file__).resolve().parent
SEOUL = timezone(timedelta(hours=9))
REQUEST_LOCK = Lock()
NEXT_NAVIGATION = 0


def clean(value):
    return re.sub(r"\s+", " ", value or "").strip()


def page_url(base, href):
    # 공식 모델 링크의 절대 HTTPS 주소 통일 및 쿼리·앵커 제거
    url = urlsplit(urljoin(base, href))
    if url.scheme == "https" and url.netloc:
        return urlunsplit((url.scheme, url.netloc, url.path, "", ""))
    return ""


def wait_for_navigation():
    # 제조사 병렬 수집 시 프로세스 전체 탐색 시작 간격 최소 2초 유지
    global NEXT_NAVIGATION
    with REQUEST_LOCK:
        time.sleep(max(0, NEXT_NAVIGATION - time.monotonic()))
        NEXT_NAVIGATION = time.monotonic() + 2


class PageCache:
    # 요청 URL별 HTML 스냅샷과 브라우저 대기 시간 관리
    def __init__(self, directory, delay, offline=False, refresh=False):
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)
        self.delay = delay
        self.offline = offline
        self.refresh = refresh
        self.driver = None
        self.next_visit = 0
        self.paused_hosts = set()

    def close(self):
        if self.driver:
            self.driver.quit()

    def browser(self):
        # 실제 브라우저 탐색이 필요한 시점에만 Chrome 실행
        if self.driver is None:
            from selenium import webdriver

            # 이미지 로딩 제한과 DOM 준비 시 페이지 소스 사용
            options = webdriver.ChromeOptions()
            options.add_argument("--headless=new")
            options.add_argument("--window-size=1440,1000")
            options.add_experimental_option(
                "prefs", {"profile.managed_default_content_settings.images": 2}
            )
            options.page_load_strategy = "eager"
            self.driver = webdriver.Chrome(options=options)
            self.driver.set_page_load_timeout(23)
        return self.driver

    def wait(self):
        # 브라우저별 경과 시간과 프로세스 공통 탐색 간격 적용
        time.sleep(max(0, self.next_visit - time.monotonic()))
        wait_for_navigation()

    def finish_visit(self):
        # 요청 집중 완화를 위한 0~1초 추가 대기
        self.next_visit = time.monotonic() + self.delay + random.uniform(0, 1)

    def cache_path(self, url):
        return self.directory / (sha256(url.encode()).hexdigest()[:24] + ".json")

    def snapshot(self, url):
        # 요청 주소로 캐시 조회 · 리디렉션 후 주소를 실제 출처로 보존
        page = {
            "url": self.driver.current_url,
            "requested_url": url,
            "title": self.driver.title,
            "html": self.driver.page_source,
            "collected": datetime.now(SEOUL).date().isoformat(),
        }
        # 차단 화면 확인 시 캐시 저장 생략 및 해당 호스트 요청 중단
        if re.search(r"^(?:access denied|request blocked|just a moment|too many requests|forbidden|403|429)", page["title"], re.I):
            self.paused_hosts.add(urlsplit(url).hostname)
            raise RuntimeError(f"Access restriction: {page['title']}")
        cache = self.cache_path(url)
        # 임시 JSON 작성 완료 후 캐시 파일 교체
        staged = cache.with_suffix(".part")
        staged.write_text(json.dumps(page, ensure_ascii=False), encoding="utf-8")
        staged.replace(cache)
        return page

    def get(self, url):
        cache = self.cache_path(url)
        if cache.exists() and (self.offline or not self.refresh):
            return json.loads(cache.read_text(encoding="utf-8"))
        if self.offline:
            raise FileNotFoundError(f"Page missing from cache: {url}")
        host = urlsplit(url).hostname
        if host in self.paused_hosts:
            raise RuntimeError(f"Access restriction previously detected: {host}")
        driver = self.browser()
        self.wait()
        try:
            driver.get(url)
            # 초기 DOM 로드 이후 동적 데이터 반영 대기
            time.sleep(1.6)
            return self.snapshot(url)
        finally:
            # 탐색 실패 시에도 다음 요청 간격 적용
            self.finish_visit()


def links_in(page, same_brand=True):
    soup = BeautifulSoup(page["html"], "html.parser")
    domain = urlsplit(page["url"]).hostname.removeprefix("www.")
    for link in soup.select("a[href]"):
        target = page_url(page["url"], link["href"])
        if target and (not same_brand or urlsplit(target).hostname.removeprefix("www.") == domain):
            text = clean(link.get_text(" ", strip=True) or link.get("aria-label"))
            if not text:
                image = link.find("img", alt=True)
                text = clean(image["alt"]) if image else ""
            yield target.rstrip("/"), text


def discover(source, page):
    # 제조사별 링크 패턴 적용 및 현대·기아 모델 링크의 제원 주소 변환
    model_path = re.compile(source["model_path"], re.I)
    models = {}
    for url, label in links_in(page):
        if not model_path.search(urlsplit(url).path):
            continue
        brand = source["brand"]
        if brand == "현대":
            if not url.endswith("/intro"):
                continue
            url = url.removesuffix("/intro") + "/spec"
        elif brand == "기아":
            if "자세히 보기" not in label and not url.endswith("/features"):
                continue
            url = re.sub(r"/(?:features|specification|price)$", "", url) + "/specification/"
            label = label.removesuffix("자세히 보기").strip()
        if url not in models or models[url] in ("", "더 알아보기", "자세히 보기"):
            models[url] = label
    return models


# 제조사별 공식 라인업과 확인 가능한 모델 링크 점검
def run_inventory(sources, pages):
    for source in sources:
        brand = source["brand"]
        try:
            page = pages.get(source["lineup"])
            links = discover(source, page)
            print(brand, page["url"], len(links), list(links.items())[:8], flush=True)
        except Exception as error:
            print(brand, type(error).__name__, str(error), flush=True)


def collect_targets(sources, pages):
    # 설정 모델과 공식 라인업에서 발견한 모델을 URL 기준으로 병합
    queues = []
    for source in sources:
        models = dict(source.get("targets", {}))
        for lineup in [source["lineup"], *source.get("extra_lineups", [])]:
            try:
                models.update(discover(source, pages.get(lineup)))
            except Exception as error:
                print(source["brand"], lineup, str(error), flush=True)
        if source["brand"] == "쌍용(KGM)":
            models.update(kgm_model_links(source["lineup"], pages))
        queues.append([(source["brand"], url, label) for url, label in models.items()])
        print(source["brand"], "models", len(models), flush=True)
    return queues


def kgm_model_links(lineup, pages):
    # KGM 모델 링크 클릭 후 분리된 캐시에 상세 주소 저장
    index = pages.directory / "kgm-model-links.json"
    models = json.loads(index.read_text(encoding="utf-8")) if index.exists() else {}
    if pages.offline:
        return models

    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait

    driver = pages.browser()
    listing = BeautifulSoup(pages.get(lineup)["html"], "html.parser")
    names = list(dict.fromkeys(a.get_text(" ", strip=True) for a in listing.select(".plp__item-info .name a")))
    for name in names:
        if name in models.values() and not pages.refresh:
            continue
        try:
            # 상세 화면 조회 후 목록으로 복귀해 갱신된 DOM에서 버튼 탐색
            if driver.current_url != lineup:
                pages.wait()
                try:
                    driver.get(lineup)
                finally:
                    pages.finish_visit()
            links = WebDriverWait(driver, 12).until(
                lambda d: d.find_elements(By.CSS_SELECTOR, ".plp__item-info .name a")
            )
            link = next(x for x in links if clean(x.get_attribute("textContent")) == clean(name))
            pages.wait()
            try:
                link.click()
                # 상세 주소 이동 후 제원표 표시 대기
                WebDriverWait(driver, 12).until(lambda d: "/show-room/" in d.current_url)
                WebDriverWait(driver, 12).until(lambda d: d.find_elements(By.CSS_SELECTOR, "table"))
                url = driver.current_url
                pages.snapshot(url)
            finally:
                pages.finish_visit()
            models[url] = name
            index.write_text(json.dumps(models, ensure_ascii=False), encoding="utf-8")
            print("쌍용(KGM)", name, url, flush=True)
        except Exception as error:
            print("쌍용(KGM)", name, str(error).splitlines()[0], flush=True)
    return models


def fetch_models(sources, pages, limit, workers):
    queues = collect_targets(sources, pages)
    from itertools import zip_longest
    from concurrent.futures import ThreadPoolExecutor

    def fetch(queue, browser):
        for brand, url, label in queue:
            try:
                page = browser.get(url)
                print(brand, page["title"], url, flush=True)
            except Exception as error:
                print(brand, url, str(error), flush=True)

    if workers > 1:
        # 제조사 워커별 드라이버 분리 및 전체 탐색 간격 공유
        def fetch_brand(queue):
            browser = PageCache(pages.directory, pages.delay, pages.offline, pages.refresh)
            try:
                fetch(queue[:limit], browser)
            finally:
                browser.close()

        with ThreadPoolExecutor(max_workers=workers) as executor:
            list(executor.map(fetch_brand, queues))
        return
    # 단일 브라우저에서 제조사별 큐 교차 처리
    for group in zip_longest(*(q[:limit] for q in queues)):
        fetch(filter(None, group), pages)


def csv_cell(value):
    # 스프레드시트 수식으로 해석될 수 있는 문자열의 텍스트 저장
    value = str(value)
    if value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def write_csv(path, fields, rows):
    # Excel 호환 UTF-8 BOM CSV 작성 완료 후 결과 파일 교체
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(".part")
    with pending.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(fields)
        writer.writerows(map(csv_cell, row) for row in rows)
    pending.replace(path)


# 웹·검증 자료·PDF 제원의 병합과 CSV 출력
def export(sources, pages, documents, out, date, limit=None):
    brands = {source["brand"]: i for i, source in enumerate(sources)}
    facts = {}
    coverage = defaultdict(set)
    page_method = "Selenium + BeautifulSoup"

    def add(brand, model, variant, section, item, value, url, method, collected=date):
        # 동일 트림·항목·값의 중복 제원에 대해 최초 확인 출처 보존
        key = (brand, model, variant, section, item, clean(str(value)))
        if key[-1]:
            facts.setdefault(key, (url, method, collected))
            coverage[brand, model].add(url)

    for queue in collect_targets(sources, pages):
        for brand, url, label in queue[:limit]:
            try:
                page = pages.get(url)
                model, specs = extract(brand, label, page)
            except Exception as error:
                # 수집에 실패한 모델도 수집 현황 CSV에 공식 링크 기록
                model = label or urlsplit(url).path.strip("/")
                coverage[brand, model].add(url)
                print("미수집", brand, url, type(error).__name__, str(error)[:130], flush=True)
                continue
            coverage[brand, model].add(page["url"])
            for fact in specs:
                add(brand, model, fact.variant, fact.section, fact.item, fact.value, page["url"],
                    page_method, page.get("collected", date))
    # 수동 검증 자료와 PDF 제원의 웹 자료 형식 통합
    for item in json.loads((ROOT / "vehicle_verified.json").read_text(encoding="utf-8")):
        if item["brand"] in brands:
            for label, value in item["values"].items():
                add(item["brand"], item["model"], item["variant"], item["section"], label, value,
                    item["url"], item["method"], item.get("collected", "2026-12-10"))
    for path in sorted(documents.glob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        if document.get("brand") not in brands or "pages" not in document:
            continue
        model = clean(re.sub(r"\bnline 포함\b", "", document["model"], flags=re.I))
        for number, fact in pdf_facts(document):
            add(document["brand"], model, fact.variant, fact.section, fact.item, fact.value,
                f"{document['url']}#page={number}", "공식 PDF 텍스트 추출")
    # 제조사·모델별 제원 행과 모델 정보 행 수 집계
    counts = defaultdict(lambda: [0, 0])
    for brand, model, variant, section, item, value in facts:
        counts[brand, model][int(section == "모델 정보")] += 1
    for source in sources:
        brand = source["brand"]
        if not any(key[0] == brand for key in coverage):
            coverage[brand, "(모델 목록 미확인)"].add(source["lineup"])
    order = lambda x: (brands[x[0]], *x[1:])
    write_csv(
        out / "vehicle_specs.csv",
        ("제조사", "모델", "트림·조건", "구분", "항목", "값", "공식 출처 URL", "수집 방법", "수집일"),
        [(*key, *facts[key]) for key in sorted(facts, key=order)],
    )
    write_csv(
        out / "vehicle_coverage.csv",
        ("제조사", "모델", "수집 상태", "제원 행", "모델 정보 행", "공식 출처 URL"),
        [(brand, model, "제원 수집" if spec else "모델 정보만 수집" if info else "제원 미확인",
          spec, info, " | ".join(sorted(coverage[brand, model])))
         for brand, model in sorted(coverage, key=order)
         for spec, info in [counts[brand, model]]],
    )
    print(f"{len(facts)} records across {sum(c[0] > 0 for c in counts.values())} model labels", flush=True)


# 수집 옵션 검증과 목록 확인·다운로드·CSV 생성 분기
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / ".vehicle-cache")
    parser.add_argument("--delay", type=float, default=3.5, help="Seconds between page loads, minimum 3")
    parser.add_argument("--brand", action="append", help="Limit to the given brand, may be repeated")
    parser.add_argument("--offline", action="store_true", help="Use saved HTML only")
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--pdf-cache", type=Path, default=ROOT / ".vehicle-pdfs")
    parser.add_argument("--out", type=Path, default=ROOT / "data")
    parser.add_argument("--date", default=datetime.now(SEOUL).date().isoformat())
    parser.add_argument("--inventory", action="store_true")
    parser.add_argument("--fetch-only", action="store_true")
    parser.add_argument("--limit", type=int, help="Maximum model pages per brand")
    parser.add_argument("--workers", type=int, choices=(1, 2, 3), default=1, help="Combine independent manufacturers")
    options = parser.parse_args()
    if options.delay < 3:
        parser.error("--delay must be at least 3 seconds")
    if options.limit is not None and options.limit < 1:
        parser.error("--limit must be at least 1")
    sys.stdout.reconfigure(encoding="utf-8")
    sources = json.loads((ROOT / "vehicle_sources.json").read_text(encoding="utf-8"))
    if options.brand:
        sources = [source for source in sources if source["brand"] in options.brand]
        if not sources:
            parser.error("Unknown brand")
    pages = PageCache(options.cache, options.delay, options.offline, options.refresh)
    try:
        if options.fetch_only:
            fetch_models(sources, pages, options.limit, options.workers)
        elif options.inventory:
            run_inventory(sources, pages)
        else:
            if not options.offline:
                fetch_models(sources, pages, options.limit, options.workers)
            # CSV 생성 단계에서 저장된 디스크 캐시 사용
            cached = PageCache(options.cache, options.delay, offline=True)
            export(sources, cached, options.pdf_cache, options.out, options.date, options.limit)
    finally:
        pages.close()


if __name__ == "__main__":
    main()
