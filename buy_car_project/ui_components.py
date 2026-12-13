from __future__ import annotations

from collections.abc import Callable
from math import ceil

import pandas as pd
import streamlit as st
from streamlit.delta_generator import DeltaGenerator

# 공통 필터의 전체 항목과 기본 너비
ALL = "전체"
FILTER_WIDTH = 145


# 공통 버튼의 색상·상태와 로고 버튼의 표시 방식 적용
def apply_button_styles() -> None:
    st.html("""
    <style>
        [data-testid="stMain"] :is(
            [data-testid^="stBaseButton-"], [data-testid^="stBaseLinkButton-"],
            button[data-variant]:is([role="radio"], [role="checkbox"]),
            button[data-testid^="stNumberInputStep"],
            button[data-testid="stElementToolbarButton"], button[data-testid="stDeckGlJsonChartZoomButton"],
            [data-testid="stExpander"] summary
        ) {
            --button-accent: var(--st-primary-color, #9B4527);
            --button-tint: color-mix(in srgb, var(--button-accent) 10%, transparent);
            background-color: transparent;
            border: 1px solid var(--button-accent);
            color: var(--button-accent);

            &:is(:hover, :active, [aria-checked="true"], [data-testid="stBaseButton-primary"]) {
                background-color: var(--button-tint);
                border-color: var(--button-accent);
                color: var(--button-accent);
            }
            &:is([aria-checked="true"], [data-testid="stBaseButton-primary"]) {
                box-shadow: inset 0 0 0 1px var(--button-accent);
            }
            &:focus-visible {
                outline: 2px solid var(--button-accent);
                outline-offset: 2px;
            }
            &:disabled {
                opacity: 0.55;
            }
        }
        [data-testid="stMain"] button[data-variant^="pills"] {
            border-radius: 0.25rem;
        }
        .st-key-site_brand {
            overflow: clip;
        }
        .st-key-site_logo {
            position: relative;
        }
        .st-key-site_logo img {
            aspect-ratio: 3 / 1;
        }
        .st-key-site_logo [data-testid="stElementToolbar"] {
            display: none;
        }
        .st-key-site_logo_home {
            position: absolute;
            inset: 0;
            z-index: 1;
        }
        .st-key-site_logo_home [data-testid="stButton"],
        .st-key-site_logo_home button {
            height: 100%;
        }
        [data-testid="stMain"] .st-key-site_logo_home button[data-testid="stBaseButton-tertiary"] {
            min-height: 0;
            padding: 0;
            border: 0;

            &:focus-visible {
                outline-offset: -2px;
            }
        }
        .st-key-site_logo_home [data-testid="stMarkdownContainer"] {
            position: absolute;
            width: 1px;
            height: 1px;
            overflow: hidden;
            clip-path: inset(50%);
            white-space: nowrap;
        }
    </style>
    """)


def filter_bar() -> DeltaGenerator:
    return st.container(horizontal=True, vertical_alignment="bottom", gap="xsmall")


# 누락값을 제외한 선택 항목 구성과 다중 표기 분리
def filter_choice(label: str, data: pd.Series, key: str, *, multiple_labels: bool = False) -> str:
    values = data.dropna().astype(str)
    if multiple_labels:
        values = values.str.split(" / ").explode()
    return st.selectbox(label, [ALL, *sorted(set(values) - {"", ALL})], key=key, width=FILTER_WIDTH)


def match_choice(data: pd.DataFrame, column: str, value: str, *, multiple_labels: bool = False) -> pd.DataFrame:
    if value == ALL:
        return data
    if multiple_labels:
        return data[data[column].fillna("").str.split(" / ").map(lambda labels: value in labels)]
    return data[data[column].eq(value)]


# 여러 필드에 걸쳐 입력한 모든 검색어가 포함된 행 선택
def match_text(data: pd.DataFrame, text: str, fields: list[str]) -> pd.DataFrame:
    terms = text.casefold().split()
    if not terms or data.empty:
        return data
    values = data[fields].astype("string").fillna("")
    searchable = values[fields[0]]
    for field in fields[1:]:
        searchable = searchable.str.cat(values[field], sep=" ")
    searchable = searchable.str.casefold()
    for term in terms:
        data = data[searchable.loc[data.index].str.contains(term, regex=False)]
    return data


# 선택한 기준과 방향에 따른 안정 정렬 및 누락값 하단 배치
def sort_rows(
    data: pd.DataFrame, choices: dict[str, str], key: str, *, ascending: bool = False,
) -> tuple[pd.DataFrame, str, bool]:
    label = st.selectbox("정렬 기준", list(choices), key=f"{key}_sort", width=FILTER_WIDTH)
    order = st.segmented_control(
        "정렬 방향", ["오름차순", "내림차순"], default="오름차순" if ascending else "내림차순",
        required=True, key=f"{key}_direction",
    )
    column = choices[label]
    asc = order == "오름차순"
    return data.sort_values(column, ascending=asc, kind="stable", na_position="last"), column, asc


