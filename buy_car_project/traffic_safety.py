from __future__ import annotations

import json
from html import escape
from pathlib import Path

import pandas as pd
import pydeck as pdk
import streamlit as st

from database import load_data
from ui_components import field_details, filter_choice, match_choice, match_text, show_table, sort_rows

BOUNDARY_FILE = Path(__file__).resolve().parent / "data" / "traffic_district_boundaries.geojson"
PROVINCES = {
    "서울": "서울특별시", "부산": "부산광역시", "대구": "대구광역시", "인천": "인천광역시",
    "광주": "광주광역시", "대전": "대전광역시", "울산": "울산광역시", "세종": "세종특별자치시",
    "경기": "경기도", "강원": "강원특별자치도", "충북": "충청북도", "충남": "충청남도",
    "전북": "전북특별자치도", "전남": "전라남도", "경북": "경상북도", "경남": "경상남도",
    "제주": "제주특별자치도",
}
INDEX_MEASURES = {
    "전체": "overall", "사업용 자동차": "commercial_vehicle", "자전거·이륜차": "bicycle_motorcycle",
    "보행자": "pedestrian", "교통약자": "vulnerable_user", "운전자": "driver", "도로환경": "road_environment",
}
GRADE_COLORS = {
    "A": [24, 106, 103, 215], "B": [88, 174, 154, 205], "C": [236, 208, 116, 210],
    "D": [232, 149, 91, 215], "E": [172, 69, 58, 220],
}
LOCATION_COLUMNS = {"province": "시도", "district": "시군구", "location": "사고 지점"}
ACCIDENT_COLUMNS = {"accidents": "사고", "casualties": "사상자", "deaths": "사망", "serious": "중상", "minor": "경상"}


@st.cache_data(show_spinner=False)
def load_boundaries(path: Path, modified_at: int) -> list[dict]:
    with path.open(encoding="utf-8") as file:
        return json.load(file)["features"]


def boundaries() -> list[dict]:
    if BOUNDARY_FILE.is_file():
        return load_boundaries(BOUNDARY_FILE, BOUNDARY_FILE.stat().st_mtime_ns)
    return []


def normalize_regions(data: pd.DataFrame) -> pd.DataFrame:
    data = data.copy()
    data["province"] = data["province"].fillna("미분류").str.strip().replace(PROVINCES)
    data["district"] = data["district"].fillna("미분류").str.strip()
    data.loc[data["province"].eq("부산광역시") & data["district"].eq("진구"), "district"] = "부산진구"
    data["region"] = data["province"].str.cat(data["district"], sep=" ")
    return data


def region_filter(data: pd.DataFrame, key: str, keyword: str) -> pd.DataFrame:
    data = match_text(data, keyword, ["region"])
    province_col, district_col = st.columns(2)
    with province_col:
        province = filter_choice("시도", data["province"], f"{key}_province")
    data = match_choice(data, "province", province)
    with district_col:
        district = filter_choice("시군구", data["district"], f"{key}_district_{province}")
    return match_choice(data, "district", district)


def map_view(points: list[list[float]]) -> pdk.ViewState:
    if len(points) == 1:
        longitude, latitude = points[0]
        return pdk.ViewState(longitude=longitude, latitude=latitude, zoom=13)
    view = pdk.data_utils.compute_view(points)
    longitudes, latitudes = zip(*points)
    view.longitude = (min(longitudes) + max(longitudes)) / 2
    view.latitude = (min(latitudes) + max(latitudes)) / 2
    view.zoom = min(view.zoom - 0.65, 12)
    return view


