from __future__ import annotations

from pathlib import Path

import streamlit as st

from database import DatabaseError
from faq import render_faq
from insurance import insurance_search
from traffic_safety import (
    show_accident_patterns,
    show_accident_regions,
    show_local_safety,
    show_road_risk,
    show_traffic_safety_index,
)
from ui_components import apply_button_styles
from vehicle_safety import kncap_search, ratings_search
from vehicles import efficiency_search, new_search, used_search

# 공통 헤더의 브랜드 문구와 로고 경로
SITE_TITLE = "차사(고는 싶고...) 차사(고는 싫고...)"
SITE_LOGO = Path(__file__).resolve().parent / "static" / "chasachasa-logo.png"
# 홈 선택지의 이동 대상·아이콘·문구 정의
PURCHASE_TOPICS = (
    ("new", "directions_car", "신차 구매를 생각 중이에요."),
    ("used", "key", "중고차 구매를 생각 중이에요."),
    ("iihs", "shield", "안전한 차 뭐가 있을까요?"),
    ("efficiency", "speed", "연비 좋은 차 뭐가 있나요?"),
    ("insurance", "verified_user", "보험료가 저렴한 차량을 찾고 싶어요."),
)
TRAFFIC_TOPICS = (
    ("accidents", "location_on", "우리동네 교통안전 둘러볼까요?"),
    ("novice_accidents", "person", "초보운전자들의 사고 현황을 알고 싶어요."),
    ("road_risk", "warning", "위험도 높은 도로구간은 어디인가요?"),
    ("accident_regions", "map", "사고가 많이 일어나는 지역이 따로 있나요?"),
    ("traffic_safety_index", "analytics", "우리 지역은 안전한가요?"),
)
PAGE_TITLES = {
    "new": ("신차 구매 정보", "모델별 가격, 제원과 트림을 찾아보세요."),
    "used": ("중고차 매물 검색", "차종, 가격, 주행거리로 매물을 찾아보세요."),
    "iihs": ("안전한 차 찾기", "IIHS 수상 결과와 KNCAP 자동차 안전도 평가를 확인해 보세요."),
    "kncap_vehicles": ("KNCAP 차량 조회", "평가 차량과 연결된 국내 신차 모델과 중고차 매물을 찾아보세요."),
    "efficiency": ("연비·전비 비교", "같은 단위의 공시 효율을 비교해 보세요."),
    "insurance": ("자동차 보험등급", "등급을 비교하고 연간 자동차보험 참조 순보험료를 계산해 보세요."),
    "accidents": ("우리 동네 교통안전", "시군구별 사고 통계와 사고다발지점, 교통안전지수를 확인해 보세요."),
    "novice_accidents": ("초보운전자 사고 패턴", "운전 경력 1년 미만의 사고 현황과 전국 교차 통계를 살펴보세요."),
    "road_risk": ("위험도가 높은 도로구간", "위험도가 높은 도로구간을 지도에서 확인해 보세요."),
    "accident_regions": ("사고다발지역과 시도별 중대사고", "전국 사고다발지점과 시도별 중대사고 집계를 살펴보세요."),
    "traffic_safety_index": ("교통안전지수", "지역별 교통안전 점수와 등급을 비교해 보세요."),
    "browse": ("직접 둘러보기", "관심 있는 데이터와 검색 조건을 골라보세요."),
    "faq": ("자주 묻는 질문", "자동차 FAQ와 공공기관의 차량 구매 팁을 찾아보세요."),
}


# 페이지 이동 상태 갱신과 신차 비교 대상 초기화
def navigate(page: str) -> None:
    if page == "new":
        st.session_state.pop("new_iihs_ids", None)
    st.session_state.page = page


def nav_button(label: str, page: str, **kwargs) -> None:
    st.button(label, on_click=navigate, args=(page,), **kwargs)


# 로고 버튼과 메뉴를 포함한 공통 헤더 표시
def navigation(page: str) -> None:
    with st.container(
        horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", key="site_nav",
    ):
        with st.container(
            horizontal=True, width="content", wrap=False, vertical_alignment="center", gap="xsmall", key="site_brand",
        ):
            with st.container(width=132, gap=None, key="site_logo"):
                st.image(SITE_LOGO, width="stretch", alt="")
                nav_button("차사차사 홈으로 이동", "home", key="site_logo_home", type="tertiary", width="stretch")
            st.html(f'<span style="color:var(--st-gray-text-color, #666);font-size:0.8rem">{SITE_TITLE}</span>')
        with st.container(horizontal=True, width="content", horizontal_alignment="center", gap="xsmall"):
            for label, target, width in (("홈", "home", 62), ("직접 둘러보기", "browse", 120), ("FAQ", "faq", 62)):
                nav_button(
                    label, target, key=f"nav_{target}", type="primary" if page == target else "tertiary", width=width,
                )


def heading(title: str, description: str) -> None:
    with st.container(border=True, gap="xxsmall"):
        st.title(title, anchor=False)
        st.caption(description)


def home_page() -> None:
    st.space(4)
    st.title("어떤 정보가 필요하신가요?", anchor=False, text_alignment="center")

    topic_grid = st.grid(2, min_column_width=340, border=True)
    for title, topics in (("차사고는 싶고...", PURCHASE_TOPICS), ("차사고는 싫고...", TRAFFIC_TOPICS)):
        with topic_grid.cell(), st.container(gap="xsmall"):
            st.subheader(title, anchor=False, text_alignment="center")
            for page, icon, label in topics:
                nav_button(
                    f"**{label}**", page, key=f"topic_button_{page}", icon=f":material/{icon}:",
                    type="tertiary", width="stretch", wrap=True,
                )

    with st.container(horizontal=True, horizontal_alignment="center"):
        nav_button(
            "**직접 둘러보기**", "browse", key="home_browse_button", type="primary",
            icon=":material/arrow_forward:", width=324,
        )


