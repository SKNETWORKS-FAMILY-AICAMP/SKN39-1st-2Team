"""Cache and read manufacturer PDFs referenced by the vehicle collection."""
# 공식 카탈로그 URL 확인과 제원 후보 페이지의 JSON 저장

import argparse
from hashlib import sha256
import json
import logging
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from pypdf import PdfReader

from vehicle_extract import clean

logging.getLogger("pypdf").setLevel(logging.ERROR)

HYUNDAI_CATALOG = "https://www.hyundai.com/kr/ko/e/vehicles/catalog-price-download"


def hyundai_catalog(directory, delay):
    # 현대 카탈로그의 다운로드 주소 확인을 위한 Selenium 버튼 클릭
    from selenium.common.exceptions import ElementClickInterceptedException
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait

    from crawl_vehicles import PageCache

    index = directory / "hyundai-links.json"
    # 다시 실행할 때 중복 확인을 생략하도록 기존 카탈로그 주소 보존
    found = json.loads(index.read_text(encoding="utf-8")) if index.exists() else {}
    pages = PageCache(directory, delay, refresh=True)
    try:
        pages.get(HYUNDAI_CATALOG)
        driver = pages.browser()
        origin = driver.current_window_handle
        catalog_buttons = driver.find_elements(By.CSS_SELECTOR, 'table button[data-link-name="카달로그 다운로드"]')
        for button in catalog_buttons:
            row = button.find_element(By.XPATH, "ancestor::tr")
            name = clean(row.find_element(By.XPATH, "./*[1]").text)
            if not name or name in found:
                continue
            try:
                pages.wait()
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
                try:
                    button.click()
                except ElementClickInterceptedException:
                    # 고정 메뉴가 버튼을 가리는 경우 같은 버튼의 클릭 이벤트 실행
                    driver.execute_script("arguments[0].click();", button)
                # 새 탭의 HTTPS PDF 주소 확인 대기
                handle = WebDriverWait(driver, 8).until(
                    lambda d: next((h for h in d.window_handles if h != origin), None)
                )
                driver.switch_to.window(handle)
                target = WebDriverWait(driver, 8).until(
                    lambda d: d.current_url if d.current_url.startswith("https://") else ""
                )
                found[name] = target
                index.write_text(json.dumps(found, ensure_ascii=False), encoding="utf-8")
                print("현대 카탈로그", name, target, flush=True)
            except Exception as error:
                print("현대 카탈로그", name, type(error).__name__, str(error).splitlines()[0], flush=True)
            finally:
                # 다운로드 탭 종료 및 목록 탭 복귀 후 다음 요청 간격 적용
                for handle in driver.window_handles:
                    if handle != origin:
                        driver.switch_to.window(handle)
                        driver.close()
                driver.switch_to.window(origin)
                pages.finish_visit()
    finally:
        pages.close()
    return [["현대", model, url] for model, url in found.items() if ".pdf" in url.lower()]


def document_url(url):
    # PDF 경로의 공백·한글 인코딩과 URL 앵커 제거
    split = urlsplit(url)
    return urlunsplit((split.scheme, split.netloc, quote(split.path, safe="/%"), split.query, ""))


def page_texts(path):
    # 제원표 열 배치를 보존하는 레이아웃 모드의 페이지별 텍스트 추출
    pdftotext = shutil.which("pdftotext")
    if pdftotext:
        output = subprocess.run(
            [pdftotext, "-layout", "-enc", "UTF-8", str(path), "-"],
            check=True, capture_output=True, timeout=90,
        ).stdout.decode("utf-8", errors="replace")
        pages = output.split("\f")
        return pages[:-1] if not pages[-1].strip() else pages
    return [page.extract_text(extraction_mode="layout") or "" for page in PdfReader(path).pages]


def download(directory, docs, delay, offline, reparse=False):
    blocked = set()
    for brand, model, url, *edition in docs:
        url = document_url(url)
        key = sha256(url.encode()).hexdigest()[:24]
        # 재파싱을 위한 원본 PDF와 추출 JSON의 별도 보관
        pdf_path = directory / (key + ".pdf")
        record_path = directory / (key + ".json")
        if record_path.exists() and not reparse:
            continue
        host = urlsplit(url).hostname
        try:
            if not pdf_path.exists():
                if offline or host in blocked:
                    continue
                # 요청 간격을 둔 PDF 다운로드 및 응답 크기·파일 서명 검증
                time.sleep(delay + random.uniform(0, 1))
                request = Request(url, headers={"User-Agent": "Vehicle specification research (single-request collector)"})
                with urlopen(request, timeout=28) as response:
                    raw = response.read(48 * 1024 * 1024 + 1)
                if not raw.startswith(b"%PDF") or len(raw) > 48 * 1024 * 1024:
                    raise ValueError("PDF unavailable or over 48 MiB")
                pdf_path.write_bytes(raw)
            pages = page_texts(pdf_path)
            found = {}
            for number, body in enumerate(pages, start=1):
                # 제원 후보 페이지만 보관하고 페이지 번호를 CSV 출처 앵커로 사용
                compact = re.sub(r"\s+", "", body)
                matches = sum(term in compact for term in ("전장", "전폭", "전고", "축거", "축간거리", "배기량", "최고출력", "공차중량", "최대토크", "복합연비"))
                if matches >= 2 or re.search(r"Overall Length|Wheelbase|엔진배기량", body, re.I):
                    found[number] = body
            record = {"brand": brand, "model": model, "url": url, "edition": "".join(edition), "pages": found}
            record_path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
            print(brand, model, len(pages), list(found), flush=True)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            # 403 또는 429를 반환한 호스트의 추가 다운로드 중단
            if isinstance(error, HTTPError) and error.code in (403, 429):
                blocked.add(host)
            print(brand, model, str(error), flush=True)


# 수동 목록·현대 카탈로그 링크 병합과 문서 추출 실행
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, default=Path(__file__).with_suffix(".json"))
    parser.add_argument("--delay", default=3.5, type=float)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--hyundai-catalog", action="store_true")
    parser.add_argument("--reparse", action="store_true")
    args = parser.parse_args()
    if args.delay < 3:
        parser.error("--delay must be at least 3 seconds")
    sys.stdout.reconfigure(encoding="utf-8")
    args.cache.mkdir(parents=True, exist_ok=True)
    docs = (
        hyundai_catalog(args.cache, args.delay) if args.hyundai_catalog
        else json.loads(args.manifest.read_text(encoding="utf-8"))
    )
    download(args.cache, docs, args.delay, args.offline, args.reparse)


if __name__ == "__main__":
    main()
