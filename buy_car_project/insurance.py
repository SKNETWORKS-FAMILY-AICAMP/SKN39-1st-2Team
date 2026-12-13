from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

import pandas as pd
import streamlit as st

from database import load_data
from ui_components import field_details, filter_bar, filter_choice, match_choice, match_text, show_table, sort_rows, source_link
from vehicles import keyword_input

REFERENCE_URL = "https://www.kidi.or.kr/user/nd93727.do"
# 보험개발원 2026년 1월 1일 자기차량손해 기본요율 · 자기부담률 20%, 할증 기준 200만원
BASE_RATES = {
    "초소형": ("1.545", "small"), "소형 A": ("1.545", "small"),
    "소형 B": ("1.372", "medium"), "중형": ("1.350", "medium"),
    "대형 세단형": ("1.179", "large"), "대형 기타": ("1.029", "large"),
    "다인승 1종": ("1.579", "van"),
    "다인승 2종 (7~8인승)": ("0.862", "van"), "다인승 2종 (9~10인승)": ("0.836", "van"),
}
# 계산기 표시 담보 한도 기준 2026년 참조 순보험료 · 원 단위
COVERAGES = ("대인배상Ⅰ", "대인배상Ⅱ", "대물배상", "자기신체사고", "무보험상해")
OTHER_PREMIUMS = {
    "초소형": (187530, 340610, 386700, 14840, 18260),
    "소형 A": (187530, 340610, 386700, 14840, 18260),
    "소형 B": (182350, 340780, 462450, 12270, 16010),
    "중형": (202380, 375140, 514110, 11060, 17500),
    "대형 세단형": (191260, 357190, 498350, 10250, 18700),
    "대형 기타": (168060, 325190, 500560, 8130, 17120),
    "다인승 1종": (147300, 113390, 252840, 10610, 9740),
    "다인승 2종 (7~8인승)": (158770, 296340, 472980, 10520, 18020),
    "다인승 2종 (9~10인승)": (158050, 290310, 444340, 7560, 23960),
}
# 2024년 최연소 운전자 연령 특약 · 대인배상Ⅱ, 대물배상, 자차, 자기신체·무보험 순의 천분율
DRIVER_AGE_RATES = {
    0: ((1661, 1471, 1442, 1526), (1817, 1399, 1464, 1408)),
    21: ((1516, 1470, 1441, 1452), (1573, 1398, 1446, 1389)),
    24: ((1201, 1212, 1198, 1199), (1365, 1150, 1229, 1100)),
    26: ((1000, 1000, 1000, 1000), (1000, 1000, 1000, 1000)),
    30: ((782, 825, 852, 865), (870, 900, 901, 975)),
    35: ((736, 778, 813, 864), (844, 854, 872, 974)),
    43: ((735, 784, 812, 862), (853, 856, 871, 973)),
    48: ((734, 783, 811, 861), (842, 852, 870, 972)),
}
# 2026년 기명피보험자 연령 계수 · 대인배상Ⅰ과 기타 담보의 천분율
POLICYHOLDER_AGE_RATES = {
    0: ((2897, 1256), (2183, 1092)), 21: ((1605, 1093), (1703, 1126)),
    24: ((1262, 1031), (1255, 1141)), 26: ((1076, 998), (1056, 1024)),
    28: ((970, 922), (949, 854)), 30: ((962, 884), (931, 875)),
    32: ((869, 827), (962, 814)), 34: ((847, 818), (875, 811)),
    39: ((915, 857), (866, 857)), 41: ((979, 903), (937, 896)),
    43: ((1016, 955), (958, 953)), 45: ((1130, 1038), (1123, 1056)),
    47: ((1154, 1108), (1216, 1127)), 49: ((1205, 1142), (1197, 1199)),
    52: ((1210, 1151), (1274, 1256)), 54: ((1186, 1195), (1322, 1290)),
    64: ((1167, 1263), (1352, 1370)), 70: ((1341, 1437), (1446, 1550)),
    73: ((1431, 1553), (1708, 1680)), 76: ((1460, 1669), (1345, 1615)),
}
# 차량군별 최초 등록 후 경과 연수 계수
YEAR_RATES = {
    "small": (100, 113, 130, 150, 170, 200, 240, 300, 300),
    "medium": (100, 117, 130, 150, 175, 210, 250, 300, 350),
    "large": (100, 120, 135, 155, 180, 210, 250, 300, 350),
    "van": (100, 117, 130, 150, 175, 210, 250, 300, 350),
}


