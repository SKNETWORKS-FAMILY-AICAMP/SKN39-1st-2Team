# 제조사별 웹 페이지와 카탈로그에서 차량 제원 추출
"""Parse model and specification blocks from official vehicle pages."""
from dataclasses import dataclass
import re

from bs4 import BeautifulSoup


def clean(value):
    return re.sub(r"\s+", " ", value or "").strip()


def text(node):
    return clean(node.get_text(" ", strip=True)) if node else ""


def first(node, selector):
    return text(node.select_one(selector))


# 트림·항목·값·구분을 담는 공통 제원 레코드
@dataclass(frozen=True)
class Fact:
    variant: str
    item: str
    value: str
    section: str = "제원"


# 치수·출력·배터리·효율 등 제원 항목의 후보 패턴
SPEC_LABEL = re.compile(
    r"^(?:전장|전폭|전고|축\s*(?:거|간\s*거리)|휠\s*베이스|윤거|공차\s*중량|"
    r"총\s*중량|전비|복합\s*연비|도심\s*연비|고속도로\s*연비|정부\s*공인\s*표준\s*[연전]비|"
    r"배기량|변속기|구동\s*방식|엔진(?:형식|\s*형태)?|승차\s*정원|승차\s*인원|"
    r"(?:합산\s*|시스템\s*|모터\s*)?최고\s*출력|출력|최대\s*출력|(?:모터\s*)?최대\s*토크|시스템\s*총\s*출력|연료\s*탱크\s*용량|"
    r"(?:고전압\s*)?배터리\s*(?:종류|용량)|(?:1\s*회\s*충전\s*)?(?:최대\s*)?주행\s*(?:가능\s*)?거리|"
    r"CO[₂2]\s*배출량|가속력|안전\s*최고\s*속도|최고\s*속도)(?:$|[\s(*:/（X×])",
    re.I,
)


def is_value(value):
    return value and value not in ("-", "–", "—", "해당 없음", "N/A", "﻿")


# 하나의 치수 표기를 전장·전폭·전고로 분리
def dimensions(item, value, variant):
    if not re.match(r"^전\s*장\s*[Xx×/]", item):
        return []
    parts = re.fullmatch(r"([\d,]+)(?:\s*mm)?\s*[x×/]\s*([\d,]+)(?:\s*mm)?\s*[x×/]\s*([\d,]+)(?:\s*mm)?", value, re.I)
    if parts is None:
        return []
    return [
        Fact(variant, label + " (mm)", number)
        for label, number in zip(("전장", "전폭", "전고"), parts.groups())
    ]


# 기아 제원 화면에서 트림별 제원과 정부 신고 효율 추출
def kia(soup):
    facts = []
    for node in soup.select(".cmp-container__inner"):
        if "type-row-3" in node.get("class", ()):
            continue
        variant = first(node, "h4, h5")
        for row in node.select(".row-item"):
            item = first(row, ".item_tit")
            value = first(row, ".item_inform")
            if item and is_value(value) and (SPEC_LABEL.search(item) or re.match(r"^(?:브레이크|서스펜션|타이어|최대 타이어|모터)", item)):
                if re.fullmatch(r"전[장폭고]|휠베이스|축거", item):
                    item += " (mm)"
                if item == "배기량":
                    item += " (cc)"
                facts.append(Fact(variant, item, value))
    for group in soup.select(".cmp-container__inner.type-row-3 .cmp-container__row-wrap"):
        rows = [
            (first(row, ".item_tit"), first(row, ".item_inform"))
            for row in group.select(".row-item")
        ]
        if len(rows) < 2 or not any(re.match(r"^(?:연비|전비|1회 충전 주행거리)\s*\(", item) for item, _ in rows[1:]):
            continue
        variant = clean(" ".join(rows[0]))
        if not variant:
            continue
        for item, value in rows[1:]:
            if re.match(r"^(?:연비|전비|1회 충전 주행거리)\s*\(", item):
                if "km/kWh" in item:
                    item = re.sub(r"^연비", "전비", item)
                for label, number in re.findall(r"(복합|도심|고속도로)\s*[:：]\s*([\d.,]+)", value):
                    facts.append(Fact(variant, f"{label} {item}", number, "정부 신고 연비·전비"))
            elif "|" in item and "|" in value:
                labels = [clean(part) for part in item.split("|")]
                values = [clean(part) for part in value.split("|")]
                if len(labels) != len(values):
                    continue
                for label, raw in zip(labels, values):
                    if is_value(raw):
                        number = re.sub(r"^[^:：]+[:：]\s*", "", raw)
                        facts.append(Fact(variant, label, number, "정부 신고 연비·전비"))
    return facts


def genesis(soup):
    facts = []
    for group in soup.select(".cp-spec__content-inner .print-wrap .type-spec"):
        for title in group.select(".el-title"):
            values = title.find_next_sibling(class_="el-content")
            if not values:
                continue
            for li in values.select(".el-text > li"):
                variant = first(li, ".blind")
                value = clean(" ".join(li.find_all(string=True, recursive=False)))
                if variant and is_value(value):
                    facts.append(Fact(variant, text(title), value))
    return facts


