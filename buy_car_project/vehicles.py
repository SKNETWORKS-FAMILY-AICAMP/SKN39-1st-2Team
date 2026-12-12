from __future__ import annotations

import json
import re

import pandas as pd
import streamlit as st

from database import NewCarCatalogUnavailable, load_data, load_model_details
from ui_components import (
    ALL, FILTER_WIDTH, field_details, filter_bar, filter_choice, integer_columns, match_choice, match_text,
    show_table, sort_rows, source_link,
)
from vehicle_safety import show_model_ratings

# 신차 DB의 차종 코드와 화면 표시명 매핑
NEW_CLASS = {
    "general": "일반 승용", "ev": "전기차", "kei": "경형", "truck": "화물차", "bus": "버스",
    "fcev": "수소차", "kei-ev": "경형 전기차", "ev-truck": "전기 화물차",
}
ELECTRIC_CLASS = {"ev", "kei-ev", "ev-truck"}
MAKER_ALIASES = {"테슬라": "tesla", "토요타": "toyota", "벤츠": "mercedesbenz", "지프": "jeep", "볼보": "volvo"}
# 공시 효율의 연료·비교 단위별 분류
EFFICIENCY_GROUPS = {
    "연비 · km/ℓ": ["휘발유", "경유", "LPG"],
    "전비 · km/kWh": ["전기"],
    "수소 연비 · km/kg": ["수소"],
    "플러그인 하이브리드 · 공시값": ["전기+휘발유"],
}


# 제조사 별칭과 모델 표기 차이를 정리한 연결 키 생성
def identity_key(maker: str, model: str) -> tuple[str, str]:
    maker = re.sub(r"[^\w]", "", maker.casefold())
    model = re.split(r"_\d+세대|_lx[23]", model.casefold(), maxsplit=1)[0]
    return MAKER_ALIASES.get(maker, maker), re.sub(r"[^\w]", "", model)


# 안전평가 자료와 모델을 연결해 차체 형태 보완
def add_body_types(data: pd.DataFrame) -> pd.DataFrame:
    assessment = load_data("body_types")
    matches = {
        identity_key(row.maker, row.model): row.body_type
        for row in assessment.itertuples() if pd.notna(row.maker) and pd.notna(row.model)
    }
    result = data.copy()
    result["body_type"] = [
        matches.get(identity_key(str(maker), str(model)), "미분류")
        for maker, model in result[["maker", "model"]].itertuples(index=False, name=None)
    ]
    return result


def keyword_input(key: str) -> str:
    return st.text_input("차량 키워드 검색", placeholder="예: 현대 아이오닉 5", key=f"{key}_keyword", width=200)


# 배기량에 따른 소형·중형·대형 구간 분류
def displacement_bands(data: pd.Series) -> pd.Series:
    return pd.cut(
        pd.to_numeric(data, errors="coerce"), [0, 999, 1599, 1999, float("inf")],
        labels=["소형 A", "소형 B", "중형", "대형"],
    ).astype("string")


# 제조사부터 차체 형태까지 앞 조건에 맞춘 선택지 구성
def filter_vehicles(data: pd.DataFrame, key: str, class_column: str, *, split_types: bool = False) -> pd.DataFrame:
    has_body_types = data["body_type"].ne("미분류").any()
    maker = filter_choice("제조사", data["maker"], f"{key}_maker")
    data = match_choice(data, "maker", maker)
    model = filter_choice("모델", data["model"], f"{key}_model_{maker}")
    data = match_choice(data, "model", model)
    vehicle_class = filter_choice("차종", data[class_column], f"{key}_class", multiple_labels=split_types)
    data = match_choice(data, class_column, vehicle_class, multiple_labels=split_types)
    if not has_body_types:
        return data
    body = filter_choice("차체 형태", data["body_type"], f"{key}_body")
    return match_choice(data, "body_type", body)


