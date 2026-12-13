from __future__ import annotations

import json
from base64 import b64encode
from collections.abc import Sequence
from html import escape
from pathlib import Path
from urllib.request import urlopen

import pandas as pd
import pydeck as pdk
import streamlit as st
from pydeck.bindings.map_styles import CARTO_DARK, CARTO_LIGHT
from pyproj import Transformer
from shapely import from_wkt, transform
from shapely.geometry import mapping
from streamlit.delta_generator import DeltaGenerator

from database import load_data
from ui_components import FILTER_WIDTH, field_details, filter_bar, filter_choice, match_choice, match_text, show_table, sort_rows

# 시군구 경계 파일과 교통안전지수 자료의 표시 기준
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
GRADE_LABELS = {"A": "진한 청록", "B": "연한 청록", "C": "노랑", "D": "주황", "E": "진한 주황"}
LOCATION_COLUMNS = {"province": "시도", "district": "시군구", "location": "사고 지점"}
ACCIDENT_COLUMNS = {"accidents": "사고", "casualties": "사상자", "deaths": "사망", "serious": "중상", "minor": "경상"}
ACCIDENT_MEASURES = {"사고 건수 (건)": "accident_count", "사망자 (명)": "death_count", "부상자 (명)": "injury_count"}
ROAD_COORDINATES = Transformer.from_crs(5179, 4326, always_xy=True)
ROAD_RISK_BANDS = (
    (100, (222, 165, 12), "100 미만"),
    (150, (233, 117, 23), "100 이상 ~ 150 미만"),
    (250, (211, 76, 46), "150 이상 ~ 250 미만"),
    (500, (178, 45, 65), "250 이상 ~ 500 미만"),
    (float("inf"), (113, 33, 103), "500 이상"),
)


# 파일 수정 시각 기준 행정구역 경계 캐시 갱신
@st.cache_data(show_spinner=False)
def load_boundaries(path: Path, modified_at: int) -> list[dict]:
    with path.open(encoding="utf-8") as file:
        return json.load(file)["features"]


def boundaries() -> list[dict]:
    if BOUNDARY_FILE.is_file():
        return load_boundaries(BOUNDARY_FILE, BOUNDARY_FILE.stat().st_mtime_ns)
    return []


# 화면 테마별 CARTO 배경 지도 선택과 서해 표기 교체
@st.cache_data(ttl=600, show_spinner=False)
def traffic_basemap(theme: str) -> str:
    style_url = CARTO_DARK if theme == "dark" else CARTO_LIGHT
    try:
        with urlopen(style_url, timeout=3) as response:
            style = json.load(response)
    except (OSError, ValueError):
        return style_url

    aliases = ["황해", "조선서해", "황해 / 조선서해", "Yellow Sea", "黄海", "黃海"]
    # 동일 해역의 여러 현지 명칭을 담는 CARTO 표기 필드 확인
    is_west_sea = ["any", *(
        ["match", ["get", field], aliases, True, False]
        for field in ("name", "name2", "name3", "name:ko", "name:en")
    )]
    for layer in style["layers"]:
        if layer["id"] in {"watername_sea", "watername_ocean"}:
            layout = layer["layout"]
            layout["text-field"] = ["case", is_west_sea, "대한민국 서해", layout["text-field"]]

    encoded = b64encode(json.dumps(style, ensure_ascii=False, separators=(",", ":")).encode()).decode("ascii")
    return f"data:application/json;base64,{encoded}"


# 시도 약칭과 부산진구 표기 통일
def normalize_regions(data: pd.DataFrame) -> pd.DataFrame:
    data = data.copy()
    data["province"] = data["province"].fillna("미분류").str.strip().replace(PROVINCES)
    data["district"] = data["district"].fillna("미분류").str.strip()
    data.loc[data["province"].eq("부산광역시") & data["district"].eq("진구"), "district"] = "부산진구"
    data["region"] = data["province"].str.cat(data["district"], sep=" ")
    return data


def region_filter(data: pd.DataFrame, key: str, keyword: str) -> pd.DataFrame:
    data = match_text(data, keyword, ["region"])
    province = filter_choice("시도", data["province"], f"{key}_province")
    data = match_choice(data, "province", province)
    district = filter_choice("시군구", data["district"], f"{key}_district_{province}")
    return match_choice(data, "district", district)