def show_accident_map(data: pd.DataFrame, key: str) -> None:
    located = data[data["latitude"].between(-90, 90) & data["longitude"].between(-180, 180)].copy()
    if located.empty:
        st.info("지도에 표시할 사고 지점 좌표가 없습니다.")
        return
    located["size"] = (located["accidents"].fillna(0).clip(lower=0).pow(.5) * 2).clip(3, 13)
    located["color"] = [
        [174, 68, 37, 215] if deaths else [87, 66, 157, 155] for deaths in located["deaths"].fillna(0)
    ]
    fields = ["longitude", "latitude", "location", "region", "accidents", "deaths", "serious", "size", "color"]
    layer = pdk.Layer(
        "ScatterplotLayer", located[fields], id="traffic-hotspots", get_position="[longitude, latitude]",
        get_radius="size", radius_units=pdk.types.String("pixels"), radius_min_pixels=3, radius_max_pixels=13,
        get_fill_color="color", pickable=True,
    )
    area_outlines = pdk.Layer(
        "GeoJsonLayer", {"type": "FeatureCollection", "features": boundaries()}, id="district-outlines",
        filled=False, get_line_color=[155, 155, 165, 130], line_width_min_pixels=1, pickable=False,
    )
    st.caption("원 크기는 사고건수, 주황색은 사망자가 기록된 지점을 나타냅니다.")
    st.pydeck_chart(
        pdk.Deck(
            layers=[area_outlines, layer], map_style=None,
            initial_view_state=map_view(located[["longitude", "latitude"]].values.tolist()),
            tooltip={"text": "{region}\n{location}\n사고 {accidents}건 · 사망 {deaths}명 · 중상 {serious}명"},
        ),
        key=f"{key}_map", height=500, alt="사고다발지역과 해당 지점의 사고건수 지도",
    )


def show_accident_detail(row: pd.Series) -> None:
    st.subheader(row["location"], anchor=False)
    field_details(row, {**LOCATION_COLUMNS, **ACCIDENT_COLUMNS, "reported": "부상신고", "year": "기준 연도"})


def show_accidents(view: str, key: str, region_keyword: str) -> None:
    years = load_data("hotspot_years")["year"].tolist()
    if not years:
        st.info("사고다발지역 자료가 없습니다.")
        return
    year = st.selectbox("사고 연도", years, key=f"{key}_year")
    data = load_data("hotspots", (year,)).set_index("id")
    source_region = data["source_region_name"].fillna("").str.strip().str.replace(r"\d+$", "", regex=True)
    fallback = source_region.str.partition(" ")
    data.loc[:, "province"] = data["province"].fillna(fallback[0].replace("", None))
    data.loc[:, "district"] = data["district"].fillna(fallback[2].str.strip().replace("", None))
    data = region_filter(normalize_regions(data), key, region_keyword)
    st.caption(f"{year}년 · 사고다발지역 지점 {len(data):,}곳")
    if data.empty:
        st.info("선택한 지역의 사고다발 지점이 없습니다.")
    elif view == "지도":
        show_accident_map(data, key)
    elif view == "표":
        data, column, ascending = sort_rows(data, {"사고건수": "accidents", "사상자수": "casualties", "사망자수": "deaths"}, key)
        show_table(
            data, {**LOCATION_COLUMNS, **ACCIDENT_COLUMNS}, key, show_accident_detail,
            view_help="사고 지점과 피해 현황을 볼 수 있어요.",
            sort_column=column, ascending=ascending, unit="곳",
        )
    else:
        chart = data.groupby("region", as_index=False)["accidents"].sum().nlargest(20, "accidents")
        st.caption("사고다발 지점에 기록된 사고건수 합계 · 상위 20개 시군구")
        st.bar_chart(chart, x="region", y="accidents", x_label="시군구", y_label="사고건수", sort=False, horizontal=True)