# 자료 종류에 따른 직접 둘러보기 화면 분기
def browse_page() -> None:
    subject = st.pills(
        "검색 대상", ["자동차", "교통사고 현황"], default="자동차", required=True, key="browse_subject",
    )
    if subject == "교통사고 현황":
        topics = st.grid(2, min_column_width=340, gap="xsmall")
        for page, icon, _ in TRAFFIC_TOPICS:
            with topics.cell():
                nav_button(
                    PAGE_TITLES[page][0], page, key=f"browse_traffic_{page}", icon=f":material/{icon}:",
                    type="tertiary", width="stretch", wrap=True,
                )
        return
    kind = st.segmented_control(
        "조회 항목", ["신차", "중고차", "전기차", "연비·전비"], default="신차", required=True, key="browse_kind",
    )
    if kind == "신차":
        new_search("browse_new")
    elif kind == "중고차":
        used_search("browse_used")
    elif kind == "연비·전비":
        efficiency_search("browse_efficiency")
    else:
        electric = st.segmented_control(
            "전기차 구분", ["신차", "중고차"], default="신차", required=True, key="browse_electric_kind",
        )
        if electric == "신차":
            new_search("browse_electric_new", electric=True)
        else:
            used_search("browse_electric_used", electric=True)


# IIHS에서 연결된 신차 목록과 최초 상세 모델 지정
def open_new_vehicle(model_ids: tuple[str, ...]) -> None:
    st.session_state.new_iihs_ids = model_ids
    st.session_state.new_iihs_selected_id = model_ids[0]
    st.session_state.page = "new"


def new_page() -> None:
    model_ids = st.session_state.get("new_iihs_ids")
    if model_ids:
        nav_button("전체 신차 보기", "new", key="all_new")
        st.caption("IIHS 수상 차량과 연결된 국내 신차 모델을 표시합니다.")
    new_search("new_iihs" if model_ids else "new", model_ids=model_ids)


# KNCAP 평가에서 연결된 신차 모델과 중고차 매물의 조회 조건 저장
def open_kncap_vehicle(title: str, new_ids: tuple[str, ...], used_models: tuple[tuple[str, str], ...]) -> None:
    st.session_state.kncap_vehicle = (title, new_ids, used_models)
    st.session_state.pop("kncap_new_selected_id", None)
    st.session_state.pop("kncap_used_selected_id", None)
    st.session_state.page = "kncap_vehicles"


def safety_ratings_page() -> None:
    source = st.segmented_control(
        "평가 자료", ["IIHS", "KNCAP"], default="IIHS", required=True,
        key="safety_rating_source", persist_state="session",
    )
    if source == "KNCAP":
        kncap_search(open_kncap_vehicle)
    else:
        ratings_search(open_new_vehicle)


# 연결되는 차량 유형만 표시하고 양쪽 모두 있을 때 조회 유형 선택
def kncap_vehicle_page() -> None:
    nav_button("안전등급 자료로", "iihs", key="kncap_back")
    selection = st.session_state.get("kncap_vehicle")
    if selection is None:
        st.info("안전등급 표에서 조회할 차량을 선택해 주세요.")
        return
    title, new_ids, used_models = selection
    st.subheader(title, anchor=False)
    if new_ids and used_models:
        kind = st.segmented_control(
            "차량 유형", ["신차", "중고차"], default="신차", required=True, key="kncap_vehicle_kind",
        )
    else:
        kind = "신차" if new_ids else "중고차"
        st.caption("연결된 신차 모델" if new_ids else "연결된 중고차 매물")
    if kind == "신차":
        new_search("kncap_new", model_ids=new_ids)
    else:
        used_search("kncap_used", models=used_models)


# 페이지 키와 화면 함수 매핑
ROUTES = {
    "home": home_page,
    "new": new_page,
    "used": lambda: used_search("used"),
    "iihs": safety_ratings_page,
    "kncap_vehicles": kncap_vehicle_page,
    "efficiency": lambda: efficiency_search("efficiency"),
    "insurance": insurance_search,
    "accidents": lambda: show_local_safety("traffic"),
    "novice_accidents": lambda: show_accident_patterns("novice_accidents"),
    "road_risk": lambda: show_road_risk("road_risk"),
    "accident_regions": lambda: show_accident_regions("accident_regions"),
    "traffic_safety_index": lambda: show_traffic_safety_index("traffic_safety_index"),
    "browse": browse_page,
    "faq": render_faq,
}


# 공통 화면 설정과 현재 페이지 실행
def main() -> None:
    st.set_page_config(page_title=SITE_TITLE, page_icon="🚗", layout="wide")
    apply_button_styles()
    with st.container(horizontal_alignment="center"), st.container(width=1152):
        page = st.session_state.get("page", "home")
        if page not in ROUTES:
            page = "home"
        navigation(page)
        if page in PAGE_TITLES:
            if page not in {"browse", "faq"}:
                nav_button("홈으로", "home", icon=":material/arrow_back:", key="back")
            heading(*PAGE_TITLES[page])
        try:
            ROUTES[page]()
        except DatabaseError as error:
            st.error(str(error))


if __name__ == "__main__":
    main()
