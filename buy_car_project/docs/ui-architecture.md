# 차사차사 UI 아키텍처

## 화면 이동

상단 메뉴에서 홈·직접 둘러보기·FAQ로 이동합니다. 홈의 차량 구매 메뉴에서는 신차, 중고차, 안전등급, 연비·전비, 보험등급을 열 수 있습니다. 홈과 직접 둘러보기의 교통사고 현황에서 같은 교통안전 화면 다섯 곳으로 이동합니다.

```mermaid
flowchart TD
    nav["상단 메뉴"] --> home["홈"]
    nav --> browse["직접 둘러보기"]
    nav --> faq["FAQ"]

    home --> newCars["신차 구매 정보"]
    home --> usedCars["중고차 매물 검색"]
    home --> ratings["안전한 차 찾기<br/>IIHS · KNCAP"]
    home --> efficiency["연비·전비 비교"]
    home --> insurance["자동차 보험등급"]
    home --> traffic["교통안전"]

    ratings -->|"연결된 모델의 신차 조회"| newCars
    ratings -->|"View"| ratingDetail["수상·평가 상세 및 원문"]
    ratings -->|"KNCAP 차량 조회"| linkedCars["연결된 신차 · 중고차"]
    browse --> vehicles["자동차<br/>신차 · 중고차 · 전기차 · 연비·전비"]
    browse -->|"교통사고 현황"| traffic
    faq --> questions["자동차 FAQ"]
    faq --> tips["차량 구매 팁"]

    traffic --> localSafety["우리 동네 교통안전"]
    traffic --> novice["초보운전자 사고 패턴"]
    traffic --> roadRisk["위험도가 높은 도로구간"]
    traffic --> hotspots["사고다발지역과 시도별 중대사고"]
    traffic --> safetyIndex["교통안전지수"]

    classDef navigation fill:#46566F,stroke:#293750,color:#FFFFFF
    classDef vehicle fill:#117645,stroke:#0B4B2D,color:#FFFFFF
    classDef premium fill:#A94816,stroke:#73300E,color:#FFFFFF
    classDef roadSafety fill:#235DB0,stroke:#174181,color:#FFFFFF
    classDef help fill:#7137A8,stroke:#4A2274,color:#FFFFFF

    class nav,home,browse navigation
    class newCars,usedCars,efficiency,vehicles,linkedCars vehicle
    class insurance premium
    class ratings,ratingDetail,traffic,localSafety,novice,roadRisk,hotspots,safetyIndex roadSafety
    class faq,questions,tips help
```

## 화면과 데이터 연결

```mermaid
flowchart LR
    cars[("MySQL carsdb<br/>신차 제원·트림 · 매물 · 연비 · 보험등급")] --> db["database.py<br/>읽기 전용 조회 · 5분 캐시"]
    assessments[("MySQL carsdb<br/>IIHS 수상 · KNCAP 안전도 평가")] --> db
    safety[("MySQL safetydb<br/>사고 통계 · 사고다발지점 · 안전지수 · 도로구간 위험도")] --> db
    db --> vehicles["차량 검색<br/>신차 · 중고차 · 전기차 · 연비·전비"]
    db --> ratings["vehicle_safety.py<br/>브랜드와 모델 연결"]
    ratings --> ratingSearch["IIHS · KNCAP 검색<br/>평가 결과와 연결 차량"]
    ratings -->|"IIHS 수상 이력과 원문"| vehicles
    db --> insurance["보험등급<br/>차량별 등급과 추정 보험료"]
    db --> traffic["교통안전<br/>지역별 통계 · 지도 · 표 · 그래프"]
    boundary["행정구역 경계 GeoJSON"] --> traffic
    questions["car_faq.csv"] --> faq["FAQ<br/>자료 전환 · 필터 · 검색 · 페이지"]
    tips["car_purchase_tips.csv"] --> faq

    classDef source fill:#006E78,stroke:#003F47,color:#FFFFFF,stroke-dasharray:5 3
    classDef query fill:#F2C443,stroke:#745300,color:#362500
    classDef vehicle fill:#117645,stroke:#0B4B2D,color:#FFFFFF
    classDef roadSafety fill:#235DB0,stroke:#174181,color:#FFFFFF
    classDef help fill:#7137A8,stroke:#4A2274,color:#FFFFFF

    class cars,assessments,safety,boundary,questions,tips source
    class db,ratings query
    class vehicles,insurance vehicle
    class traffic,ratingSearch roadSafety
    class faq help
```

IIHS 검색의 브랜드와 평가 연식은 원문 주소에서 가져옵니다. **신차 조회**는 연결된 모델의 상세 정보를 바로 엽니다. 여러 차량이 연결되면 판매 중인 차량을 먼저 열고, 판매 상태가 같으면 평가 연식이 같은 차량을 우선합니다. **전체 신차 보기**를 누르면 일반 신차 검색으로 돌아갑니다. KNCAP 화면에서는 평가와 연결된 신차·중고차를 조회할 수 있습니다.

교통안전지도는 `safetydb`의 조회 결과와 시군구 경계를 사용합니다. 도로구간 위험도는 선택 연도의 상위 100개 구간을 조회하고, WKT 선형을 EPSG:5179에서 EPSG:4326으로 변환해 표시합니다.

| 구성 | 데이터와 화면 |
| --- | --- |
| [database.py](../database.py) | TLS로 `carsdb`와 `safetydb`를 읽기 전용으로 조회하고 5분간 캐시합니다. |
| [vehicles.py](../vehicles.py) | 신차·중고차·전기차·연비 검색을 구성합니다. 중고차의 차종은 DB에서 제조사와 모델명이 연결되는 경우 표시합니다. |
| [vehicle_safety.py](../vehicle_safety.py) | IIHS 수상과 KNCAP 평가를 검색하고, 브랜드·모델명이 연결된 차량의 조회 화면을 엽니다. |
| [insurance.py](../insurance.py) | 차량모델 등급과 참조요율에 따른 자동차보험 연간 순보험료 합계와 담보별 금액을 표시합니다. |
| [traffic_safety.py](../traffic_safety.py) | 시군구별 사고 통계, 초보운전자 사고 패턴, 도로구간 위험도, 사고다발지역·중대사고, 교통안전지수를 표시합니다. [시군구 지도 경계](../data/traffic_district_boundaries.geojson) |
| [faq.py](../faq.py) | 자동차 FAQ와 차량 구매 팁을 분류하고 키워드로 검색합니다. [자동차 FAQ](../data/car_faq.csv) · [차량 구매 팁](../data/car_purchase_tips.csv) |
| [ui_components.py](../ui_components.py) | 검색 결과에서 정렬, 페이지 이동, 숫자 컬럼의 그라데이션과 View 상세 패널을 공통으로 제공합니다. |