# 신차 모델 검색과 카탈로그 미제공 시 공시 자료로 대체
def new_search(key: str, *, electric: bool = False, model_ids: tuple[str, ...] | None = None) -> None:
    try:
        data = load_data("new").set_index("id")
    except NewCarCatalogUnavailable:
        if model_ids:
            st.info("연결된 신차 모델을 조회할 수 없습니다.")
        else:
            published_vehicle_search(f"{key}_published", electric=electric)
        return
    if electric:
        data = data[data["vehicle_class"].isin(ELECTRIC_CLASS)]
    # 안전평가에서 연결된 모델만 표시하고 상세 선택 상태 보정
    if model_ids:
        data = data[data.index.isin(model_ids)]
        selected_key = f"{key}_selected_id"
        if selected_key in st.session_state and st.session_state[selected_key] not in data.index and not data.empty:
            st.session_state[selected_key] = next(model_id for model_id in model_ids if model_id in data.index)
    with filter_bar():
        if not model_ids:
            keyword = keyword_input(key)
            if not st.toggle("판매 종료 모델 포함", key=f"{key}_discontinued"):
                data = data[data["discontinued"].ne(1)]
        data = add_body_types(data)
        data["vehicle_type"] = data["vehicle_class"].replace(NEW_CLASS)
        # 동력원 기준 차종에 배기량 정보가 있는 경우에만 배기량 구간 추가
        size = displacement_bands(data["displacement"])
        data["vehicle_type"] += size.fillna("").map(lambda value: f" / {value}" if value else "")
        if not model_ids:
            data = match_text(data, keyword, ["maker", "model", "market_name", "fuel", "trim_names"])
            data = filter_vehicles(data, key, "vehicle_type", split_types=True)
        data, column, ascending = sort_rows(
            data, {"가격": "min_price", "연식": "model_year", "모델명": "model"}, key, ascending=True,
        )
    show_table(
        data, {
            "maker": "제조사", "model": "모델", "fuel": "연료", "vehicle_type": "차종",
            "body_type": "차체 형태", "model_year": "연식", "min_price": "최저 트림가 (만원)",
        },
        key, lambda row: show_new_detail(row, key), view_help="차량 제원과 트림별 가격·선택품목을 볼 수 있어요.",
        sort_column=column, ascending=ascending, unit="개 모델",
    )


# 카탈로그 미제공 시 공시 차량의 출시연도·연료별 검색
def published_vehicle_search(key: str, *, electric: bool) -> None:
    st.info("현재는 출시연도별 공시 차량을 확인할 수 있어요. 신차 카탈로그가 연결되면 가격과 트림도 표시됩니다.")
    data = load_data("efficiency").set_index("id")
    if electric:
        data = data[data["fuel"].eq("전기")]
    years = sorted(data["release_year"].dropna().astype(int).unique(), reverse=True)
    with filter_bar():
        year = st.selectbox(
            "출시연도", [*years, ALL], format_func=lambda value: ALL if value == ALL else str(value),
            key=f"{key}_year", width=FILTER_WIDTH,
        )
        if year != ALL:
            data = data[data["release_year"].eq(year)]
        keyword = keyword_input(key)
        data = match_text(data, keyword, ["maker", "model", "fuel", "powertrain"])
        data = filter_vehicles(add_body_types(data), key, "vehicle_class")
        data, column, ascending = sort_rows(data, {"출시연도": "release_year", "모델명": "model"}, key)
    show_table(
        data, {
            "maker": "제조사", "model": "공시 모델명", "fuel": "연료", "vehicle_class": "차종",
            "body_type": "차체 형태", "release_year": "출시연도",
        },
        key, show_efficiency_detail, view_help="공시 차량의 효율과 제원을 볼 수 있어요.",
        sort_column=column, ascending=ascending, unit="개 공시 항목",
    )