def show_index_map(data: pd.DataFrame, key: str) -> None:
    regions = {(row["province"], row["district"]): row for row in data.to_dict("records")}
    features, bounds = [], []
    for feature in boundaries():
        properties = feature["properties"]
        region = (properties["province"], properties["district"])
        if region not in regions:
            continue
        row = regions[region]
        score, grade = row["score"], row["grade"]
        features.append({**feature, "properties": {
            "region": " ".join(region), "group": row["district_group"],
            "grade": grade if pd.notna(grade) else "미분류",
            "score": f"{score:.2f}" if pd.notna(score) else "자료 없음",
            "color": GRADE_COLORS.get(grade, [165, 165, 165, 155]),
        }})
        west, south, east, north = feature["bbox"]
        bounds.extend([[west, south], [east, north]])
    if not features:
        st.info("선택한 지역과 연결되는 행정구역 경계가 없습니다.")
        return
    st.caption("A 진한 청록 · B 연한 청록 · C 노랑 · D 주황 · E 진한 주황")
    st.caption(f"행정구역 경계 · SGIS 2024년 6월 · 연결 지역 {len(features):,}/{len(regions):,}곳")
    layer = pdk.Layer(
        "GeoJsonLayer", {"type": "FeatureCollection", "features": features}, id="traffic-safety-index",
        get_fill_color="properties.color", get_line_color=[249, 246, 252], line_width_min_pixels=1,
        pickable=True, auto_highlight=True,
    )
    st.pydeck_chart(
        pdk.Deck(
            layers=[layer], map_style=None, initial_view_state=map_view(bounds),
            tooltip={"text": "{properties.region}\n{properties.group} · {properties.grade}등급\n점수 {properties.score}"},
        ),
        key=f"{key}_map", height=500, alt="시군구별 교통안전지수 등급 지도",
    )


def show_index_detail(row: pd.Series) -> None:
    st.subheader(row["region"], anchor=False)
    field_details(row, {"district_group": "시군구 그룹", "group_rank": "그룹 내 순위", "year": "기준 연도"})
    for label, prefix in INDEX_MEASURES.items():
        score, grade = row[f"{prefix}_score"], row[f"{prefix}_grade"]
        if pd.notna(score):
            st.text(f"{label} · {score:.2f}점 · {grade}등급")


def show_index_chart(data: pd.DataFrame) -> None:
    if not data["score"].notna().any():
        st.info("그래프로 표시할 점수가 없습니다.")
        return

    minimum, maximum = 50, 100
    rows = data.sort_values("score", ascending=False, kind="stable")
    if len(rows) > 2:
        st.caption("가로로 스크롤해 오른쪽 지역의 점수를 확인할 수 있어요.")
    ticks = "".join(
        f'<span style="bottom: {(tick - minimum) / (maximum - minimum):.0%}">{tick}</span>'
        for tick in range(minimum, maximum + 1, 10)
    )
    bars = []
    for region, score in rows[["region", "score"]].itertuples(index=False, name=None):
        has_score = pd.notna(score)
        height = (min(max(score, minimum), maximum) - minimum) / (maximum - minimum) if has_score else 0
        label = f"{score:.2f}" if has_score else "자료 없음"
        bar_class = "safety-index-bar" if has_score else "safety-index-bar safety-index-no-score"
        bars.append(f"""
            <li>
                <div class="safety-index-slot">
                    <div class="{bar_class}" style="--bar-height: {height:.2%}">
                        <span>{label}</span>
                    </div>
                </div>
                <span class="safety-index-region">{escape(region)}</span>
            </li>
        """)

    st.html(f"""
    <style>
        .safety-index-chart {{
            --plot-height: 15rem;
            --axis-color: var(--st-border-color, #E3D9E9);
            --bar-color: var(--st-primary-color, #9B4527);
            display: grid;
            grid-template-columns: max-content minmax(0, 1fr);
            margin: 0;
            font-size: 0.8rem;
        }}
        .safety-index-chart > strong, .safety-index-chart > figcaption {{
            grid-column: 1 / -1;
        }}
        .safety-index-chart > figcaption {{
            text-align: center;
            padding-top: 0.4rem;
            font-weight: 600;
        }}
        .safety-index-axis {{
            position: relative;
            width: 2rem;
            height: var(--plot-height);
            margin-top: 1.35rem;
            border-right: 1px solid var(--axis-color);
        }}
        .safety-index-axis span {{
            position: absolute;
            right: 0.35rem;
            transform: translateY(50%);
            font-variant-numeric: tabular-nums;
        }}
        .safety-index-scroll {{
            overflow-x: auto;
            padding-top: 1.35rem;
            scrollbar-color: var(--bar-color) var(--axis-color);
        }}
        .safety-index-scroll:focus-visible {{
            outline: 2px solid var(--bar-color);
            outline-offset: -2px;
        }}
        .safety-index-scroll ul {{
            display: flex;
            width: max-content;
            min-width: 100%;
            margin: 0;
            padding: 0;
            list-style: none;
        }}
        .safety-index-scroll li {{
            width: 7rem;
            margin: 0;
            text-align: center;
        }}
        .safety-index-slot {{
            display: flex;
            align-items: flex-end;
            justify-content: center;
            height: var(--plot-height);
            border-bottom: 1px solid var(--axis-color);
            background: repeating-linear-gradient(
                to top, transparent 0 calc(20% - 1px), var(--axis-color) calc(20% - 1px) 20%
            );
        }}
        .safety-index-bar {{
            position: relative;
            width: 2.8rem;
            height: var(--bar-height);
            min-height: 1px;
            border-radius: 0.2rem 0.2rem 0 0;
            background: var(--bar-color);
        }}
        .safety-index-no-score {{
            min-height: 0;
        }}
        .safety-index-bar span {{
            position: absolute;
            bottom: 100%;
            left: 50%;
            transform: translateX(-50%);
            white-space: nowrap;
            font-variant-numeric: tabular-nums;
        }}
        .safety-index-region {{
            display: block;
            padding: 0.3rem 0.25rem 0.55rem;
            word-break: keep-all;
        }}
    </style>
    <figure class="safety-index-chart" aria-label="지역별 교통안전지수">
        <strong>점수</strong>
        <div class="safety-index-axis" aria-hidden="true">{ticks}</div>
        <div class="safety-index-scroll" role="region" aria-label="지역별 점수, 가로 스크롤" tabindex="0">
            <ul role="list">{"".join(bars)}</ul>
        </div>
        <figcaption>지역</figcaption>
    </figure>
    """)