def term_lists(soup):
    facts = []
    for group in soup.select("dl"):
        label = group.find("dt")
        value = group.find("dd")
        category = text(label)
        if not SPEC_LABEL.search(category) or not is_value(text(value)):
            continue
        heading = group.find_previous(["h2", "h3", "h4"])
        variant = text(heading)
        if len(variant) > 45 or re.search("제원|Specifications|PERFORMANCE|퍼포먼스|익스테리어", variant, re.I):
            variant = ""
        split = dimensions(category, text(value), variant)
        facts.extend(split or [Fact(variant, category, text(value))])
    return facts


# 표 헤더와 제원 항목을 기준으로 제조사별 값 연결
def tables(soup, brand):
    facts = []
    candidates = soup.select(".cmp-technicaldata__table") if brand == "BMW" else soup.select("table")
    for table in candidates:
        rows = []
        for tr in table.select("tr"):
            cells = [text(cell) for cell in tr.find_all(["th", "td"], recursive=False)]
            if cells:
                rows.append(cells)
        if not rows or not any(SPEC_LABEL.search(row[0]) for row in rows if len(row) > 1):
            continue
        columns = max(len(row) for row in rows)
        headers = rows[0] if len(rows[0]) == columns and not SPEC_LABEL.search(rows[0][0]) else []
        model_heading = rows[0][0] if len(rows[0]) == 1 else ""
        for row in rows:
            if len(row) < 2 or not (SPEC_LABEL.search(row[0]) or brand == "BMW"):
                continue
            if len(row) != columns:
                continue
            for index, value in enumerate(row[1:], start=1):
                if is_value(value):
                    facts.append(Fact(headers[index] if headers else model_heading, row[0], value))
    return facts


def renault(soup):
    facts = []
    for node in soup.select(".AccordionCent__caracteristicsItem"):
        title = first(node, ".AccordionCent__caracteristicsTitle")
        value = first(node, ".AccordionCent__caracteristicsText")
        owner = node.find_parent(class_="AccordionCent__rightWrap")
        variant = first(owner, "h3, h4") if owner else ""
        if SPEC_LABEL.search(title) and is_value(value):
            facts.append(Fact(variant, title, value))
    return facts


def bmw_efficiency(soup):
    result = []
    pattern = re.compile(
        r"(?:^|\s)(복합\s*연비|도심\s*연비|고속도로\s*연비|복합\s*CO[₂2]\s*배출량|CO[₂2]\s*배출량)"
        r"\s*:?\s*([0-9.]+\s*(?:km/[lLℓ]|g/km))", re.I
    )
    for node in soup.select("p, li"):
        full = text(node)
        matches = list(pattern.finditer(full))
        if not matches or len(full) > 380:
            continue
        initial = full[:matches[0].start()].strip(" :")
        if not initial:
            previous = node.find_previous_sibling(["p", "strong", "b"])
            initial = text(previous)
        if not re.fullmatch(r"BMW\s[\w .+\-]+", initial, re.I):
            continue
        result.extend(Fact(initial, m[1], m[2], "정부 신고 연비") for m in matches)
    return result


# 제조사별 페이지 제목·주소·링크 문구를 활용한 모델명 결정
def model_name(brand, label, page, soup):
    path = page["url"].rstrip("/").split("/")
    if brand == "현대":
        return clean(re.split(r"\s+>\s+|\s+-\s+|\s+\|", page["title"])[0])
    if brand == "제네시스":
        model = path[-2] if path[-1] == "specs.html" else path[-1].removesuffix(".html")
        return model.upper().replace("-", " ").replace("ELECTRIFIED", "Electrified")
    if brand == "렉서스" or brand == "토요타":
        return path[-1].upper()
    if brand == "BMW":
        return clean(page["title"].split(":")[0].split("|")[0])
    if label and not re.fullmatch(r"자세히 보기|모델 정보|더 알아보기|스펙|모델 보기|(?:모델보기 ?)+", label):
        return label
    if brand == "기아":
        return clean(re.split(r"제원|\|", page["title"])[0].removeprefix("기아 "))
    if brand == "르노":
        return clean(page["title"].split(" - ")[0].split("|")[0])
    title = clean(first(soup, "main h1, h1"))
    return title if title and title not in ("HYUNDAI", "HONDA The Power of Dreams") else path[-1].removesuffix(".html")


# 제조사별 제원 파서 선택과 중복 결과 제거
def extract(brand, label, page):
    soup = BeautifulSoup(page["html"], "html.parser")
    model = model_name(brand, label, page, soup)
    if brand == "기아":
        facts = kia(soup)
    elif brand == "제네시스":
        facts = genesis(soup)
    elif brand == "르노":
        facts = renault(soup)
    else:
        facts = tables(soup, brand) + term_lists(soup)
    if brand == "BMW":
        facts += bmw_efficiency(soup)
    if brand in ("현대", "기아"):
        main = soup.select_one("#contents, main, #content") or soup
        for node in main.find_all(string=re.compile(r"^[\s\d,]+(?:만\s*)?원\s*(?:부터|~)\s*$")):
            value = clean(node)
            if value and node.parent.name not in ("script", "style"):
                facts.append(Fact("", "공식 사이트 시작가", value, "모델 정보"))
                break
    return model, list(dict.fromkeys(facts))