# 차량 제원과 선택 트림의 가격·기본 품목·선택품목 표시
def show_new_detail(row: pd.Series, key: str) -> None:
    st.subheader(f"{row['maker']} {row['model']}", anchor=False)
    if pd.notna(row["discontinued"]) and row["discontinued"] == 1:
        st.caption("판매 종료 모델")
    field_details(row, {
        "fuel": "연료", "model_year": "연식", "market_name": "판매명", "efficiency_note": "연비·전비",
        "min_price": "최저 가격 (만원)", "as_of": "기준일", "verified_at": "확인일", "notice": "안내",
    })
    show_model_ratings(row)
    with st.expander("제원과 자료 기준"):
        field_details(row, {
            "length_mm": "전장 (mm)", "width_mm": "전폭 (mm)", "height_mm": "전고 (mm)",
            "wheelbase_mm": "축간거리 (mm)", "weight_kg": "공차중량 (kg)", "displacement": "배기량 (cc)",
            "seats": "승차 정원", "subsidy": "국고보조금 (만원)", "basis": "자료 기준",
        })
    details = load_model_details(str(row.name))
    trims = details["trims"].set_index("trim_pk")
    if trims.empty:
        return
    selected = st.selectbox(
        "트림", trims.index, format_func=lambda pk: trims.loc[pk, "label"], key=f"{key}_trim_{row.name}",
    )
    trim = trims.loc[selected]
    field_details(trim, {"price": "기본 가격 (만원)", "subsidy": "트림 보조금 (만원)"})
    parents = trims[trims["id"].eq(trim["parent"])] if pd.notna(trim["parent"]) else trims.iloc[:0]
    if not parents.empty:
        st.text(f"기준 트림 · {parents.iloc[0]['label']}")
    colors = json.loads(trim["colors"]) if isinstance(trim["colors"], str) and trim["colors"] else {}
    if isinstance(colors, dict):
        for field, label in (("exterior", "외장"), ("interior", "내장")):
            if colors.get(field):
                st.text(f"{label} · {', '.join(colors[field])}")
        if colors.get("priceNote"):
            st.text(colors["priceNote"])
    includes = details["includes"].query("trim_pk == @selected")
    if not includes.empty:
        with st.expander("기본 품목"):
            for item in includes["includes"].dropna():
                st.text(item, width="stretch")
    options = details["options"].query("trim_pk == @selected")
    if not options.empty:
        with st.expander("선택품목"):
            # 동시 선택 불가 옵션의 ID를 화면 표시명으로 변환
            option_names = options.set_index("id")["label"].to_dict()
            excluded = options["excludes"].map(
                lambda value: " / ".join(option_names.get(item, item) for item in (json.loads(value) or []))
                if isinstance(value, str) and value else "",
            )
            table = options.assign(excludes=excluded).drop(columns=["trim_pk", "id"]).rename(
                columns={
                    "label": "품목", "price": "추가 가격 (만원)", "hint": "안내", "details": "상세",
                    "excludes": "동시 선택 불가",
                },
            )
            st.dataframe(table, hide_index=True, column_config=integer_columns(table))


# 중고차 매물의 차량 조건·최대 가격·주행거리 필터 적용
def used_search(
    key: str, *, electric: bool = False, models: tuple[tuple[str, str], ...] | None = None,
) -> None:
    data = load_data("used").set_index("id")
    if models is not None:
        data = data[pd.MultiIndex.from_frame(data[["maker", "model"]]).isin(models)]
    if electric:
        data = data[data["fuel"].eq("전기")]
    with filter_bar():
        keyword = keyword_input(key)
        data = add_body_types(data)
        data["vehicle_type"] = data["vehicle_types"].fillna("미분류")
        data = match_text(data, keyword, ["maker", "model", "trim", "title", "fuel", "region"])
        data = filter_vehicles(data, key, "vehicle_type", split_types=True)
        fuel = filter_choice("연료", data["fuel"], f"{key}_fuel")
        budget = st.number_input(
            "최대 가격 (만원)", min_value=0, step=100, value=None, key=f"{key}_budget", width=170,
        )
        mileage = st.number_input(
            "최대 주행거리 (km)", min_value=0, step=10000, value=None, key=f"{key}_mileage", width=180,
        )
        data = match_choice(data, "fuel", fuel)
        if budget is not None:
            data = data[data["price"].le(budget * 10000)]
        if mileage is not None:
            data = data[data["mileage"].le(mileage)]

        data, column, ascending = sort_rows(
            data, {"가격": "price", "주행거리": "mileage", "연식": "model_year"}, key, ascending=True,
        )
    show_table(
        data, {
            "maker": "제조사", "model": "모델", "trim": "트림", "vehicle_type": "차종", "model_year": "연식",
            "mileage": "주행거리 (km)", "price": "가격 (원)", "fuel": "연료", "region": "지역",
        },
        key, show_used_detail, view_help="매물 상세 정보와 원문 링크를 볼 수 있어요.",
        sort_column=column, ascending=ascending, unit="건의 매물",
    )
    st.caption("가격과 판매 정보는 매물 수집 시점 기준입니다.")


