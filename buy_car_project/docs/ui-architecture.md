# 차량 구매자를 위한... · UI 아키텍처

## 화면 이동

상단 메뉴에서 홈·직접 둘러보기·FAQ로 이동합니다. 홈에는 신차, 중고차, 연비·전비, 보험등급, 지역별 교통사고 질문이 있습니다. 직접 둘러보기에서 자동차와 교통사고 현황 사이를 전환할 수 있습니다.

```mermaid
flowchart TD
    nav["상단 메뉴"] --> home["홈"]
    nav --> browse["직접 둘러보기"]
    nav --> faq["FAQ"]

    home --> search["차량 검색<br/>신차 구매 · 중고차 구매 · 연비·전비"]
    home --> insurance["자동차 보험등급<br/>차량 선택 · 자차 보험료 추정"]
    home --> accidents["지역별 교통사고 정보"]
    browse --> vehicles["자동차<br/>신차 · 중고차 · 전기차 · 연비·전비"]
    browse --> traffic["교통사고 현황"]
    faq --> questions["자동차 FAQ<br/>사이트별 문답"]
    faq --> tips["차량 구매 팁<br/>차종 · 구매 단계 · 출처"]

    accidents --> roadViews["사고다발지역 · 교통안전지수<br/>지도 · 표 · 막대그래프"]
    traffic --> roadViews

    classDef navigation fill:#46566F,stroke:#293750,color:#FFFFFF
    classDef vehicle fill:#117645,stroke:#0B4B2D,color:#FFFFFF
    classDef premium fill:#A94816,stroke:#73300E,color:#FFFFFF
    classDef roadSafety fill:#235DB0,stroke:#174181,color:#FFFFFF
    classDef help fill:#7137A8,stroke:#4A2274,color:#FFFFFF

    class nav,home,browse navigation
    class search,vehicles vehicle
    class insurance premium
    class accidents,traffic,roadViews roadSafety
    class faq,questions,tips help
```

## 화면과 데이터 연결

```mermaid
flowchart LR
    cars[("MySQL carsdb<br/>신차 제원·트림 · 매물 · 연비 · 보험등급")] --> db["database.py<br/>읽기 전용 조회 · 5분 캐시"]
    safety[("MySQL safetydb<br/>사고다발지역 · 교통안전지수 · 차량안전평가")] --> db
    db --> home["홈<br/>제조사 · 모델 · 매물 건수"]
    db --> vehicles["차량 검색<br/>신차 · 중고차 · 전기차 · 연비·전비"]
    db --> insurance["보험등급<br/>차량별 등급과 추정 보험료"]
    db --> traffic["교통안전<br/>지역별 지도 · 표 · 막대그래프"]
    boundary["행정구역 경계 GeoJSON"] --> traffic
    questions["car_faq.csv"] --> faq["FAQ<br/>자료 전환 · 필터 · 검색 · 페이지"]
    tips["car_purchase_tips.csv"] --> faq

    classDef source fill:#006E78,stroke:#003F47,color:#FFFFFF,stroke-dasharray:5 3
    classDef query fill:#F2C443,stroke:#745300,color:#362500
    classDef navigation fill:#46566F,stroke:#293750,color:#FFFFFF
    classDef vehicle fill:#117645,stroke:#0B4B2D,color:#FFFFFF
    classDef premium fill:#A94816,stroke:#73300E,color:#FFFFFF
    classDef roadSafety fill:#235DB0,stroke:#174181,color:#FFFFFF
    classDef help fill:#7137A8,stroke:#4A2274,color:#FFFFFF

    class cars,safety,boundary,questions,tips source
    class db query
    class home navigation
    class vehicles vehicle
    class insurance premium
    class traffic roadSafety
    class faq help
```

데이터 원본은 청록색 배경과 점선 테두리, DB 조회·캐시는 금색 배경으로 표시했습니다. 화면 배경색은 위의 화면 이동 구조도와 같습니다.

차량 검색 화면은 `safetydb`의 차량안전평가 자료에서 모델이 연결되는 경우 차체 형태를 표시합니다. 지도는 `safetydb`의 통계와 행정구역 경계를 함께 사용합니다.

| 구성 | 데이터와 화면 |
| --- | --- |
| [database.py](../database.py) | TLS를 사용해 `carsdb`와 `safetydb`를 읽기 전용으로 조회합니다. 조회 결과는 5분간 캐시됩니다. |
| [vehicles.py](../vehicles.py) | 신차·중고차·전기차·연비 검색을 구성합니다. 중고차의 차종은 DB에서 제조사와 모델명이 연결되는 경우 표시합니다. |
| [insurance.py](../insurance.py) | 차량모델 등급과 참조요율에 따른 연간 자기차량손해 순보험료를 표시합니다. |
| [traffic_safety.py](../traffic_safety.py) | 사고 지점과 교통안전지수를 시도·시군구로 검색하고 지도·표·막대그래프로 표시합니다. [시군구 지도 경계](../data/traffic_district_boundaries.geojson) |
| [faq.py](../faq.py) | 자동차 FAQ와 공공기관 차량 구매 팁을 전환해 봅니다. 소스별 분류와 키워드 검색을 지원합니다. [자동차 FAQ](../data/car_faq.csv) · [차량 구매 팁](../data/car_purchase_tips.csv) |
| [ui_components.py](../ui_components.py) | 검색 결과에서 정렬, 페이지 이동, 숫자 컬럼의 그라데이션과 View 상세 패널을 공통으로 제공합니다. |
