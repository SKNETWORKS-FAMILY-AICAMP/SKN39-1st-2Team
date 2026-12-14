# 차사(고는 싶고...) 차사(고는 싫고...) · UI 아키텍처

## 화면 이동

- **상단 메뉴** · 홈, 직접 둘러보기, FAQ로 이동
- **홈** · 차량 구매 정보와 교통안전 정보를 두 묶음으로 표시
- **직접 둘러보기** · 자동차 검색 또는 **교통사고 현황** 선택
- **교통사고 현황** · 홈과 같은 교통안전 화면 5개로 이동

```mermaid
flowchart TD
    nav["상단 메뉴"] --> home["홈"]
    nav --> browse["직접 둘러보기"]
    nav --> faq["FAQ<br/>자동차 FAQ · 차량 구매 팁"]
    home --> purchase["차사고는 싶고..."]
    home --> traffic["차사고는 싫고...<br/>교통안전 메뉴"]
    home -->|"직접 둘러보기 버튼"| browse

    purchase --> newCars["신차 구매 정보"]
    purchase --> usedCars["중고차 매물 검색"]
    purchase --> ratings["안전한 차 찾기"]
    purchase --> efficiency["연비·전비 비교"]
    purchase --> insurance["자동차 보험등급"]
    ratings --> iihs["IIHS 수상 결과"]
    ratings --> kncap["KNCAP 자동차 안전도 평가"]
    iihs -->|"신차 조회"| newCars
    kncap -->|"차량 조회"| kncapVehicles["KNCAP 차량 조회<br/>연결된 신차·중고차"]

    browse --> vehicles["자동차<br/>신차 · 중고차<br/>전기차 · 연비·전비"]
    browse -->|"교통사고 현황"| traffic

    classDef navigation fill:#46566F,stroke:#293750,color:#FFFFFF
    classDef vehicle fill:#117645,stroke:#0B4B2D,color:#FFFFFF
    classDef roadSafety fill:#235DB0,stroke:#174181,color:#FFFFFF
    classDef help fill:#7137A8,stroke:#4A2274,color:#FFFFFF

    class nav,home,browse navigation
    class purchase,newCars,usedCars,ratings,iihs,kncap,kncapVehicles,efficiency,insurance,vehicles vehicle
    class traffic roadSafety
    class faq help
```

### 화면 상태와 데이터 조회

- **화면 상태** · Streamlit의 `st.session_state.page`에 현재 화면 저장
- **화면 실행** · `streamlit_app.py`의 `ROUTES`에서 현재 화면에 해당하는 함수 호출. [앱 진입점](../streamlit_app.py)
- **조회 시점** · 홈에서 메뉴를 바로 표시하고, 차량·교통안전 화면을 열 때 해당 데이터 조회

### 안전도 평가에서 차량 조회

- **IIHS**
  - 브랜드·차종으로 수상 차량 검색
  - **신차 조회**에서 연결 모델로 검색 범위를 좁히고 첫 모델 상세 열기
  - 판매 중인 모델 우선 표시. 판매 상태가 같으면 평가 연식과 같은 모델 우선 표시
  - **전체 신차 보기**에서 일반 신차 검색으로 복귀
- **KNCAP**
  - 평가 연도·브랜드로 검색하고 **View**에서 항목별 점수·별점·원문 확인
  - 판매 중인 신차 모델이나 중고차 매물이 연결된 평가에 **차량 조회** 표시
  - 두 유형이 모두 연결되면 조회 화면에서 신차와 중고차 전환. [평가 검색과 모델 연결](../vehicle_safety.py)

## 교통안전 화면

```mermaid
flowchart LR
    home["홈<br/>차사고는 싫고..."] --> menu["교통안전 메뉴"]
    browse["직접 둘러보기<br/>교통사고 현황"] --> menu
    menu --> localSafety["우리 동네 교통안전"]
    menu --> novice["초보운전자 사고 패턴"]
    menu --> roadRisk["위험도가 높은 도로구간"]
    menu --> accidentRegions["사고다발지역과 시도별 중대사고"]
    menu --> safetyIndex["교통안전지수"]

    classDef navigation fill:#46566F,stroke:#293750,color:#FFFFFF
    classDef roadSafety fill:#235DB0,stroke:#174181,color:#FFFFFF
    class home,browse navigation
    class menu,localSafety,novice,roadRisk,accidentRegions,safetyIndex roadSafety
```

- **우리 동네 교통안전**
  - 시도·시군구·연도를 선택해 시간대별 사고·사망·부상과 연간 중상·경상 추이 조회
  - 중상·경상 자료가 없으면 시간대별 부상자 수를 연도 단위로 합산
  - 도로 형태·가해 차종별 통계와 기상·노면·연령대·차량용도별 상세 통계 표시
  - 사고다발지점 지도와 지역 교통안전지수 표시
- **초보운전자 사고 패턴**
  - **운전 경력 1년 미만** · 성별·시간대·차종·도로 형태로 필터링
  - **전국 교차 통계** · 비교 항목과 연도를 선택해 히트맵으로 조회