def show_used_detail(row: pd.Series) -> None:
    st.subheader(str(row["title"]), anchor=False)
    field_details(row, {
        "maker": "제조사", "model": "기준 모델명", "trim": "트림", "model_year": "연식",
        "mileage": "주행거리 (km)", "price": "가격 (원)", "fuel": "연료", "transmission": "변속기",
        "color": "색상", "region": "지역", "dealer": "판매처", "listed_date": "등록일",
    })
    show_model_ratings(row)
    source_link(row["detail_url"], "매물 원문 보기")


# 동일한 효율 단위로 비교할 수 있는 차량군별 조회
def efficiency_search(key: str) -> None:
    group = st.pills(
        "효율 비교", list(EFFICIENCY_GROUPS), default=next(iter(EFFICIENCY_GROUPS)),
        required=True, key=f"{key}_group",
    )
    with filter_bar():
        keyword = keyword_input(key)
        data = load_data("efficiency").set_index("id")
        data = add_body_types(data[data["fuel"].isin(EFFICIENCY_GROUPS[group])])
        size = displacement_bands(data["displacement"])
        data["vehicle_type"] = data["vehicle_class"] + size.fillna("").map(lambda value: f" / {value}" if value else "")
        data = match_text(data, keyword, ["maker", "model", "fuel", "powertrain"])
        data = filter_vehicles(data, key, "vehicle_type", split_types=True)
        fuel = filter_choice("연료", data["fuel"], f"{key}_fuel")
        powertrain = filter_choice("동력 방식", data["powertrain"], f"{key}_powertrain")
        data = match_choice(match_choice(data, "fuel", fuel), "powertrain", powertrain)
        data, column, ascending = sort_rows(
            data, {"복합 효율": "combined", "도심 효율": "city", "고속도로 효율": "highway", "출시연도": "release_year"},
            key,
        )
    unit_label = group.split(" · ", 1)[1]
    show_table(
        data, {
            "maker": "제조사", "model": "공시 모델명", "fuel": "연료", "vehicle_type": "차종",
            "combined": f"복합 ({unit_label})", "city": "도심", "highway": "고속도로",
            "efficiency_grade": "효율 등급",
        },
        key, show_efficiency_detail, view_help="도심·고속도로 효율과 연간 에너지비를 볼 수 있어요.",
        sort_column=column, ascending=ascending, unit="개 공시 항목",
    )


def show_efficiency_detail(row: pd.Series) -> None:
    st.subheader(f"{row['maker']} {row['model']}", anchor=False)
    field_details(row, {
        "fuel": "연료", "powertrain": "동력 방식", "transmission": "변속기",
        "combined": "복합 효율", "city": "도심 효율", "highway": "고속도로 효율", "release_year": "출시연도",
        "charge_range": "1회 충전 주행거리 (km)", "co2": "CO₂ (g/km)", "displacement": "배기량 (cc)",
        "published_energy_cost": "연간 에너지비 (공표 자료, 원)",
        "api_energy_cost": "연간 에너지비 (API, 원)", "record_source": "수록 출처",
    })
    show_model_ratings(row)
