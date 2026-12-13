from __future__ import annotations

import re
from collections.abc import Callable

import pandas as pd
import streamlit as st

from database import IihsRatingsUnavailable, NewCarCatalogUnavailable, load_data
from ui_components import ALL, FILTER_WIDTH, field_details, filter_bar, filter_choice, match_choice, show_table, source_link

# IIHS 제조사 표기와 국내 차량 자료의 모델 별칭 매핑
BRANDS = {
    "audi": "아우디", "bmw": "BMW", "ford": "포드", "genesis": "제네시스", "honda": "혼다",
    "hyundai": "현대", "kia": "기아", "lexus": "렉서스", "mercedesbenz": "벤츠",
    "tesla": "테슬라", "toyota": "토요타", "volvo": "볼보",
}
BRAND_ALIASES = {
    **{label.casefold(): brand for brand, label in BRANDS.items()},
    "현대자동차": "hyundai", "도요타": "toyota", "메르세데스벤츠": "mercedesbenz", "테슬라코리아유한회사": "tesla",
    "폴스타": "polestar", "폭스바겐": "volkswagen", "르노": "르노코리아", "kgm": "kg모빌리티", "쌍용": "kg모빌리티",
}
MODEL_ALIASES = {
    ("genesis", "gv70일렉트리파이드"): "gv70ev", ("genesis", "electrifiedgv70"): "gv70ev",
    ("hyundai", "쏘나타디엣지"): "쏘나타", ("hyundai", "더뉴아이오닉5"): "아이오닉5",
    ("hyundai", "더뉴아반떼"): "아반떼", ("hyundai", "더뉴투싼"): "투싼",
    ("lexus", "nx350h"): "nx", ("mercedesbenz", "c클래스"): "cclass", ("mercedesbenz", "glcclass"): "glc",
    ("tesla", "모델y"): "modely", ("toyota", "캠리"): "camry", ("toyota", "프리우스"): "prius",
    ("byd", "돌핀"): "dolphin", ("mercedesbenz", "glc300coupe"): "glc쿠페",
    ("mercedesbenz", "glb250"): "glb", ("mercedesbenz", "glbclass"): "glb",
}
GENERATION = re.compile(r"(?:_|\()(\d+세대|lx[23])", re.IGNORECASE)
RATING_FIELDS = {"vehicle_type": "차종", "rating_year": "IIHS 평가 연식", "award": "IIHS 수상"}
RATING_NOTE = "IIHS 미국 사양의 평가 자료입니다. 국내 판매 사양과 적용 연식은 원문에서 확인할 수 있어요."
KNCAP_FIELDS = {
    "rating_year": "평가 연도", "overall_grade": "종합 등급", "overall_score_reported": "종합 점수",
    "crash_percent": "충돌 안전성 (%)", "road_user_percent": "외부통행자 안전성 (%)",
    "crash_prevention_percent": "사고예방 안전성 (%)",
}
KNCAP_STAR_FIELDS = {
    "crash_stars": "충돌 안전성 별점", "road_user_stars": "외부통행자 안전성 별점",
    "crash_prevention_stars": "사고예방 안전성 별점",
}


# 제조사·모델·세대를 비교할 수 있도록 판매명 정규화
def vehicle_identity(maker: str, model: str) -> tuple[str, str, str]:
    brand = re.sub(r"[\W_]", "", maker.split("(", 1)[0].casefold())
    brand = BRAND_ALIASES.get(brand, brand)
    name = model.strip().casefold()
    generation = GENERATION.search(name)
    if generation:
        name = name[:generation.start()]
    if brand == "hyundai" and re.match(r"(?:제네시스\s*)?g(?:v)?\d{2}\b|g(?:v)?\d{2}(?=ev)", name):
        brand = "genesis"
    name = re.sub(r"^(?:토요타|toyota|제네시스|genesis)\s+", "", name)
    name = re.sub(r"\s+(?:하이브리드|hybrid|\d\.\d|[24]wd|awd|rwd|long range|premium)\b.*$", "", name)
    name = re.sub(r"[\W_]", "", name)
    return brand, MODEL_ALIASES.get((brand, name), name), generation[1].casefold() if generation else ""


# IIHS 원문 URL에서 제조사와 평가 연식 추출
def load_ratings() -> pd.DataFrame:
    data = load_data("iihs").set_index("id")
    origin = data["detail_url"].astype("string").str.extract(
        r"^https?://(?:www\.)?iihs\.org/ratings/vehicle/([^/]+)/[^/]+/(\d{4})(?:[/?#]|$)",
    )
    brands = origin[0].fillna("")
    data["maker"] = [
        BRANDS.get(brand.replace("-", ""), brand.replace("-", " ").title() or "미분류") for brand in brands
    ]
    data["rating_year"] = origin[1].astype("Int64")
    data["identity"] = [vehicle_identity(brand, str(model)) for brand, model in zip(brands, data["model"], strict=True)]
    return data


# 제조사·모델 일치 여부와 확인 가능한 세대 비교
def same_vehicle(first: tuple[str, str, str], second: tuple[str, str, str]) -> bool:
    return bool(first[0] and first[1] and first[:2] == second[:2] and (not first[2] or not second[2] or first[2] == second[2]))