def show_safety_index(view: str, key: str, region_keyword: str) -> None:
    data = load_data("safety_index")
    if data.empty:
        st.info("교통안전지수 자료가 없습니다.")
        return
    filter_year, filter_measure = st.columns(2)
    with filter_year:
        year = st.selectbox("지수 연도", sorted(data["year"].unique(), reverse=True), key=f"{key}_year")
    with filter_measure:
        measure = st.selectbox("평가 영역", list(INDEX_MEASURES), key=f"{key}_measure")
    data = normalize_regions(data[data["year"].eq(year)])
    data = region_filter(data, key, region_keyword).set_index("region", drop=False)
    prefix = INDEX_MEASURES[measure]
    data = data.assign(score=data[f"{prefix}_score"], grade=data[f"{prefix}_grade"])
    st.caption(f"{year}년 · {len(data):,}곳 · 등급과 순위는 시군구 그룹 기준")
    if data.empty:
        st.info("선택한 지역의 교통안전지수가 없습니다.")
    elif view == "지도":
        show_index_map(data, key)
    elif view == "표":
        data, column, ascending = sort_rows(data, {"점수": "score", "등급": "grade"}, key)
        labels = {"province": "시도", "district": "시군구", "district_group": "그룹", "score": "점수", "grade": "등급"}
        if measure == "전체":
            labels["group_rank"] = "그룹 내 순위"
        show_table(
            data, labels, key, show_index_detail, view_help="지역별 교통안전 점수와 등급을 볼 수 있어요.",
            sort_column=column, ascending=ascending, unit="곳",
        )
    else:
        show_index_chart(data)


def render_traffic_safety(key: str) -> None:
    source_col, view_col = st.columns(2)
    with source_col:
        source = st.pills(
            "자료", ["사고다발지역", "교통안전지수"], default="사고다발지역", required=True, key=f"{key}_source",
        )
    with view_col:
        view = st.segmented_control(
            "보기", ["지도", "표", "그래프"], default="지도", required=True, key=f"{key}_view",
        )
    region_keyword = st.text_input(
        "내 지역 찾기", placeholder="시도 또는 시군구 · 예: 수원, 서울 종로", key=f"{key}_nearby",
    )
    if source == "사고다발지역":
        show_accidents(view, f"{key}_hotspots", region_keyword)
    else:
        show_safety_index(view, f"{key}_index", region_keyword)