def page_slice(data: pd.DataFrame, key: str, *, size: int) -> pd.DataFrame:
    pages = ceil(len(data) / size)
    if pages <= 1:
        return data
    # 자료 구분과 총 페이지 수에 따른 페이지 번호 저장
    state_key = f"{key}_page_{pages}"
    controls = st.columns([2, 1, 1], vertical_alignment="center")
    controls[0].caption(f"{st.session_state.get(state_key, 1)} / {pages} 페이지")
    controls[1].button(
        "이전", key=f"{state_key}_previous", disabled=st.session_state.get(state_key, 1) <= 1,
        on_click=step_page, args=(state_key, -1), width="stretch",
    )
    controls[2].button(
        "다음", key=f"{state_key}_next", disabled=st.session_state.get(state_key, 1) >= pages,
        on_click=step_page, args=(state_key, 1), width="stretch",
    )
    start = (st.session_state.get(state_key, 1) - 1) * size
    return data.iloc[start:start + size]


def step_page(key: str, step: int) -> None:
    st.session_state[key] = st.session_state.get(key, 1) + step


# 유효한 값이 있는 상세 항목만 표시
def field_details(row: pd.Series, fields: dict[str, str]) -> None:
    for field, label in fields.items():
        value = row[field]
        if pd.notna(value) and value != "":
            formatted = f"{value:,}".removesuffix(".0") if pd.api.types.is_number(value) else str(value)
            st.text(f"{label} · {formatted}")


def source_link(url: str | None, label: str = "출처 원문 보기") -> None:
    if isinstance(url, str) and url.startswith(("https://", "http://")):
        st.link_button(label, url)


def integer_columns(data: pd.DataFrame) -> dict:
    return {column: st.column_config.NumberColumn(format="%.0f") for column in data.select_dtypes(include="number")}


# 검색 결과와 행별 상세 보기 동작을 제공하는 공통 표
def show_table(
    data: pd.DataFrame, labels: dict[str, str], key: str, detail: Callable[[pd.Series], None],
    *, view_help: str, sort_column: str = "", ascending: bool = False, unit: str = "건",
    row_action: tuple[str, Callable[[pd.Series], None]] | None = None,
    number_formats: dict[str, str] | None = None,
) -> None:
    if data.empty:
        st.info("선택한 조건에 맞는 자료가 없어요.")
        return

    # View 안내와 전체 결과 수를 같은 줄의 별도 상자로 표시
    with st.container(horizontal=True, wrap=False, vertical_alignment="center", gap="xsmall"):
        with st.container(border=True):
            st.markdown(f"**View를 누르면 {view_help}**")
        with st.container(width="content", border=True):
            st.caption(f"{len(data):,}{unit}")
    visible = page_slice(data, key, size=100)
    view_key, selected_key = f"{key}_view", f"{key}_selected_id"

    # 현재 페이지 기준 클릭 위치를 원본 행으로 변환
    def clicked_row(widget_key: str) -> pd.Series | None:
        click = st.session_state.get(widget_key)
        if click and 0 <= click["row"] < len(visible):
            return visible.iloc[click["row"]]
        return None

    def select_detail() -> None:
        row = clicked_row(view_key)
        if row is not None:
            st.session_state[selected_key] = row.name

    # 필터에 남아 있는 선택 행의 상세 정보만 표시
    selected = st.session_state.get(selected_key)
    if selected in data.index:
        table_slot, detail_slot = st.columns([3, 2], gap="medium")
        with detail_slot, st.container(border=True):
            with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
                st.subheader("상세 정보", anchor=False, width="content")
                st.button(
                    "상세 접기", icon=":material/close:", key=f"{key}_close",
                    on_click=st.session_state.pop, args=(selected_key, None),
                )
            detail(data.loc[selected])
    else:
        table_slot = st.container()

    table = visible[list(labels)].rename(columns=labels).copy()
    table.insert(0, "상세 보기", "View")
    config = {
        **integer_columns(table),
        **{labels[field]: st.column_config.NumberColumn(format=fmt) for field, fmt in (number_formats or {}).items()},
        "상세 보기": st.column_config.ButtonColumn(
            "상세 보기", type="primary", pinned=True, on_click=select_detail, key=view_key,
        ),
    }
    if row_action is not None:
        field, action = row_action
        action_key = f"{key}_row_action"

        def run_action() -> None:
            row = clicked_row(action_key)
            if row is not None and pd.notna(row[field]):
                action(row)

        config[labels[field]] = st.column_config.ButtonColumn(
            labels[field], type="secondary", pinned=True, on_click=run_action, key=action_key,
        )
    styled = table
    # 수치 정렬 열의 상대 순위에 따른 셀 강조
    if sort_column in labels and pd.api.types.is_numeric_dtype(data[sort_column]):
        label = labels[sort_column]
        strength = data[sort_column].rank(method="dense", pct=True, ascending=not ascending)
        styles = strength.reindex(table.index).fillna(0).map(
            lambda value: f"background-color: rgba(217, 126, 86, {value * 0.30:.3f})"
        )
        styled = table.style.apply(lambda _: styles, subset=[label])
    with table_slot:
        row_height = 44
        st.dataframe(
            styled, hide_index=True, row_height=row_height, height=min(470, row_height * len(table) + 46),
            key=f"{key}_table", column_config=config,
        )
