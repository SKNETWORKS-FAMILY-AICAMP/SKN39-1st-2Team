from __future__ import annotations

import streamlit as st

from database import DatabaseError, load_data
from faq import render_faq
from insurance import insurance_search
from traffic_safety import render_traffic_safety
from ui_components import apply_button_styles
from vehicle_safety import ratings_search
from vehicles import efficiency_search, new_search, used_search

SITE_TITLE = "차량 구매자를 위한..."
TOPICS = (
    ("new", "directions_car", "신차 구매를 생각 중이에요."),
    ("used", "key", "중고차 구매를 생각 중이에요."),
    ("iihs", "shield", "안전한 차 뭐가 있을까요?"),
    ("efficiency", "speed", "연비 좋은 차 뭐가 있나요?"),
    ("insurance", "verified_user", "보험료가 저렴한 차량을 찾고 싶어요"),
    ("accidents", "location_on", "우리동네 도로가 안전한지 궁금해요."),
)
PAGE_TITLES = {
    "new": ("신차 구매 정보", "모델별 가격, 제원과 트림을 찾아보세요."),
    "used": ("중고차 매물 검색", "차종, 가격, 주행거리로 매물을 찾아보세요."),
    "iihs": ("IIHS 차량 안전등급", "브랜드와 차종으로 IIHS 수상 차량을 찾아보세요."),
    "efficiency": ("연비·전비 비교", "같은 단위의 공시 효율을 비교해 보세요."),
    "insurance": ("자동차 보험등급", "등급을 비교하고 연간 자동차보험 참조 순보험료를 계산해 보세요."),
    "accidents": ("지역별 교통사고 정보", "사고다발지역과 교통안전지수를 찾아보세요."),
    "browse": ("직접 둘러보기", "관심 있는 데이터와 검색 조건을 골라보세요."),
    "faq": ("자주 묻는 질문", "자동차 FAQ와 공공기관의 차량 구매 팁을 찾아보세요."),
}


def navigate(page: str) -> None:
    if page == "new":
        st.session_state.pop("new_iihs_ids", None)
    st.session_state.page = page


def nav_button(label: str, page: str, **kwargs) -> None:
    st.button(label, on_click=navigate, args=(page,), **kwargs)


def navigation(page: str) -> None:
    with st.container(
        horizontal=True, horizontal_alignment="center" if page == "home" else "distribute",
        vertical_alignment="center", key="site_nav",
    ):
        if page != "home":
            st.markdown(f"**{SITE_TITLE}**", width="content")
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
    st.space("medium")
    with st.container(gap="xxsmall"):
        st.markdown(":orange[**차량 구매를 생각 중이신가요?**]", text_alignment="center", width="stretch")
        st.title("어떤 정보가 필요하신가요?", anchor=False, text_alignment="center")

    st.html('<style>.st-key-home_topics [data-testid="stGridCell"] { padding-block: 12px; }</style>')
    topics = st.grid(2, min_column_width=126, border=True, vertical_alignment="center", key="home_topics")
    for page, icon, title in TOPICS:
        with topics.cell():
            nav_button(
                f"**{title}**", page, key=f"topic_button_{page}", icon=f":material/{icon}:",
                type="tertiary", width="stretch", wrap=True,
            )

    with st.container(border=True, key="home_browse"):
        copy, action = st.columns([3, 1.15], gap="medium", vertical_alignment="center")
        with copy, st.container(gap="xxsmall"):
            st.subheader("원하는 조건이 있나요?", anchor=False)
            st.caption("신차, 중고차, 전기차와 연비를 직접 검색할 수 있어요.")
        with action:
            nav_button(
                "직접 둘러보기", "browse", key="home_browse_button", type="primary",
                icon=":material/arrow_forward:", width="stretch",
            )
    with st.container(border=True):
        counts = load_data("counts").iloc[0]
        with st.grid(3, min_column_width=65, gap="xsmall"):
            for label, column in (("제조사", "makers"), (counts["model_label"], "models"), ("중고차 매물", "used_listings")):
                st.markdown(f"{label} **{counts[column]:,}**", text_alignment="center", width="stretch")


def browse_page() -> None:
    subject = st.pills(
        "검색 대상", ["자동차", "교통사고 현황"], default="자동차", required=True, key="browse_subject",
    )
    if subject == "교통사고 현황":
        render_traffic_safety("browse_traffic")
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


def open_new_vehicle(model_ids: tuple[str, ...]) -> None:
    st.session_state.new_iihs_ids = model_ids
    st.session_state.new_iihs_selected_id = model_ids[0]
    st.session_state.page = "new"


def new_page() -> None:
    model_ids = st.session_state.get("new_iihs_ids")
    if model_ids:
        nav_button("전체 신차 보기", "new", key="all_new")
    new_search("new_iihs" if model_ids else "new", model_ids=model_ids)


ROUTES = {
    "home": home_page,
    "new": new_page,
    "used": lambda: used_search("used"),
    "iihs": lambda: ratings_search(open_new_vehicle),
    "efficiency": lambda: efficiency_search("efficiency"),
    "insurance": insurance_search,
    "accidents": lambda: render_traffic_safety("traffic"),
    "browse": browse_page,
    "faq": render_faq,
}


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