# 좌표 범위에 맞춘 지도 중심과 초기 확대 수준 계산
def map_view(points: Sequence[Sequence[float]]) -> pdk.ViewState:
    if len(points) == 1:
        longitude, latitude = points[0]
        return pdk.ViewState(longitude=longitude, latitude=latitude, zoom=13)
    view = pdk.data_utils.compute_view(points)
    longitudes, latitudes = zip(*points)
    view.longitude = (min(longitudes) + max(longitudes)) / 2
    view.latitude = (min(latitudes) + max(latitudes)) / 2
    view.zoom = min(view.zoom - 0.65, 12)
    return view


# 유효 좌표를 가진 사고 지점 표시와 사고 건수·사망 여부 시각화
def show_accident_map(data: pd.DataFrame, key: str, region: tuple[str, str] | None = None) -> None:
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
    features = boundaries()
    if region is not None:
        features = [feature for feature in features
                    if (feature["properties"]["province"], feature["properties"]["district"]) == region]
    area_outlines = pdk.Layer(
        "GeoJsonLayer", {"type": "FeatureCollection", "features": features}, id="district-outlines",
        filled=False, get_line_color=[155, 155, 165, 130], line_width_min_pixels=1, pickable=False,
    )
    st.caption("원 크기는 사고건수, 주황색은 사망자가 기록된 지점을 나타냅니다.")
    st.pydeck_chart(
        pdk.Deck(
            layers=[area_outlines, layer], map_style=traffic_basemap(st.context.theme.type),
            initial_view_state=map_view(located[["longitude", "latitude"]].values.tolist()),
            tooltip={"text": "{region}\n{location}\n사고 {accidents}건 · 사망 {deaths}명 · 중상 {serious}명"},
        ),
        key=f"{key}_map", height=500, alt="사고다발지역과 해당 지점의 사고건수 지도",
    )


def show_accident_detail(row: pd.Series) -> None:
    st.subheader(row["location"], anchor=False)
    field_details(row, {**LOCATION_COLUMNS, **ACCIDENT_COLUMNS, "reported": "부상신고", "year": "기준 연도"})


def accident_hotspots(year: int) -> pd.DataFrame:
    data = load_data("hotspots", (year,)).set_index("id")
    if data.empty:
        return normalize_regions(data)
    # 행정구역 정보가 비어 있는 행에 원본 지역명 적용
    source_region = data["source_region_name"].fillna("").str.strip().str.replace(r"\d+$", "", regex=True)
    fallback = source_region.str.partition(" ")
    data["province"] = data["province"].fillna(fallback[0].replace("", None))
    data["district"] = data["district"].fillna(fallback[2].str.strip().replace("", None))
    return normalize_regions(data)


# 연도·지역 조건에 따른 사고다발지역 지도·표·그래프 표시
def show_accidents(view: str, key: str, region_keyword: str, filters: DeltaGenerator) -> None:
    years = load_data("hotspot_years")["year"].tolist()
    if not years:
        st.info("사고다발지역 자료가 없습니다.")
        return
    with filters:
        year = st.selectbox("사고 연도", years, key=f"{key}_year", width=FILTER_WIDTH)
        data = region_filter(accident_hotspots(year), key, region_keyword)
    st.caption(f"{year}년 · 사고다발지역 지점 {len(data):,}곳")
    if data.empty:
        st.info("선택한 지역의 사고다발 지점이 없습니다.")
    elif view == "지도":
        show_accident_map(data, key)
    elif view == "표":
        with filters:
            data, column, ascending = sort_rows(data, {"사고건수": "accidents", "사상자수": "casualties", "사망자수": "deaths"}, key)
        show_table(
            data, {**LOCATION_COLUMNS, **ACCIDENT_COLUMNS}, key, show_accident_detail,
            view_help="사고 지점과 피해 현황을 볼 수 있어요.",
            sort_column=column, ascending=ascending, unit="곳",
        )
    else:
        # 검색 결과 전체의 시군구별 사고 건수 합계와 세로 스크롤 배치
        chart = data.groupby("region", as_index=False)["accidents"].sum()
        chart = chart.sort_values("accidents", ascending=False, kind="stable")
        height = max(180, 56 + 28 * len(chart))
        st.caption(f"사고다발 지점에 기록된 사고건수 합계 · {len(chart):,}개 시군구")
        if height > 460:
            st.caption("그래프 안에서 아래로 스크롤해 나머지 시군구를 확인할 수 있어요.")
        with st.container(height=min(height + 42, 460), border=True, autoscroll=False):
            st.bar_chart(
                chart, x="region", y="accidents", x_label="시군구", y_label="사고건수",
                sort=False, horizontal=True, height=height,
            )