# 제조사와 PDF 페이지에 맞는 카탈로그 파서 선택
def pdf_facts(record):
    """Read reliably delimited parts of known catalogue layouts."""
    brand = record["brand"]
    for page, text_block in record["pages"].items():
        if brand == "현대":
            if record["url"].endswith("/the-new-avante-catalog.pdf"):
                continue
            yield from hyundai_pdf(page, text_block, record["model"])
        elif brand == "토요타" and page == "1":
            yield from toyota_pdf(page, text_block)


# 현대 카탈로그의 제원표 열을 트림별 값에 대응
def hyundai_pdf(page, body, model):
    rows = [re.split(r" {2,}", clean_pdf_line(line)) for line in body.splitlines()]
    groups = [
        (pos, row) for pos, row in enumerate(rows)
        if row[0] in ("분류", "구분") and len(row) > 1
        and re.search(r"가솔린|디젤|하이브리드|스탠다드|롱레인지|일렉트릭|전기|카고|IONIQ", " ".join(row[1:]), re.I)
    ]
    if not groups or not any(re.fullmatch(r"전장\s*\(mm\)", row[0]) for row in rows):
        return
    start, header = groups[0]
    variants = []
    for entry in header[1:]:
        if re.match(r"^(?:구분|모델명|유종|연료 타입|\(cc\)|배기량|공차중량|타이어|정부 신고)", entry):
            break
        variants.append(entry)
    # 두 줄로 나뉜 트림명과 동력 계통 표기 보정
    following = rows[start + 1]
    if variants and variants[-1] == "스마트스트림 가솔린" and following[0].startswith("1.6 터보 하이브리드"):
        variants[-1] += " " + following[0]
        if len(following) > 1 and following[1] == "일렉트릭":
            variants.append(following[1])
    elif len(following) >= len(variants) and re.search(r"^(?:가솔린|디젤|LPG|LPi|[12]\.\d)", following[0]):
        for index, name in enumerate(variants):
            if name in ("스마트스트림", "스마트스트림 가솔린"):
                variants[index] += " " + following[index]
    for index, name in enumerate(variants):
        if model.startswith("쏘나타 디 엣지") and index == 3 and name == "가솔린 2.0":
            variants[index] += " 하이브리드"
        if model.startswith("팰리세이드") and index == 1 and name == "가솔린 2.5 터보":
            variants[index] += " 하이브리드"
    for row in rows[start + 1:]:
        if len(row) < 2:
            continue
        item = row[0]
        if not SPEC_LABEL.search(item):
            continue
        for variant, value in zip(variants, row[1:]):
            value = row[1] if value == "←" else value
            if "Hybrid" in model and "하이브리드" not in variant:
                continue
            if "Electric" in model and not re.search(r"일렉트릭|전기|Standard|Long Range", variant):
                continue
            if "Hybrid" not in model and "Electric" not in model and re.search("하이브리드|일렉트릭", variant):
                continue
            if re.fullmatch(r"[\d,. /~–-]+(?:\s*(?:kWh|kW|PS|Nm|Ah|\(N Line\)))?", value, re.I) and re.search(r"\d", value):
                yield page, Fact(variant, item, value)


def clean_pdf_line(line):
    return re.sub(r"\s*\x07\s*", " ", line.strip())


# 토요타 제원 구간에서 단위별 수치와 제원표 열 번호 추출
def toyota_pdf(page, body):
    category_pattern = re.compile(r"^\s*(전\s*장\s*/\s*전\s*폭\s*/\s*전\s*고|축\s*거|공\s*차\s*중\s*량|배\s*기\s*량)\s+")
    quantities = {"축거": ("mm", r"mm"), "공차중량": ("kg", r"kg"), "배기량": ("cc", r"(?:cc|cm³)")}
    dim = re.compile(r"(?<!\d)([\d,]+)mm/([\d,]+)mm/([\d,]+)mm", re.I)
    lines = body.splitlines()
    in_specs = False
    for line in lines:
        if clean(line) == "제원":
            in_specs = True
            continue
        match = category_pattern.match(line)
        if not match or not in_specs:
            continue
        label = re.sub(r"\s+", "", match[1])
        values = re.sub(r"\s+", "", line[match.end():])
        if label.startswith("전장"):
            for index, numbers in enumerate(dim.findall(values), start=1):
                for item, value in zip(("전장", "전폭", "전고"), numbers):
                    yield page, Fact(f"제원표 {index}열", item + " (mm)", value)
        else:
            unit, pattern = quantities[label]
            for index, value in enumerate(re.findall(r"([\d,]+)" + pattern, values, re.I), start=1):
                yield page, Fact(f"제원표 {index}열", f"{label} ({unit})", value)
