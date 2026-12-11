from __future__ import annotations

from collections.abc import Callable
from math import ceil

import pandas as pd
import streamlit as st

ALL = "전체"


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
    </style>
    """)


def filter_choice(label: str, data: pd.Series, key: str, *, multiple_labels: bool = False) -> str:
    values = data.dropna().astype(str)
    if multiple_labels:
        values = values.str.split(" / ").explode()
    return st.selectbox(label, [ALL, *sorted(set(values) - {"", ALL})], key=key)


def match_choice(data: pd.DataFrame, column: str, value: str, *, multiple_labels: bool = False) -> pd.DataFrame:
    if value == ALL:
        return data
    if multiple_labels:
        return data[data[column].fillna("").str.split(" / ").map(lambda labels: value in labels)]
    return data[data[column].eq(value)]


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


def sort_rows(
    data: pd.DataFrame, choices: dict[str, str], key: str, *, ascending: bool = False,
) -> tuple[pd.DataFrame, str, bool]:
    by, direction = st.columns([2, 3], vertical_alignment="bottom")
    with by:
        label = st.selectbox("정렬 기준", list(choices), key=f"{key}_sort")
    with direction:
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


def show_table(
    data: pd.DataFrame, labels: dict[str, str], key: str, detail: Callable[[pd.Series], None],
    *, view_help: str, sort_column: str = "", ascending: bool = False, unit: str = "건",
    row_action: tuple[str, Callable[[pd.Series], None]] | None = None,
) -> None:
    if data.empty:
        st.info("선택한 조건에 맞는 자료가 없어요.")
        return

    st.caption(f"{len(data):,}{unit} · View를 누르면 {view_help}")
    visible = page_slice(data, key, size=100)
    view_key, selected_key = f"{key}_view", f"{key}_selected_id"

    def clicked_row(widget_key: str) -> pd.Series | None:
        click = st.session_state.get(widget_key)
        if click and 0 <= click["row"] < len(visible):
            return visible.iloc[click["row"]]
        return None

    def select_detail() -> None:
        row = clicked_row(view_key)
        if row is not None:
            st.session_state[selected_key] = row.name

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
        "상세 보기": st.column_config.ButtonColumn(
            "상세 보기", type="secondary", pinned=True, on_click=select_detail, key=view_key,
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