# 신차·중고차 상세에서 해당 모델의 IIHS 수상 정보 표시
def show_model_ratings(row: pd.Series) -> None:
    try:
        data = load_ratings()
    except IihsRatingsUnavailable:
        return
    identity = vehicle_identity(str(row["maker"]), str(row["model"]))
    matches = data[data["identity"].map(lambda rating: same_vehicle(identity, rating)).astype(bool)]
    if matches.empty:
        return
    with st.expander("IIHS 안전등급"):
        st.caption(RATING_NOTE)
        for _, group in matches.groupby(["award", "detail_url"], dropna=False, sort=False):
            rating = group.iloc[0]
            year = rating["rating_year"]
            year_label = f"{year}년형 · " if pd.notna(year) else ""
            award = rating["award"] if pd.notna(rating["award"]) else "수상 정보 미기재"
            st.text(f"{year_label}{award}")
            types = " / ".join(group["vehicle_type"].dropna().unique())
            st.caption(f"{rating['model']} · {types}" if types else str(rating["model"]))
            source_link(rating["detail_url"], "IIHS 원문 보기")


def show_rating_detail(row: pd.Series) -> None:
    st.subheader(f"{row['maker']} {row['model']}", anchor=False)
    field_details(row, RATING_FIELDS)
    source_link(row["detail_url"], "IIHS 원문 보기")


# 평가 차량과 신차 카탈로그의 제조사·모델·세대 대조
def with_catalog_ids(data: pd.DataFrame, *, for_sale_only: bool = False) -> pd.DataFrame:
    try:
        catalog = load_data("new").set_index("id")
    except NewCarCatalogUnavailable:
        catalog = pd.DataFrame(columns=["maker", "model", "discontinued", "model_year"])
    catalog["identity"] = [vehicle_identity(str(row.maker), str(row.model)) for row in catalog.itertuples()]
    catalog["ended"] = catalog["discontinued"].eq(1).fillna(False)
    if for_sale_only:
        catalog = catalog[~catalog["ended"]]

    # 판매 중인 차량을 먼저 배치하고 동일 연식에 우선순위 부여
    def catalog_ids(rating: pd.Series) -> tuple[str, ...]:
        matches = catalog[catalog["identity"].map(lambda identity: same_vehicle(identity, rating["identity"])).astype(bool)]
        matches = matches.assign(same_year=matches["model_year"].eq(rating["rating_year"]).fillna(False))
        matches = matches.sort_values(["ended", "same_year"], ascending=[True, False], kind="stable")
        return tuple(matches.index)

    return data.assign(catalog_ids=[catalog_ids(row) for _, row in data.iterrows()])


# 브랜드·차종별 IIHS 수상 차량과 국내 신차 연결 제공
def ratings_search(open_new: Callable[[tuple[str, ...]], None]) -> None:
    data = load_ratings()
    with filter_bar():
        maker = filter_choice("차량 브랜드", data["maker"], "iihs_maker")
        vehicle_type = filter_choice("차종", data["vehicle_type"], "iihs_type")
    data = match_choice(match_choice(data, "maker", maker), "vehicle_type", vehicle_type)
    st.caption(RATING_NOTE)

    data = with_catalog_ids(data)
    data["catalog_action"] = data["catalog_ids"].map(lambda ids: "신차 조회" if ids else None)
    show_table(
        data, {"catalog_action": "신차 정보", "maker": "브랜드", "model": "모델", **RATING_FIELDS},
        "iihs", show_rating_detail, view_help="수상 정보와 IIHS 원문 링크를 볼 수 있어요.",
        row_action=("catalog_action", lambda row: open_new(row["catalog_ids"])),
    )


# KNCAP 종합 평가와 항목별 점수·별점 표시
def show_kncap_detail(row: pd.Series) -> None:
    st.subheader(f"{row['maker']} {row['model']}", anchor=False)
    field_details(row, {**KNCAP_FIELDS, **KNCAP_STAR_FIELDS, "source_title": "평가 자료명"})
    source_link(row["source_url"], "KNCAP 원문 보기")


# 연도·브랜드별 KNCAP 평가 표시와 판매 중인 신차·중고 매물 연결
def kncap_search(open_vehicle: Callable[[str, tuple[str, ...], tuple[tuple[str, str], ...]], None]) -> None:
    data = load_data("kncap").set_index("id")
    with filter_bar():
        years = sorted(data["rating_year"].dropna().unique(), reverse=True)
        year = st.selectbox("평가 연도", [ALL, *years], key="kncap_year", width=FILTER_WIDTH)
        if year != ALL:
            data = data[data["rating_year"].eq(year)]
        maker = filter_choice("차량 브랜드", data["maker"], f"kncap_maker_{year}")
    data = match_choice(data, "maker", maker)
    st.caption("KNCAP 안전도 평가 결과는 해당 연도에 시험한 차량 기준입니다.")

    data = data.assign(identity=[vehicle_identity(row.maker, row.model) for row in data.itertuples()])
    data = with_catalog_ids(data, for_sale_only=True)
    used = [
        (vehicle_identity(row.maker, row.model), (row.maker, row.model))
        for row in load_data("used_models").itertuples()
    ]
    data["used_models"] = [
        tuple(model for identity, model in used if same_vehicle(identity, assessed))
        for assessed in data["identity"]
    ]
    data["catalog_action"] = [
        "차량 조회" if new_ids or used_models else None
        for new_ids, used_models in zip(data["catalog_ids"], data["used_models"], strict=True)
    ]

    def lookup(row: pd.Series) -> None:
        title = f"{row['maker']} {row['model']} · {row['rating_year']}년 KNCAP 평가"
        open_vehicle(title, row["catalog_ids"], row["used_models"])

    show_table(
        data, {"catalog_action": "연결 차량", "maker": "브랜드", "model": "모델", **KNCAP_FIELDS},
        "kncap", show_kncap_detail, view_help="평가 항목별 점수·별점과 KNCAP 원문 링크를 볼 수 있어요.",
        row_action=("catalog_action", lookup),
        number_formats={
            "overall_score_reported": "%.3f", "crash_percent": "%.3f",
            "road_user_percent": "%.3f", "crash_prevention_percent": "%.3f",
        },
    )
