# 데이터베이스 ERD

- **확인 기준** · 2026년 12월 14일, `database.py`가 참조하는 MySQL 테이블 26개와 외래 키 28개. [조회 코드](../database.py)
- **표시 범위** · 기본 키(PK), 외래 키(FK), 화면에서 사용하는 주요 컬럼
- **복합 기본 키** · 같은 테이블에서 `PK`로 표시된 여러 컬럼을 묶은 하나의 키

- [물리 ERD · MySQL 외래 키](#물리-erd)
- [조회 관계도 · SQL JOIN과 공통 조회 조건](#쿼리-관계도)
- [차량 연결 · Python 이름 매칭](#차량명-매칭)

## 물리 ERD

- **관계 범위** · MySQL에 선언된 외래 키
- **실선** · 외래 키의 모든 컬럼이 자식 테이블의 PK에 포함되는 식별 관계
- **점선** · 비식별 관계
- **까마귀발** · 여러 행이 연결될 수 있는 쪽

### carsdb · 차량과 안전도 평가

- **외래 키 6개** · 신차 모델과 제원·트림·기본 품목·선택품목 사이의 관계
- **삭제 규칙** · 참조 대상 모델이나 트림 삭제 시 연결된 행도 `CASCADE`로 삭제

```mermaid
erDiagram
    direction LR
    newcar_models ||--o| newcar_models_specs : "model_id"
    newcar_models ||..o{ newcar_models_trims : "model_id"
    newcar_models ||..o{ newcar_models_includes : "model_id"
    newcar_models ||..o{ newcar_models_options : "model_id"
    newcar_models_trims ||..o{ newcar_models_includes : "trim_pk"
    newcar_models_trims ||..o{ newcar_models_options : "trim_pk"

    newcar_models {
        varchar id PK
        varchar brand
        varchar model
    }
    newcar_models_specs {
        varchar model_id PK, FK
        int modelYear
        varchar marketName
    }
    newcar_models_trims {
        bigint trim_pk PK
        varchar model_id FK
        varchar label
        int price
    }
    newcar_models_includes {
        bigint include_pk PK
        varchar model_id FK
        bigint trim_pk FK
    }
    newcar_models_options {
        bigint option_pk PK
        varchar model_id FK
        bigint trim_pk FK
    }
    all_cars {
        int id PK
        varchar maker
        varchar model_name
        int grade
    }
    used_cars_tbl {
        int used_idx PK
        varchar maker
        varchar model_name
    }
    vehicle_fuel_efficiency {
        binary spec_id PK
        varchar brand
        varchar model
    }
    iihs_safety_ratings {
        int id PK
        varchar model_name
        varchar detail_url
    }
    kncap_official_assessments {
        int assessment_id PK
        smallint assessment_year
        varchar brand
        varchar model
    }
```

### safetydb · 지역과 도로

- **지역 기준** · `safety_region`의 `(province, district)`
- **사고다발지점 지역 매핑** · `(stat_year, spot_code)`로 연결
- **도로구간 위험도** · `(stat_year, segment_link_id)`를 기본 키로 사용

```mermaid
erDiagram
    direction LR
    safety_region ||..o{ safety_hotspot_region : "province + district"
    traffic_accident_hotspots ||--o| safety_hotspot_region : "stat_year + spot_code"
    safety_region ||--o{ traffic_safety_index : "province + district"
    safety_region ||--o{ traffic_accidents_by_hour : "province + district"
    safety_region ||--o{ traffic_accidents_by_road_shape : "province + district"
    safety_region ||--o{ traffic_accidents_by_vehicle_type : "province + district"
    safety_region ||--o{ accident_district_stats : "province + district"
    safety_road_shape ||--o{ traffic_accidents_by_road_shape : "road_shape"

    safety_region {
        varchar province PK
        varchar district PK
    }
    traffic_accident_hotspots {
        smallint stat_year PK
        varchar spot_code PK
        varchar spot_name
    }
    safety_hotspot_region {
        smallint stat_year PK, FK
        varchar spot_code PK, FK
        varchar province FK
        varchar district FK
    }
    traffic_safety_index {
        smallint stat_year PK
        varchar province PK, FK
        varchar district PK, FK
        decimal overall_score
    }
    traffic_accidents_by_hour {
        smallint stat_year PK
        varchar province PK, FK
        varchar district PK, FK
        tinyint start_hour PK
    }
    traffic_accidents_by_road_shape {
        smallint stat_year PK
        varchar province PK, FK
        varchar district PK, FK
        varchar road_shape PK, FK
    }
    traffic_accidents_by_vehicle_type {
        smallint stat_year PK
        varchar province PK, FK
        varchar district PK, FK
        varchar at_fault_vehicle_type PK
    }
    accident_district_stats {
        smallint stat_year PK
        varchar province PK, FK
        varchar district PK, FK
        varchar category_axis PK, FK
        varchar category_code PK, FK
    }
    safety_road_shape {
        varchar road_shape PK
        varchar road_shape_group
    }
    road_segment_safety_risk {
        smallint stat_year PK
        varchar segment_link_id PK
        decimal road_risk_index
        mediumtext geometry_wkt
    }
```

### safetydb · 사고 분류와 집계 기간

- **사고 분류 참조 키** · `(category_axis, category_code)`
- **여러 역할을 가진 관계** · 같은 두 테이블을 연결하는 역할 이름을 한 선에 함께 표시
- **`safetydb` 외래 키 22개** · 삭제 규칙 `ON DELETE NO ACTION`

```mermaid
erDiagram
    direction LR
    accident_category |o..o{ accident_category : "상위 분류"
    safety_road_shape |o..o{ accident_category : "표준 도로 형태"
    accident_category ||--o{ accident_district_stats : "상세 분류"
    accident_category ||..o{ accident_national_cross_stats : "비교 축 A · 비교 축 B"
    dim_period ||--o{ accident_province_period_stats : "집계 기간"
    accident_category ||..o{ accident_province_period_stats : "시도 분류"

    accident_category {
        varchar category_axis PK, FK
        varchar category_code PK
        varchar parent_category_code FK
        varchar standard_road_shape FK
    }
    safety_road_shape {
        varchar road_shape PK
    }
    accident_district_stats {
        varchar category_axis PK, FK
        varchar category_code PK, FK
    }
    dim_period {
        int period_id PK
        smallint start_year
        smallint end_year
    }
    accident_national_cross_stats {
        smallint stat_year PK
        varchar aggregation_type PK
        varchar category_axis_a FK
        varchar category_code_a PK, FK
        varchar category_axis_b FK
        varchar category_code_b PK, FK
    }
    accident_province_period_stats {
        int period_id PK, FK
        varchar province_axis FK
        varchar province_code PK, FK
    }
```

### safetydb · 운전자와 사고 환경

- **운전자 상황** · 집계 기간과 성별·운전 경력·시간대·차종별 분류에 연결
- **환경별 사고 집계** · 운전자 상황의 `context_id`와 환경 분류를 함께 참조

```mermaid
erDiagram
    direction LR
    dim_period ||..o{ accident_driver_context : "period_id"
    accident_category ||..o{ accident_driver_context : "성별 · 운전 경력 · 시간대 · 차종"
    accident_driver_context ||--o{ accident_driver_environment_stats : "context_id"
    accident_category ||--o{ accident_driver_environment_stats : "환경 분류"

    dim_period {
        int period_id PK
    }
    accident_category {
        varchar category_axis PK, FK
        varchar category_code PK
    }
    accident_driver_context {
        int context_id PK
        int period_id FK
        varchar gender_axis FK
        varchar gender_code FK
        varchar experience_axis FK
        varchar experience_code FK
        varchar time_slot_axis FK
        varchar time_slot_code FK
        varchar vehicle_type_axis FK
        varchar vehicle_type_code FK
    }
    accident_driver_environment_stats {
        int context_id PK, FK
        varchar environment_axis PK, FK
        varchar environment_code PK, FK
    }
```

## 쿼리 관계도

- **파란색 화살표** · `database.py`의 실제 SQL `JOIN`과 조회 방향
- **회색 점선** · 화면에서 여러 조회에 넘기는 공통 SQL 파라미터
- **외래 키와 중복 표기** · 물리 FK 컬럼을 실제 `JOIN`에 사용하는 관계도 포함

### 차량 조회

```mermaid
flowchart LR
    models["newcar_models"] -->|"new · LEFT JOIN · model_id = id"| specs["newcar_models_specs"]
    models -->|"new · LEFT JOIN · model_id = id"| trims["newcar_models_trims<br/>model_id별 최저가·트림명 집계"]
    listings["used_cars_tbl"] -->|"used · LEFT JOIN · BINARY maker + model_name"| reference["all_cars<br/>제조사·모델별 차종 집계"]
    selected["선택한 신차 모델 ID"] -.->|"WHERE model_id = %s"| trims
    selected -.->|"WHERE model_id = %s"| includes["newcar_models_includes"]
    selected -.->|"WHERE model_id = %s"| options["newcar_models_options"]

    classDef table fill:#EAF2FF,stroke:#4775B5,color:#162D49
    classDef param fill:#F3F4F6,stroke:#77808F,color:#202733
    class models,specs,trims,listings,reference,includes,options table
    class selected param
    linkStyle 0,1,2 stroke:#3268AA,stroke-width:2px
    linkStyle 3,4,5 stroke:#78818D
```

- **`used`** · 제조사명·모델명을 키로 중고차 매물과 기준 차량 연결. [DB 조회 코드](../database.py)
- **`new`** · 물리 FK의 컬럼으로 신차 모델과 제원·트림 연결
- **신차 상세** · 모델 ID로 트림·기본 품목·선택품목을 각각 조회한 뒤, 화면에서 `trim_pk`로 묶어 표시. [차량 상세 구현](../vehicles.py)

### 교통안전 조회

```mermaid
flowchart LR
    hotspots["traffic_accident_hotspots"] -->|"hotspots · stat_year + spot_code"| hotspotRegion["safety_hotspot_region"]
    roadStats["traffic_accidents_by_road_shape"] -->|"local_road_shape_accidents · road_shape"| roadShapes["safety_road_shape"]

    district["accident_district_stats"] -->|"지역 상세 분류"| category["accident_category"]
    cross["accident_national_cross_stats"] -->|"비교 축 A · B"| category
    province["accident_province_period_stats"] -->|"시도 분류"| category
    context["accident_driver_context"] -->|"성별 · 시간대 · 차종"| category
    env["accident_driver_environment_stats"] -->|"환경 분류"| category
    context -->|"context_id"| env
    context -->|"period_id"| periods["dim_period"]
    province -->|"period_id"| periods

    classDef table fill:#EAF2FF,stroke:#4775B5,color:#162D49
    classDef lookup fill:#DCF4F0,stroke:#39837C,color:#143934
    class hotspots,roadStats,district,cross,province,context,env table
    class hotspotRegion,roadShapes,category,periods lookup
    linkStyle default stroke:#3268AA,stroke-width:2px
```

| 쿼리 | 연결 컬럼과 조건 |
| --- | --- |
| `hotspots` | 사고다발지점에서 지역 매핑으로 `(stat_year, spot_code)` `LEFT JOIN` |
| `local_road_shape_accidents` | 도로 형태별 사고와 도로 형태 기준을 `road_shape`로 `JOIN` |
| `local_district_accident_stats` | `(category_axis, category_code)`로 사고 분류 `JOIN` |
| `national_accident_cross_stats` | `(category_axis_a, category_code_a)`, `(category_axis_b, category_code_b)`로 사고 분류를 각각 `JOIN` |
| `province_period_accident_stats` | `period_id`로 집계 기간을, `(province_axis, province_code)`로 시도 분류를 `JOIN` |
| `novice_accident_patterns` | `period_id`로 집계 기간, `context_id`로 환경별 집계 `JOIN`<br/>성별·시간대·차종·환경의 축·코드 쌍으로 사고 분류 `JOIN`<br/>운전 경력과 도로 형태 여부는 `WHERE`로 필터링 |

#### 시군구 선택과 연도 조회

- **`traffic_regions`** · `safety_region`에서 시도·시군구 선택지 조회
- **`local_traffic_years`** · 선택한 시도·시군구로 한 행짜리 `region` CTE 구성
- **조회 가능한 연도** · `region` CTE를 아래 여섯 테이블과 각각 `JOIN`한 뒤 연도 결과를 `UNION`으로 통합

```mermaid
flowchart LR
    regions["safety_region"] -.->|"화면에서 시도·시군구 선택"| selected["region CTE<br/>province · district 파라미터"]
    selected -->|"JOIN USING · province + district<br/>연도 결과 UNION"| sources["traffic_accidents_by_hour<br/>safety_hotspot_region<br/>traffic_safety_index<br/>traffic_accidents_by_road_shape<br/>traffic_accidents_by_vehicle_type<br/>accident_district_stats"]

    classDef table fill:#EAF2FF,stroke:#4775B5,color:#162D49
    classDef param fill:#F3F4F6,stroke:#77808F,color:#202733
    class regions,sources table
    class selected param
    linkStyle 0 stroke:#78818D
    linkStyle 1 stroke:#3268AA,stroke-width:2px
```

- **연간 중상·경상 추이** · `local_injury_trend`의 `traffic_accidents_annual_by_severity`는 확인 시점 DB에 미구성. [DB 조회 코드](../database.py)
- **연간 부상 집계 대체** · 중상·경상 통계가 없을 때 `local_annual_injury_totals`로 `traffic_accidents_by_hour`의 부상자 수를 연도별로 합산. [교통안전 화면 구현](../traffic_safety.py)
- **도로구간 위험도** · `road_segment_safety_risk`에서 `road_risk_years`로 연도 목록, `road_risk_ranking`으로 위험도 상위 100개 구간 조회

## 차량명 매칭

- **매칭 기준** · SQL 조회 후 Python에서 제조사·모델·세대 표기를 비교해 평가와 차량 연결. [차량 매칭 코드](../vehicle_safety.py)
- **KNCAP** · 판매 중인 신차 모델과 중고차 매물 후보 조회
- **IIHS** · 연결된 신차 상세로 이동하고, 신차·중고차·연비 상세에서 수상 이력 표시. [차량 상세 구현](../vehicles.py)

```mermaid
flowchart LR
    iihs["iihs_safety_ratings"] -.->|"신차 조회·수상 이력"| newCars["newcar_models"]
    iihs -.->|"수상 이력"| usedCars["used_cars_tbl"]
    iihs -.->|"수상 이력"| efficiency["vehicle_fuel_efficiency"]
    kncap["kncap_official_assessments"] -.->|"판매 중인 신차"| newCars
    kncap -.->|"used_models 조회 후 매물 검색"| usedCars

    classDef matches fill:#F0E8FA,stroke:#8654AD,color:#37224A
    class iihs,kncap,newCars,usedCars,efficiency matches
    linkStyle default stroke:#8654AD,stroke-width:2px
```
