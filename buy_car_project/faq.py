from __future__ import annotations

from pathlib import Path
from textwrap import shorten

import pandas as pd
import streamlit as st

from ui_components import filter_bar, filter_choice, match_choice, match_text, page_slice, source_link

# FAQ·구매 팁 자료 경로와 필수 컬럼, 페이지당 항목 수
DATA = Path(__file__).resolve().parent / "data"
FAQ_COLUMNS = ["사이트", "질문", "답변", "URL"]
TIPS_COLUMNS = ["차량구분", "구매단계", "주의사항", "출처사이트", "자료명", "자료일", "원문URL", "수집일"]
PAGE_SIZE = 5


# 파일 수정 시각 기준 CSV 캐시 갱신과 공백 정리
@st.cache_data(show_spinner=False)
def read_faq(path: Path, modified_at: int, columns: list[str]) -> pd.DataFrame:
    frame = pd.read_csv(path, encoding="utf-8-sig", dtype="string", keep_default_na=False)
    return frame[columns].apply(lambda series: series.str.strip())


# 구매 팁과 자동차 FAQ의 자료 선택 및 조건별 결과 표시
def render_faq() -> None:
    source = st.segmented_control(
        "자료 종류", ["차량 구매 팁", "자동차 FAQ"], default="차량 구매 팁", required=True, key="faq_source",
    )
    is_faq = source == "자동차 FAQ"
    filename, columns = ("car_faq.csv", FAQ_COLUMNS) if is_faq else ("car_purchase_tips.csv", TIPS_COLUMNS)
    path = DATA / filename
    try:
        data = read_faq(path, path.stat().st_mtime_ns, columns)
    except (OSError, KeyError, UnicodeError, pd.errors.ParserError):
        st.info("FAQ 자료를 불러올 수 없습니다.")
        return

    # 자료 종류별 검색 조건 적용
    if is_faq:
        with filter_bar():
            site = filter_choice("사이트", data["사이트"], "faq_site")
            keyword = st.text_input("질문·답변 검색", key="faq_keyword", width=260)
        data = match_choice(data, "사이트", site)
        data = match_text(data, keyword, ["질문", "답변", "사이트"])
        filters = (site, keyword)
    else:
        with filter_bar():
            vehicle = filter_choice("차량 구분", data["차량구분"], "tips_vehicle")
            data = match_choice(data, "차량구분", vehicle)
            stage = filter_choice("구매 단계", data["구매단계"], "tips_stage")
            data = match_choice(data, "구매단계", stage)
            site = filter_choice("출처 사이트", data["출처사이트"], "tips_site")
            data = match_choice(data, "출처사이트", site)
            keyword = st.text_input("자료명·주의사항 검색", key="tips_keyword", width=260)
        data = match_text(data, keyword, ["자료명", "주의사항", "구매단계"])
        filters = (vehicle, stage, site, keyword)

    if data.empty:
        st.info("검색 조건에 맞는 자료가 없어요.")
        return
    st.caption(f"{len(data):,}건 · 페이지당 {PAGE_SIZE}건")
    # 자료 종류와 검색 조건별 페이지 상태 관리
    page = page_slice(data, f"{filename}_{filters}", size=PAGE_SIZE)
    for row in page.to_dict("records"):
        if is_faq:
            with st.expander(row["질문"]):
                st.caption(row["사이트"])
                st.text(row["답변"], width="stretch")
                source_link(row["URL"])
        else:
            summary = shorten(row["주의사항"], width=68, placeholder="…")
            with st.expander(f"{row['구매단계']} · {summary}"):
                st.text(row["주의사항"], width="stretch")
                st.caption(f"{row['차량구분']} · {row['출처사이트']} · {row['자료명']} · {row['자료일']}")
                source_link(row["원문URL"])