# 차량 정보와 연령 계수를 적용한 담보별 참조 순보험료 산출
def estimate_reference_premiums(
    value_krw: int, grade: int, youngest_age: int, policyholder_age: int, years_old: int, rate_class: str,
) -> dict[str, int]:
    base_rate, group = BASE_RATES[rate_class]
    is_van = group == "van"
    # 차량모델 등급 구간별 자차 계수 계산
    grade_rate = 210 - 10 * grade if grade <= 6 else 180 - 5 * grade
    year_rate = YEAR_RATES[group][min(years_old, 8)]
    driver_band = max(band for band in DRIVER_AGE_RATES if youngest_age >= band)
    liability, property_damage, own_damage, injury = DRIVER_AGE_RATES[driver_band][is_van]
    policyholder_band = max(band for band in POLICYHOLDER_AGE_RATES if policyholder_age >= band)
    mandatory, other = POLICYHOLDER_AGE_RATES[policyholder_band][is_van]

    # 보험가입금액 기준 자차 보험료와 나머지 기본 담보 보험료 구성
    base_own_damage = Decimal(value_krw) * Decimal(base_rate) * grade_rate * year_rate / 100**3
    base_premiums = (*OTHER_PREMIUMS[rate_class], base_own_damage)
    driver_factors = (1000, liability, property_damage, injury, injury, own_damage)
    insured_factors = (mandatory, other, other, other, other, other)
    # 연령 계수 적용 후 담보별 원 단위 반올림
    return {
        label: int((Decimal(base) * driver * insured / 1000**2).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        for label, base, driver, insured in zip(
            (*COVERAGES, "자기차량손해"), base_premiums, driver_factors, insured_factors, strict=True,
        )
    }


# DB 차종 표기에 대응하는 참조요율 차종 후보 선택
def reference_classes(database_class: str) -> list[str]:
    by_prefix = {
        "초소형": ["초소형"], "소형A": ["소형 A"], "소형B": ["소형 B"], "중형": ["중형"],
        "대형세단형": ["대형 세단형"], "대형기타": ["대형 기타"],
        "대형": ["대형 세단형", "대형 기타"],
        "다인승1": ["다인승 1종"],
        "다인승2": ["다인승 2종 (7~8인승)", "다인승 2종 (9~10인승)"],
    }
    normalized = "".join(database_class.split())
    return next((choices for prefix, choices in by_prefix.items() if normalized.startswith(prefix)), list(BASE_RATES))


# 차량 등급 상세 정보와 보험료 계산 입력·결과 표시
def show_estimate(row: pd.Series) -> None:
    st.subheader(f"{row['maker']} {row['model']}", anchor=False)
    field_details(row, {"grade": "차량모델 등급", "vehicle_class": "DB 차종", "release_date": "출시 기준", "remarks": "비고"})
    st.markdown("**자동차보험 연간 참조 순보험료 계산**")
    st.caption("차량 보험가입금액과 운전자 정보를 입력하면 전체 추정액과 담보별 금액을 확인할 수 있어요.")
    key = f"insurance_estimate_{row.name}"
    classes = reference_classes(str(row["vehicle_class"]))
    rate_class = st.selectbox(
        "요율 차종", classes, index=0 if len(classes) == 1 else None,
        placeholder="차종에 맞는 요율을 골라주세요", key=f"{key}_class",
    )
    age = st.number_input("가장 어린 운전자 만 나이", min_value=18, max_value=120, value=30, key=f"{key}_age")
    policyholder_age = st.number_input(
        "기명피보험자 만 나이", min_value=18, max_value=120, value=30, key=f"{key}_policyholder_age",
        help="보험증권에 이름이 기재되는 피보험자의 만 나이를 입력하세요.",
    )
    value = st.number_input(
        "차량 보험가입금액 (만원)", min_value=1, max_value=1000000, step=100, value=None, key=f"{key}_value",
        help="차량 보험가입금액이 3,000만원이면 3000을 입력하세요.",
    )
    years = st.number_input(
        "최초 등록 후 경과 연수", min_value=0, max_value=50, value=0, key=f"{key}_years",
        help="최초 등록이 올해이거나 최초 등록 후 6개월 이내라면 0을 입력하세요.",
    )
    grade = int(row["grade"])
    if not 1 <= grade <= 26:
        st.info("차량모델 등급이 1~26인 차량의 보험료를 계산할 수 있어요.")
    elif rate_class and value is not None:
        value_krw = value * 10000
        premiums = estimate_reference_premiums(value_krw, grade, age, policyholder_age, years, rate_class)
        st.caption(f"입력한 차량 보험가입금액 · {value_krw:,}원")
        st.metric("예상 연간 참조 순보험료", f"{sum(premiums.values()):,}원")
        st.caption(f"자기차량손해 순보험료 · {premiums['자기차량손해']:,}원")
        with st.expander("담보별 순보험료"):
            for label, amount in premiums.items():
                st.text(f"{label} · {amount:,}원")
    st.caption(
        "가족운전한정, 대인배상Ⅱ 무한, 대물배상 2억원, 자기신체사고 사망·부상·장해 각 1,500만원, "
        "무보험상해 2억원, 자차 자기부담률 20%와 물적사고 할증기준금액 200만원을 적용합니다. "
        "실제 견적은 보험사별 사업비, 가입·사고 이력, 특약 등에 따라 달라집니다."
    )
    source_link(REFERENCE_URL, "보험개발원 참조 순보험요율")


# 차량 키워드·제조사·차종별 보험등급 검색
def insurance_search() -> None:
    data = load_data("insurance").set_index("id")
    with filter_bar():
        keyword = keyword_input("insurance")
        data = match_text(data, keyword, ["maker", "model", "vehicle_class"])
        maker = filter_choice("제조사", data["maker"], "insurance_maker")
        data = match_choice(data, "maker", maker)
        category = filter_choice("차종", data["vehicle_class"], "insurance_class")
        data = match_choice(data, "vehicle_class", category)
        data, column, ascending = sort_rows(data, {"차량모델 등급": "grade", "모델명": "model"}, "insurance")
    st.caption("등급이 높을수록 같은 조건에서 자차 등급요율이 낮아집니다.")
    show_table(
        data, {"maker": "제조사", "model": "모델", "vehicle_class": "차종", "grade": "차량모델 등급", "release_date": "출시 기준"},
        "insurance", show_estimate, view_help="차량 등급과 보험료 계산기를 볼 수 있어요.",
        sort_column=column, ascending=ascending, unit="건의 등급 자료",
    )