- **위험도가 높은 도로구간**
  - 연도별 위험도 상위 100개 구간 조회
  - 좌표를 변환한 도로 선형을 위험도 구간별 색으로 표시
  - 툴팁에서 순위·구간 ID·위험도지수·사고 건수 확인
- **사고다발지역과 시도별 중대사고**
  - 연도·지역을 선택해 사고다발지역을 지도·표·그래프로 조회
  - 같은 화면 아래에서 집계 기간별 시도 중대사고를 표로 비교
- **교통안전지수** · 연도·평가 영역·지역을 선택해 시군구 점수와 등급을 지도·표·그래프로 조회

[교통안전 화면 구현](../traffic_safety.py)

## 화면과 데이터 연결

- **DB 관계** · MySQL 외래 키와 화면별 SQL `JOIN`. [DB ERD 및 쿼리 관계도](db-erd.md)

```mermaid
flowchart LR
    cars[("MySQL carsdb<br/>신차 카탈로그 · 중고 매물<br/>연비·전비 · 보험 · IIHS · KNCAP")] --> db["database.py<br/>TLS · 읽기 전용 조회 · 5분 캐시"]
    safety[("MySQL safetydb<br/>사고 통계 · 사고다발지점<br/>교통안전지수 · 도로구간 위험도")] --> db

    db --> vehicles["vehicles.py<br/>신차 · 중고차 · 전기차 · 연비·전비"]
    db --> ratings["vehicle_safety.py<br/>IIHS·KNCAP 평가 검색과 모델 연결"]
    ratings -->|"연결 차량 조회<br/>IIHS 수상 이력"| vehicles
    db --> insurance["insurance.py<br/>보험등급 · 참조 순보험료"]

    db --> traffic["traffic_safety.py<br/>사고 통계 · 사고다발지점 · 교통안전지수"]
    boundary["시군구 경계 GeoJSON"] -->|"지점·지수 지도"| traffic
    db -->|"위험도 상위 100개<br/>WKT 선형"| coords["도로 선형 좌표 변환<br/>Shapely · pyproj"]
    coords --> roadMap["traffic_safety.py<br/>도로구간 위험도 지도"]

    questions["car_faq.csv"] --> faq["faq.py<br/>자동차 FAQ · 차량 구매 팁"]
    tips["car_purchase_tips.csv"] --> faq

    classDef source fill:#006E78,stroke:#003F47,color:#FFFFFF,stroke-dasharray:5 3
    classDef query fill:#F2C443,stroke:#745300,color:#362500
    classDef vehicle fill:#117645,stroke:#0B4B2D,color:#FFFFFF
    classDef roadSafety fill:#235DB0,stroke:#174181,color:#FFFFFF
    classDef help fill:#7137A8,stroke:#4A2274,color:#FFFFFF

    class cars,safety,boundary,questions,tips source
    class db,coords query
    class vehicles,ratings,insurance vehicle
    class traffic,roadMap roadSafety
    class faq help
```

### 모듈별 역할

- **`database.py`**
  - `load_data()`로 목록 조회
  - `load_model_details()`로 모델 ID에 연결된 트림·기본 품목·선택품목 조회
  - 두 함수의 조회 결과를 5분간 캐시. [DB 조회 코드](../database.py)
- **`vehicles.py`**
  - 직접 둘러보기와 연결 차량 화면에 공통 차량 검색 제공
  - 카탈로그 테이블이 없으면 일반 신차 검색에 출시연도별 공시 차량 표시
  - 신차·중고차·연비·전비 상세에 연결된 IIHS 수상 이력 표시. [차량 검색 코드](../vehicles.py)
- **`vehicle_safety.py`**
  - 제조사·모델·세대를 대조해 평가와 차량 연결
  - KNCAP 목록을 기본으로 종합 등급 오름차순, 평가 연도 내림차순 정렬. 등급 미기재 평가는 뒤에 배치. [평가 검색 코드](../vehicle_safety.py) · [쿼리 정의](../database.py)
- **`insurance.py`** · 차량모델 등급과 참조요율에 따른 연간 순보험료 합계·담보별 금액 표시. [보험 검색 코드](../insurance.py)
- **`traffic_safety.py`**
  - 사고다발지점·교통안전지수 지도에 시군구 경계 사용. [시군구 경계](../data/traffic_district_boundaries.geojson)
  - DB의 WKT 도로 선형을 EPSG:5179에서 EPSG:4326으로 변환해 PyDeck 위험도 지도에 표시. [지도 구현](../traffic_safety.py)
- **`faq.py`** · 자동차 FAQ와 공공기관 구매 팁 전환, 자료별 필터와 키워드 검색 지원. [FAQ 구현](../faq.py) · [자동차 FAQ](../data/car_faq.csv) · [차량 구매 팁](../data/car_purchase_tips.csv)
- **`ui_components.py`** · 검색 필터, 결과 표, 페이지 이동, **View** 상세 패널 제공. [공통 컴포넌트](../ui_components.py)