# 지도 영역 색을 기준으로 등급별 범례 색상 구성
def show_index_legend() -> None:
    items = []
    for grade, label in GRADE_LABELS.items():
        red, green, blue, _ = GRADE_COLORS[grade]
        items.append(f'<li style="--grade-color:rgb({red}, {green}, {blue})">{grade} {label}</li>')
    contrast = "white" if st.context.theme.type == "dark" else "black"
    with st.container(border=True):
        st.html(f"""
        <style>
            .traffic-grade-legend {{
                display: flex;
                flex-wrap: wrap;
                gap: 0.35rem 1.25rem;
                margin: 0;
                padding: 0;
                list-style: none;
                font-weight: 700;
            }}
            .traffic-grade-legend li {{
                color: color-mix(in srgb, var(--grade-color) 53%, {contrast});
            }}
            .traffic-grade-legend li::before {{
                content: "";
                display: inline-block;
                width: 0.65em;
                height: 0.65em;
                margin-inline-end: 0.4em;
                border-radius: 50%;
                background-color: var(--grade-color);
            }}
        </style>
        <ul class="traffic-grade-legend" role="list" aria-label="교통안전지수 등급 범례">{"".join(items)}</ul>
        """)


# 시군구 경계와 선택 평가 영역의 점수·등급 연결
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
    show_index_legend()
    st.caption(f"행정구역 경계 · SGIS 2024년 6월 · 연결 지역 {len(features):,}/{len(regions):,}곳")
    layer = pdk.Layer(
        "GeoJsonLayer", {"type": "FeatureCollection", "features": features}, id="traffic-safety-index",
        get_fill_color="properties.color", get_line_color=[249, 246, 252], line_width_min_pixels=1,
        pickable=True, auto_highlight=True,
    )
    st.pydeck_chart(
        pdk.Deck(
            layers=[layer], map_style=traffic_basemap(st.context.theme.type), initial_view_state=map_view(bounds),
            tooltip={"text": "{region}\n{group} · {grade}등급\n점수 {score}"},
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


# 평가 점수순 막대와 가로 스크롤 표시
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


# 연도·평가 영역·지역별 교통안전지수 조회
def show_safety_index(view: str, key: str, region_keyword: str, filters: DeltaGenerator) -> None:
    data = load_data("safety_index")
    if data.empty:
        st.info("교통안전지수 자료가 없습니다.")
        return
    with filters:
        year = st.selectbox(
            "지수 연도", sorted(data["year"].unique(), reverse=True), key=f"{key}_year", width=FILTER_WIDTH,
        )
        measure = st.selectbox("평가 영역", list(INDEX_MEASURES), key=f"{key}_measure", width=FILTER_WIDTH)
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
        with filters:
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


def show_local_accident_charts(region: tuple[str, str], year: int, annual: pd.DataFrame) -> None:
    charts = st.grid(2, min_column_width=330, vertical_alignment="top")
    with charts.cell(), st.container(border=True):
        st.subheader("시간대별 사고·사망·부상", anchor=False)
        hourly = load_data("local_hourly_accidents", (*region, year))
        if hourly.empty:
            st.info(f"{year}년 시간대별 집계가 없습니다.")
        else:
            hourly["시간대"] = [f"{hour:02d}~{hour + 2:02d}시" for hour in hourly["start_hour"]]
            labels = {"accident_count": "사고(건)", "death_count": "사망(명)", "injury_count": "부상(명)"}
            st.line_chart(hourly.rename(columns=labels), x="시간대", y=list(labels.values()), y_label="건수·인원")
    with charts.cell(), st.container(border=True):
        if annual.empty:
            st.subheader("연간 부상자 추이", anchor=False)
            totals = load_data("local_annual_injury_totals", region)
            if totals.empty:
                st.info("이 지역의 연간 부상 집계가 없습니다.")
            else:
                totals["연도"] = totals["year"].astype(str)
                st.line_chart(totals, x="연도", y="injury_count", y_label="부상자 (명)")
                st.caption("시간대별 사고 통계의 부상자 수를 연도별로 합산했습니다.")
        else:
            st.subheader("연간 중상·경상 추이", anchor=False)
            annual["연도"] = annual["year"].astype(str)
            labels = {"serious_injury_count": "중상", "minor_injury_count": "경상"}
            st.line_chart(annual.rename(columns=labels), x="연도", y=list(labels.values()), y_label="인원(명)")


def show_local_road_shapes(parameters: tuple[str, str, int], key: str) -> None:
    st.subheader("도로 형태별 사고·사망·부상", anchor=False)
    data = load_data("local_road_shape_accidents", parameters)
    if data.empty:
        st.info("선택한 지역과 연도의 도로 형태별 통계가 없습니다.")
        return

    with filter_bar():
        overview = "대분류 전체"
        group = st.selectbox("도로 형태", [overview, *data["road_shape_group"].unique()], key=f"{key}_shape_group")
        measure = st.selectbox("지표", list(ACCIDENT_MEASURES), key=f"{key}_shape_measure")
    column = ACCIDENT_MEASURES[measure]
    category = "road_shape_group"
    if group == overview:
        data = data.groupby(category, as_index=False)[column].sum()
    else:
        data = data[data[category].eq(group)]
        category = "road_shape"
    st.bar_chart(data, x=category, y=column, x_label="도로 형태", y_label=measure, horizontal=True, sort=f"-{column}")


def show_local_vehicle_types(parameters: tuple[str, str, int], key: str) -> None:
    st.subheader("가해 차종별 사고", anchor=False)
    data = load_data("local_vehicle_type_accidents", parameters)
    if data.empty:
        st.info("선택한 지역과 연도의 가해 차종별 통계가 없습니다.")
        return

    counts = data["accident_count"]
    total = counts.sum()
    count_label, share_label = "사고 건수 (건)", "사고 구성비 (%)"
    measure = st.segmented_control(
        "가해 차종 통계 지표", [count_label, share_label], default=count_label, required=True,
        key=f"{key}_vehicle_measure", label_visibility="collapsed",
    )
    column = "accident_count"
    if measure == share_label:
        if not total:
            st.info("집계된 사고가 없어 구성비를 계산할 수 없습니다.")
            return
        column = "accident_share"
        data[column] = counts.div(total).mul(100).round(2)
    st.caption(f"선택 지역·연도 전체 사고 {total:,}건 기준")
    st.bar_chart(data, x="at_fault_vehicle_type", y=column, x_label="가해 차종", y_label=measure,
                 horizontal=True, sort=f"-{column}")


def show_district_accident_stats(parameters: tuple[str, str, int], key: str) -> None:
    with st.expander("기상·노면·연령대·차량용도별 상세 통계"):
        axis = st.selectbox("분류 기준", ["기상", "노면", "연령대", "차량용도"], key=f"{key}_district_axis",
                            width=FILTER_WIDTH)
        data = load_data("local_district_accident_stats", (*parameters, axis))
        if data.empty:
            st.info(f"선택한 지역과 연도의 {axis}별 통계가 없습니다.")
            return
        st.dataframe(data, hide_index=True, column_config={
            "category": axis, **{column: label for label, column in ACCIDENT_MEASURES.items()},
        })


def show_local_safety(key: str) -> None:
    regions = load_data("traffic_regions")
    if regions.empty:
        st.info("조회할 시군구가 없습니다.")
        return
    display = normalize_regions(regions)
    provinces = dict(zip(regions["province"], display["province"]))
    with filter_bar():
        province = st.selectbox("시도", list(provinces), format_func=provinces.__getitem__, key=f"{key}_province",
                                width=FILTER_WIDTH)
        selected_province = regions["province"].eq(province)
        districts = dict(zip(regions.loc[selected_province, "district"], display.loc[selected_province, "district"]))
        district = st.selectbox("시군구", list(districts), format_func=districts.__getitem__, key=f"{key}_district_{province}",
                                width=FILTER_WIDTH)
        region = (province, district)
        annual = load_data("local_injury_trend", region)
        years = sorted(set(load_data("local_traffic_years", region)["year"]) | set(annual["year"]), reverse=True)
        year = st.selectbox("연도", years, key=f"{key}_year_{province}_{district}", width=FILTER_WIDTH)
    if year is None:
        st.info("이 지역의 교통안전 자료가 없습니다.")
        return

    display_region = (provinces[province], districts[district])
    show_local_accident_charts(region, year, annual)
    parameters = (*region, year)
    breakdowns = st.grid(2, min_column_width=330, vertical_alignment="top")
    with breakdowns.cell(), st.container(border=True):
        show_local_road_shapes(parameters, key)
    with breakdowns.cell(), st.container(border=True):
        show_local_vehicle_types(parameters, key)
    show_district_accident_stats(parameters, key)

    with st.container(border=True):
        st.subheader("사고다발지점 지도", anchor=False)
        hotspots = accident_hotspots(year)
        hotspots = hotspots[hotspots["province"].eq(display_region[0]) & hotspots["district"].eq(display_region[1])]
        if hotspots.empty:
            st.info(f"{year}년에 이 지역에서 공표된 사고다발지점이 없습니다.")
        else:
            st.caption(f"{year}년 · 사고다발지역 지점 {len(hotspots):,}곳")
            show_accident_map(hotspots, key, display_region)

    with st.container(border=True):
        st.subheader("지역 교통안전지수", anchor=False)
        index = normalize_regions(load_data("safety_index"))
        index = index[index["year"].eq(year) & index["province"].eq(display_region[0])
                      & index["district"].eq(display_region[1])]
        if index.empty:
            st.info(f"{year}년 교통안전지수 자료가 없습니다.")
        else:
            show_index_detail(index.iloc[0])


def accident_periods(data: pd.DataFrame) -> dict[int, str]:
    return {row.period_id: f"{row.start_year}년" if row.start_year == row.end_year
            else f"{row.start_year}~{row.end_year}년" for row in data.itertuples()}


def show_novice_accidents(key: str) -> None:
    data = load_data("novice_accident_patterns")
    if data.empty:
        st.info("초보운전자 사고 집계 자료가 없습니다.")
        return
    periods = accident_periods(data)
    period = next(iter(periods))
    if len(periods) > 1:
        period = st.selectbox("집계 기간", list(periods), format_func=periods.__getitem__, key=f"{key}_period",
                              width=FILTER_WIDTH)
    st.caption(f"전국 · {periods[period]} 집계 · 운전경력 1년 미만")
    data = data[data["period_id"].eq(period)]
    fields = {"gender": "성별", "time_slot": "시간대", "vehicle_type": "차종", "road_shape": "도로형태"}
    with filter_bar():
        choices = {field: filter_choice(label, data[field], f"{key}_{field}_{period}")
                   for field, label in fields.items()}
    for field, choice in choices.items():
        data = match_choice(data, field, choice)
    st.metric("조회된 사고 건수", f"{data['accident_count'].sum():,}건")
    if data.empty:
        st.info("선택한 조건에 해당하는 사고 집계 자료가 없습니다.")
    else:
        by_hour = data.groupby("time_slot", as_index=False)["accident_count"].sum()
        st.bar_chart(by_hour, x="time_slot", y="accident_count", x_label="시간대", y_label="사고 건수")


def show_national_accident_cross_stats(key: str) -> None:
    data = load_data("national_accident_cross_stats")
    if data.empty:
        st.info("전국 사고 교차 통계가 없습니다.")
        return

    with filter_bar():
        combination = st.selectbox("비교 항목", sorted(data["aggregation_type"].unique()), key=f"{key}_combination")
        data = data[data["aggregation_type"].eq(combination)]
        year = st.selectbox("연도", data["year"].unique(), key=f"{key}_cross_year_{combination}", width=FILTER_WIDTH)
    data = data[data["year"].eq(year)]
    axis_a, axis_b = data.iloc[0][["category_axis_a", "category_axis_b"]]
    axis_a = "운전 경력" if axis_a == "경력" else axis_a
    order_a = data.sort_values(["sort_a", "category_a"])["category_a"].unique().tolist()
    order_b = data.sort_values(["sort_b", "category_b"])["category_b"].unique().tolist()
    st.caption(f"전국 · {year}년 · 색이 진할수록 사고 건수가 많습니다.")
    st.vega_lite_chart(data[["category_a", "category_b", "accident_count"]], {
        "description": f"{year}년 전국 {axis_a}와 {axis_b}별 교통사고 건수",
        "mark": {"type": "rect", "stroke": "white", "strokeWidth": 0.5},
        "height": {"step": 23},
        "encoding": {
            "x": {"field": "category_b", "type": "ordinal", "title": axis_b, "sort": order_b,
                  "axis": {"labelAngle": -45}},
            "y": {"field": "category_a", "type": "ordinal", "title": axis_a, "sort": order_a,
                  "axis": {"labelLimit": 220}},
            "color": {"field": "accident_count", "type": "quantitative", "title": "사고 건수 (건)",
                      "scale": {"scheme": "blues", "zero": True}},
            "tooltip": [
                {"field": "category_a", "type": "nominal", "title": axis_a},
                {"field": "category_b", "type": "nominal", "title": axis_b},
                {"field": "accident_count", "type": "quantitative", "title": "사고 건수 (건)", "format": ",d"},
            ],
        },
    }, width="stretch")


def show_accident_patterns(key: str) -> None:
    view = st.segmented_control(
        "사고 패턴 보기", ["운전 경력 1년 미만", "전국 교차 통계"], default="운전 경력 1년 미만", required=True,
        key=f"{key}_pattern_view",
    )
    if view == "운전 경력 1년 미만":
        show_novice_accidents(key)
    else:
        show_national_accident_cross_stats(key)


def road_vertices(geometry: dict) -> list[tuple[float, float]]:
    coordinates = geometry["coordinates"]
    if geometry["type"] == "LineString":
        return list(coordinates)
    return [point for part in coordinates for point in part]


def road_risk_features(roads: pd.DataFrame) -> tuple[list[dict], list[tuple[float, float]]]:
    features, points = [], []
    for road in roads.itertuples(index=False):
        if pd.isna(road.geometry_wkt):
            continue

        shape = from_wkt(road.geometry_wkt, on_invalid="ignore")
        if shape is None or shape.is_empty or shape.geom_type not in {"LineString", "MultiLineString"}:
            continue

        geometry = mapping(transform(shape, ROAD_COORDINATES.transform, interleaved=False))
        vertices = road_vertices(geometry)
        if not all(-180 <= lon <= 180 and -90 <= lat <= 90 for lon, lat in vertices):
            continue
        color = next(color for upper, color, _ in ROAD_RISK_BANDS if road.road_risk_index < upper)
        features.append({
            "type": "Feature", "geometry": geometry,
            "properties": {
                "rank": road.rank, "segment": road.segment_link_id, "color": color,
                "risk": f"{road.road_risk_index:,.4f}", "accidents": f"{road.accident_count:,}",
            },
        })
        points.extend(vertices)
    return features, points


def show_road_risk_map(roads: pd.DataFrame, key: str, year: int) -> None:
    features, points = road_risk_features(roads)
    if not features:
        st.info("지도에 표시할 도로구간 선형이 없습니다.")
        return

    legend = "".join(
        f'<li><span aria-hidden="true" style="background:rgb{color}"></span>{label}</li>'
        for _, color, label in ROAD_RISK_BANDS
    )
    st.caption(f"{year}년 · 위험도 상위 {len(roads):,}개 도로구간 중 {len(features):,}개 표시")
    st.html(f"""
        <style>
            .road-risk-legend {{ display: flex; flex-wrap: wrap; align-items: center; gap: .35rem 1rem; }}
            .road-risk-legend ul {{ display: flex; flex-wrap: wrap; gap: .35rem 1rem; padding: 0;
                margin: 0; list-style: none; }}
            .road-risk-legend li {{ display: inline-flex; align-items: center; gap: .35rem; }}
            .road-risk-legend li span {{ display: inline-block; width: 1.4rem; height: .3rem;
                border-radius: .2rem; }}
        </style>
        <div class="road-risk-legend">
            <strong>위험도지수</strong><ul aria-label="위험도지수 색상 범례">{legend}</ul>
        </div>
    """)
    data = {"type": "FeatureCollection", "features": features}
    outline = pdk.Layer(
        "GeoJsonLayer", data, id="road-risk-outline", get_line_color=[255, 255, 255, 210],
        get_line_width=8, line_width_units=pdk.types.String("pixels"),
        line_cap_rounded=True, line_joint_rounded=True, filled=False, pickable=False,
    )
    segments = pdk.Layer(
        "GeoJsonLayer", data, id="road-risk-segments", get_line_color="properties.color",
        get_line_width=5, line_width_units=pdk.types.String("pixels"),
        line_cap_rounded=True, line_joint_rounded=True, filled=False, pickable=True,
    )
    st.pydeck_chart(
        pdk.Deck(
            layers=[outline, segments], map_style=traffic_basemap(st.context.theme.type),
            initial_view_state=map_view(points),
            tooltip={"text": "{rank}위 · {segment}\n위험도지수 {risk}\n사고 {accidents}건"},
        ),
        key=f"{key}_road_risk_map_{year}", height=520,
        alt="위험도지수에 따라 색으로 구분한 도로구간 지도",
    )


def show_road_risk(key: str) -> None:
    years = load_data("road_risk_years")["year"].tolist()
    if not years:
        st.info("도로구간 위험도 자료가 없습니다.")
        return
    with filter_bar():
        year = st.selectbox("연도", years, key=f"{key}_year", width=FILTER_WIDTH)
    roads = load_data("road_risk_ranking", (year,))
    if roads.empty:
        st.info(f"{year}년 도로구간 위험도 자료가 없습니다.")
        return

    roads.insert(0, "rank", range(1, len(roads) + 1))
    show_road_risk_map(roads, key, year)


def show_province_period_accident_stats(key: str) -> None:
    data = load_data("province_period_accident_stats")
    if data.empty:
        st.info("시도별 중대사고 집계 자료가 없습니다.")
        return

    periods = accident_periods(data)
    period = st.selectbox("집계 기간", list(periods), format_func=periods.__getitem__, key=f"{key}_province_period",
                          width=FILTER_WIDTH)
    st.caption(f"{periods[period]} 누적 집계 · 중대사고 건수 내림차순")
    data = data.loc[data["period_id"].eq(period)].drop(columns=["period_id", "start_year", "end_year"])
    data["province"] = data["province"].replace(PROVINCES)
    st.dataframe(data, hide_index=True, column_config={
        "province": "시도", "accident_count": "사고 (건)", "major_accident_count": "중대사고 (건)",
        "serious_passenger_accident_count": "중대 여객사고 (건)", "serious_freight_accident_count": "중대 화물사고 (건)",
        "death_count": "사망자 (명)",
    })


# 전국 자료의 보기 방식과 지역 검색
def regional_view_filters(key: str) -> tuple[str, str, DeltaGenerator]:
    with filter_bar():
        view = st.segmented_control(
            "보기", ["지도", "표", "그래프"], default="지도", required=True, key=f"{key}_view",
        )
    filters = filter_bar()
    region_keyword = filters.text_input(
        "내 지역 찾기", placeholder="시도 또는 시군구 · 예: 수원, 서울 종로", key=f"{key}_nearby", width=320,
    )
    return view, region_keyword, filters


def show_accident_regions(key: str) -> None:
    with st.container(border=True):
        st.subheader("사고다발지역", anchor=False)
        view, region_keyword, filters = regional_view_filters(key)
        show_accidents(view, f"{key}_hotspots", region_keyword, filters)
    with st.container(border=True):
        st.subheader("시도별 중대사고", anchor=False)
        show_province_period_accident_stats(key)


def show_traffic_safety_index(key: str) -> None:
    view, region_keyword, filters = regional_view_filters(key)
    show_safety_index(view, f"{key}_index", region_keyword, filters)
