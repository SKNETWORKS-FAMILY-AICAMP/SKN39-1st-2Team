# 🚗 차사차사

**SKN 39기 2팀 1차 프로젝트**

차사차사는 신차 제원과 중고차 매물을 검색하고, 공시 연비·전비, IIHS·KNCAP 차량 안전 평가, 자동차보험 참조 순보험료, 지역별 교통안전 정보를 함께 살펴보는 Streamlit 자동차 구매 가이드입니다.

## 🎥 시연 영상

**"추가 예정"**

## 👥 팀 소개

| 이름 | 역할 | GitHub |
| --- | --- | --- |
|   |   |   |
|   |   |   |
|   |   |   |
|   |   |   |

## 📌 프로젝트 개요

차량 구매를 준비할 때 가격과 제원은 제조사별로, 매물은 유통 사이트별로, 안전등급과 교통안전 통계는 평가 기관별로 찾아봐야 합니다. 이 프로젝트는 구매 후보를 고르고, 유지비와 안전 정보를 함께 검토할 수 있도록 검색 화면을 구성했습니다.

- **차량 후보 고르기** · 신차, 중고차, 전기차를 제조사·모델·차종으로 검색하고 매물은 예산과 주행거리로 좁힙니다.
- **비교 기준 확인하기** · 차량별 공시 효율, IIHS 수상 이력, KNCAP 평가 결과, 차량모델 보험등급을 비교합니다. 각 자료는 평가 연식, 단위, 조사 조건과 함께 확인할 수 있습니다.
- **구매 준비하기** · 관심 지역의 사고다발지점과 교통안전지수를 살펴보고, 구매 단계별 확인 사항과 제조사 FAQ를 찾아봅니다.

## 🔎 주요 화면

| 화면 | 사용 방법 | 확인할 수 있는 정보 |
| --- | --- | --- |
| 홈 | 신차, 중고차, 안전등급, 연비, 보험등급, 지역 교통안전 중 관심 항목을 선택합니다. 어느 화면에서든 상단 차사차사 로고를 눌러 홈으로 돌아올 수 있습니다. | 제조사 수, 신차 또는 기준 차량 모델 수, 중고차 매물 수를 DB에서 집계합니다. |
| 신차 구매 정보 | 제조사·모델·차종으로 검색하고 결과에서 **View**를 선택합니다. | 모델의 최저 트림 가격, 차량 제원, 트림별 가격과 기본·선택 품목을 확인합니다. 판매 종료 모델도 선택해 볼 수 있습니다. 카탈로그 테이블이 없으면 출시연도별 공시 차량을 표시합니다. |
| 중고차 매물 검색 | 키워드와 제조사·모델·차종·연료를 선택하고, 최대 가격과 주행거리를 입력합니다. | 연식, 표시가격, 주행거리, 매매지역, 상세 매물 링크를 확인합니다. 가격과 판매 정보는 수집 시점 기준입니다. |
| 안전한 차 찾기 · IIHS | **IIHS**를 선택하고 브랜드와 차종으로 수상 차량을 검색합니다. | 평가 연식과 수상 내역, 원문을 확인합니다. 국내 신차 카탈로그와 연결된 항목은 **신차 조회**로 모델 상세를 엽니다. |
| 안전한 차 찾기 · KNCAP | **KNCAP**을 선택하고 평가 연도·브랜드로 검색합니다. 연결 후보가 있는 행에서 **차량 조회**를 선택합니다. | 종합 등급과 점수, 충돌·외부통행자·사고예방 안전성 점수와 별점, KNCAP 원문을 확인합니다. 연결된 신차와 중고차가 모두 있으면 두 유형을 전환해 봅니다. |
| 연비·전비 비교 | 효율 단위와 연료·동력 방식을 선택하고 복합·도심·고속도로 효율로 정렬합니다. | 공시 효율, 등급, 전기차의 1회 충전 주행거리와 자료에 포함된 연간 에너지비를 확인합니다. |
| 자동차 보험등급 | 제조사·차종별 모델 등급을 비교한 뒤 차량을 선택하고 차량 보험가입금액, 운전자와 기명피보험자의 나이, 등록 후 경과 연수를 입력합니다. | 조건에 따른 연간 참조 순보험료 합계, 자기차량손해 금액, 담보별 금액을 확인합니다. 실제 견적은 보험사와 가입 조건에 따라 달라집니다. |
| 지역별 교통사고 정보 | **사고다발지역** 또는 **교통안전지수**를 선택하고 연도와 시도·시군구를 좁힙니다. 지도·표·그래프 사이를 전환할 수 있습니다. | 사고 지점의 위치와 인명 피해 집계, 지역별 교통안전 점수와 A~E 등급을 봅니다. 지수는 전체 또는 보행자, 교통약자, 도로환경 등 평가 영역별로 확인할 수 있습니다. |
| 직접 둘러보기 | 자동차와 교통사고 현황 중 하나를 선택합니다. 자동차에서 전기차를 선택하면 신차와 중고차를 나눠 봅니다. | 홈의 바로가기와 같은 조회 기능을 탭에서 이용할 수 있습니다. |
| FAQ | **차량 구매 팁**이 먼저 열립니다. 차종·구매 단계·출처와 키워드로 검색하고, **자동차 FAQ**로 전환하면 사이트와 질문·답변으로 검색합니다. | 검색 결과를 페이지당 5건씩 보고 각 자료의 원문을 엽니다. |

### 사용 흐름 예시

1. 홈의 **직접 둘러보기 → 자동차 → 전기차 → 중고차**에서 예산과 최대 주행거리를 정합니다.
2. 결과의 **View**에서 차량 상세를 확인한 뒤 **연비·전비 비교**에서 동일 단위의 효율을 비교합니다.
3. 홈의 안전 메뉴에서 **IIHS** 또는 **KNCAP** 평가를 확인하고 **자동차 보험등급**에서 참조 순보험료를 비교합니다.
4. **지역별 교통사고 정보**로 주행할 지역의 안전 정보를 살펴보고 **FAQ → 차량 구매 팁**에서 계약 전 확인할 항목을 봅니다.

상세 화면 이동도와 데이터 흐름도는 UI 아키텍처 문서에서 확인할 수 있습니다. [UI 아키텍처](buy_car_project/docs/ui-architecture.md)

## 🛠️ 기술 스택

| 구분 | 기술 및 역할 |
| --- | --- |
| 앱 | Python 3.13, Streamlit 1.68.0으로 화면 전환·검색·상세 보기 구성 |
| 데이터 처리 | pandas 3.1.2로 검색 결과 정리와 표·차트 집계 |
| DB | MySQL, PyMySQL 1.1.2로 TLS 조회 연결, python-dotenv 1.2.1로 환경 설정 로딩 |
| 지도 | PyDeck 0.9.3, 시군구 경계 GeoJSON으로 사고 지점과 지역별 지수 표시 |
| 저장소 | Git·GitHub로 코드, CSV, SQL 및 설계 문서 관리 |

실행 패키지 버전은 팀 앱의 의존성 파일에서 관리합니다. [requirements-app.txt](buy_car_project/requirements-app.txt)

## 📅 개발 기록 및 진행 현황

| 날짜 | 팀 저장소에서 확인한 작업 |
| --- | --- |
| 2026-12-09 | 프로젝트 주제와 자동차·부품·안전 영역을 나눈 디렉터리 구조 구성 |
| 2026-12-10 | 중고차 DB 입력용 CSV를 추가하고 컬럼과 데이터를 수정 |
| 2026-12-11 | Streamlit 화면과 DB 조회 코드, 교통안전 지도 경계, FAQ·구매 팁 CSV, 중고차 DB 관련 SQL 반영 |
| 2026-12-12 | 차사차사 로고와 홈 이동, 검색 필터와 상세 보기, FAQ 배치, 교통안전 지도·그래프 개선을 팀 작업 폴더에 반영. MySQL 스키마, ERD 미리보기, 외래 키 추가 SQL 포함 |
| 2026-12-12 | 안전한 차 찾기에 KNCAP 평가를 추가하고 평가 결과에서 연결된 국내 신차와 중고차 매물을 조회할 수 있도록 팀 작업 폴더에 반영 |

차량안전평가 테이블이 없어도 차량 검색을 열 수 있습니다. 조회 결과에 차체 형태가 있으면 해당 필터를 표시합니다. [차량 검색 코드](buy_car_project/vehicles.py) · [DB 조회의 대체 동작](buy_car_project/database.py)

전체 WBS 및 담당자별 일정, 시연 자료, 배포 주소는 **"추가 예정"**입니다.

## 📁 팀 저장소 디렉터리 구조

```text
SKN39-1st-2Team/
├── README.md                            # 팀 저장소 소개
├── README_draft.md                      # 프로젝트 소개 및 실행 가이드 초안
└── buy_car_project/
    ├── streamlit_app.py                 # 앱 진입점, 홈과 화면 이동
    ├── database.py                      # DB 연결, 조회 쿼리, 캐시
    ├── vehicles.py                      # 신차·중고차·전기차·연비 검색
    ├── vehicle_safety.py                # IIHS·KNCAP 검색, 신차·중고차 연결
    ├── insurance.py                     # 보험등급과 참조 순보험료
    ├── traffic_safety.py                # 사고 지점 및 교통안전지수
    ├── faq.py                           # 자동차 FAQ와 구매 팁
    ├── ui_components.py                 # 공통 필터·정렬·표·상세 보기
    ├── requirements-app.txt             # 앱 실행 의존성
    ├── .env.example                     # MySQL 접속 설정 예시
    ├── .env_example                     # 초기 구조에 포함된 빈 파일
    ├── .gitignore
    ├── .streamlit/
    │   └── config.toml                   # Streamlit 화면 테마
    ├── static/
    │   └── chasachasa-logo.png            # 화면 상단 로고
    ├── data/
    │   ├── car_faq.csv
    │   ├── car_purchase_tips.csv
    │   ├── danawa_used_cars_input.csv      # MySQL 입력용 중고차 데이터
    │   └── traffic_district_boundaries.geojson
    ├── docs/
    │   ├── ui-architecture.md
    │   ├── 요구사항.md
    │   ├── ERD.md
    │   └── 화면설계.md
    ├── sql/
    │   ├── schema.sql                    # 기존 carsdb·safetydb 테이블 및 외래 키 정의
    │   ├── schema.erd.json               # 기존 스키마의 VS Code ERD Editor 미리보기
    │   ├── add_streamlit_foreign_keys.sql # 기존 테이블에 누락된 외래 키 추가
    │   └── cjh_used_cars_query_dbinput.sql # 중고차 테이블 정의 및 명칭 정리
    ├── cars/                             # 자동차 모듈 구조
    ├── parts/                            # 부품 모듈 구조
    ├── safety/                           # 안전 모듈 구조
    ├── notebooks/                        # 분석용 디렉터리
    └── view.py                           # 초기 화면 구성용 파일
```

`buy_car_project/streamlit_app.py`에서 앱을 시작하며 `static/chasachasa-logo.png`를 상단 로고로 불러옵니다. [Streamlit 진입점](buy_car_project/streamlit_app.py) · [차사차사 로고](buy_car_project/static/chasachasa-logo.png)

## 🗂️ 데이터 출처와 사용 방식

| 자료 | 출처 및 처리 | 앱에서 읽는 위치 |
| --- | --- | --- |
| 국내 신차 제원·트림 | 제조사의 공식 모델 페이지·카탈로그 등을 바탕으로 모델, 제원, 가격, 트림을 관리합니다. | `carsdb.newcar_models`와 관련 테이블 |
| 중고차 매물 | 다나와 공개 매물을 MySQL 입력용 형식으로 정리했습니다. 매물의 표시가격을 원 단위로 저장합니다. | `carsdb.used_cars_tbl` · [팀 입력 CSV](buy_car_project/data/danawa_used_cars_input.csv) |
| 연비·전비 | 공시된 복합·도심·고속 효율, 출시연도와 에너지비를 조회합니다. | `carsdb.vehicle_fuel_efficiency` |
| 차량 안전 | IIHS 수상 이력과 KNCAP 평가 연도·종합 점수·항목별 점수 및 별점을 원문과 함께 조회합니다. 차체 형태를 표시할 때는 차량안전평가의 모델 정보를 사용합니다. | `carsdb.iihs_safety_ratings`, `carsdb.kncap_official_assessments`, `safetydb.vehicle_safety_assessments` |
| 차량모델 보험등급 | 차량 기준 정보와 등급을 조회하고, 코드에 정의한 보험개발원 참조요율을 사용해 순보험료를 계산합니다. | `carsdb.all_cars` · [보험료 계산 코드](buy_car_project/insurance.py) |
| 지역별 교통안전 | 교통사고다발지역과 한국도로교통공단 교통안전지수에 SGIS 시군구 경계 데이터를 연결합니다. | `safetydb` · [시군구 경계](buy_car_project/data/traffic_district_boundaries.geojson) |
| FAQ·구매 팁 | 제조사 고객지원의 문답과 자동차365 등에서 공개한 구매 단계별 안내를 정리했습니다. | [자동차 FAQ CSV](buy_car_project/data/car_faq.csv) · [차량 구매 팁 CSV](buy_car_project/data/car_purchase_tips.csv) |

신차 제원 수집 작업에서는 2026년 12월 10일 기준 14개 제조사의 공식 페이지와 공개 자료를 검토했습니다. 제조사 자료에서 연식이나 트림 조건이 구분되는 경우에는 해당 조건을 함께 기록했습니다. 재수집 스크립트와 원본 차량 제원은 개인 작업 기록에 있으며, 팀 저장소용 정리본은 **"추가 예정"**입니다.

### Streamlit 화면별 DB 쿼리

`database.py`의 `QUERIES`에 화면의 목록 조회를, `MODEL_DETAILS`에 신차 상세 조회를 정의했습니다. 앱은 읽기 전용 MySQL 세션에서 조회하고 결과를 5분간 캐시합니다. [DB 쿼리와 세션 설정](buy_car_project/database.py)

| 화면 | 쿼리 키 | 조회 및 테이블 연결 | 호출 코드 |
| --- | --- | --- | --- |
| 홈 | `counts`, `counts_without_catalog` | `newcar_models`에서 판매 중인 제조사·모델을 집계하고 `used_cars_tbl`에서 매물 수를 셉니다. 신차 카탈로그 테이블이 없으면 제조사·모델 수는 `all_cars`에서 집계합니다. | [streamlit_app.py](buy_car_project/streamlit_app.py) |
| 신차·신차 전기차 | `new`, `body_types`, `trims`, `includes`, `options` | `newcar_models.id`를 기준으로 제원과 트림을 연결합니다. 상세 화면에서는 모델 키로 트림·기본 품목·선택품목을 조회합니다. | [vehicles.py](buy_car_project/vehicles.py) |
| 중고차·중고 전기차 | `used`, `body_types` | `used_cars_tbl`의 제조사·모델명과 `all_cars`의 같은 조합을 연결해 차종을 가져옵니다. 차종과 연결되지 않은 매물도 검색할 수 있습니다. | [vehicles.py](buy_car_project/vehicles.py) |
| 연비·전비 | `efficiency`, `body_types` | `vehicle_fuel_efficiency`에서 공시값을 조회합니다. 신차 카탈로그가 없을 때 공시 차량 목록에도 이 쿼리를 사용합니다. | [vehicles.py](buy_car_project/vehicles.py) |
| IIHS 안전등급 | `iihs`, `new` | `iihs_safety_ratings`에서 수상 차량을 가져오고, 브랜드·모델명을 정리해 국내 신차 카탈로그와 연결합니다. | [vehicle_safety.py](buy_car_project/vehicle_safety.py) |
| KNCAP 평가와 차량 조회 | `kncap`, `new`, `used_models`, `used` | `kncap_official_assessments`의 평가 차량과 신차 카탈로그·중고차의 제조사, 모델명, 확인 가능한 세대를 비교합니다. 평가 차량과 일치하는 판매 중인 신차 및 중고차 매물을 각각 표시합니다. | [평가·차량 매칭](buy_car_project/vehicle_safety.py) · [연결 화면](buy_car_project/streamlit_app.py) |
| 자동차 보험등급 | `insurance` | `all_cars.grade`를 조회해 등급을 비교하고, 상세 화면에서 참조 순보험료를 계산합니다. | [insurance.py](buy_car_project/insurance.py) |
| 지역별 교통사고 | `hotspot_years`, `hotspots`, `safety_index` | 사고다발지점과 지역 매핑을 `(stat_year, spot_code)`로 연결합니다. 교통안전지수는 별도 테이블에서 조회합니다. | [traffic_safety.py](buy_car_project/traffic_safety.py) |

`body_types`는 `safetydb.vehicle_safety_assessments`의 제조사·모델명과 차체 형태를 조회합니다. Python에서 차량 검색 결과에 이름이 일치하는 차체 정보를 표시합니다. FAQ 화면은 저장소의 CSV를 직접 읽습니다. [차체 형태 연결](buy_car_project/vehicles.py) · [FAQ 데이터 로딩](buy_car_project/faq.py)

### 중고차 DB 입력과 모델명 정리

팀의 SQL에는 `used_cars_tbl` 테이블 정의, 제조사 표기 정리, `all_cars` 기준 모델명 매핑과 적용 건수 검증이 있습니다. 모델명 규칙은 필요한 경우 세대 구분에 쓰는 연식과 트림 조건을 함께 비교합니다. 중고차 화면은 정리 후 DB에 적재된 `used_cars_tbl`을 조회합니다. [중고차 DB 작업 SQL](buy_car_project/sql/cjh_used_cars_query_dbinput.sql)

### ERD와 외래 키

팀에 옮긴 스키마와 ERD는 `carsdb`와 `safetydb`의 기존 테이블 14개와 외래 키 9개를 담고 있습니다. VS Code의 ERD Editor로 `sql/schema.erd.json`을 열면 참조 컬럼과 차량명 매칭 메모를 확인할 수 있습니다. [MySQL 스키마](buy_car_project/sql/schema.sql) · [ERD 미리보기](buy_car_project/sql/schema.erd.json)

| 외래 키가 있는 테이블 | 참조 대상 |
| --- | --- |
| `carsdb.newcar_models_specs` 및 `carsdb.newcar_models_trims` | `model_id` → `newcar_models.id` |
| `carsdb.newcar_models_includes` 및 `carsdb.newcar_models_options` | `model_id` → `newcar_models.id`, `trim_pk` → `newcar_models_trims.trim_pk` |
| `safetydb.safety_hotspot_region` | `(stat_year, spot_code)` → `traffic_accident_hotspots`의 같은 키, `(province, district)` → `safety_region`의 같은 키 |
| `safetydb.traffic_safety_index` | `(province, district)` → `safety_region`의 같은 키 |

이미 테이블이 만들어진 MySQL 8.4 DB에서는 `buy_car_project`에서 MySQL 클라이언트를 열고 `SOURCE sql/add_streamlit_foreign_keys.sql`을 실행해 누락된 외래 키를 추가할 수 있습니다. 같은 정의의 외래 키는 건너뛰고, 새 제약을 추가할 때는 기존 행의 참조 무결성을 검사합니다. `ALTER TABLE`은 암묵적으로 커밋되므로 성공한 제약 추가를 `ROLLBACK`으로 되돌릴 수 없습니다. [외래 키 추가 SQL](buy_car_project/sql/add_streamlit_foreign_keys.sql)

현재 연결된 MySQL의 `carsdb.kncap_official_assessments`에서 KNCAP 실데이터를 조회했습니다. 새 DB를 구성할 때 필요한 KNCAP 테이블 정의와 적재 절차, 해당 테이블의 ERD 반영은 **"추가 예정"**입니다. 전체 DB 초기화와 데이터 적재 절차도 **"추가 예정"**입니다.

## ⚙️ 로컬 실행

Python 3.13이 설치된 Windows PowerShell에서 실행합니다. 아래 복제 명령은 앱 코드가 들어 있는 팀 작업 브랜치를 체크아웃합니다. 팀 폴더를 이미 열었다면 `buy_car_project`로 이동해 가상환경을 만드세요.

```powershell
git clone --branch feature/cjh_02 https://github.com/SKNETWORKS-FAMILY-AICAMP/SKN39-1st-2Team.git
cd SKN39-1st-2Team/buy_car_project
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-app.txt
if (-not (Test-Path -LiteralPath '.env')) {
    Copy-Item -LiteralPath '.env.example' -Destination '.env'
}
```

차량과 교통안전 화면을 사용하려면 데이터가 적재된 `carsdb`·`safetydb`에 조회 권한이 있는 MySQL 계정을 준비하고 `buy_car_project/.env`에 값을 입력합니다. 같은 이름의 시스템 환경 변수가 있으면 앱에서 우선 적용합니다. [환경 변수 템플릿](buy_car_project/.env.example)

| 환경 변수 | 설정할 값 |
| --- | --- |
| `MYSQL_HOST` | MySQL 서버 주소 |
| `MYSQL_PORT` | 서버 포트, 기본값 `3306` |
| `MYSQL_USER` | MySQL 조회 계정 |
| `MYSQL_PASSWORD` | 해당 계정의 비밀번호 |
| `MYSQL_SSL_CA` | 서버 인증서를 검증할 때 사용할 CA 파일 경로 |

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8502
```

브라우저로 로컬 앱을 연 뒤 홈의 DB 집계와 FAQ의 CSV 검색을 확인합니다. 환경 설정과 가상환경은 팀 앱의 Git 제외 규칙으로 관리합니다. [로컬 앱](http://127.0.0.1:8502) · [Git 제외 규칙](buy_car_project/.gitignore)

2026년 12월 12일 팀 작업 폴더에서 Streamlit 서버 실행과 로고 표시를 확인했습니다. MySQL 읽기 전용 세션으로 IIHS와 KNCAP을 전환해 KNCAP 평가 56건을 조회하고, 평가 결과에 연결된 신차와 중고차 목록을 각각 열었습니다. 같은 날 기존 신차·중고차·전기차, 연비·전비, 보험등급, 교통안전 지도·그래프, FAQ와 구매 팁도 검증했습니다.

## 🔧 트러블슈팅

| 증상 | 확인할 항목 |
| --- | --- |
| `MySQL 접속 설정이 필요합니다.` | `buy_car_project/.env` 위치와 `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD` 값을 확인합니다. |
| `MySQL 데이터를 불러오지 못했습니다.` | 서버 주소·포트, TLS 연결, `carsdb`·`safetydb` 조회 권한 및 필요한 테이블을 확인합니다. |
| 신차 화면에 공시 차량 목록이 표시됩니다. | `carsdb.newcar_models`와 관련 카탈로그 테이블이 연결돼 있는지 확인합니다. |
| `KNCAP 평가 자료를 조회할 수 없습니다.` | `carsdb.kncap_official_assessments` 테이블과 MySQL 계정의 조회 권한을 확인합니다. |
| 특정 중고차의 차종이 비어 있거나 분류 결과가 적습니다. | `used_cars_tbl`과 `all_cars`의 제조사·모델명 표기와 차종 데이터를 확인합니다. |
| 교통안전지수 지도에 일부 지역이 표시되지 않습니다. | 선택한 연도·지역의 DB 자료와 시군구 경계 파일의 행정구역 이름이 연결되는지 확인합니다. |
| FAQ 및 구매 팁이 로드되지 않습니다. | `buy_car_project/data/`의 두 CSV와 컬럼 이름을 확인합니다. |

## 📎 발표 및 후속 문서

| 자료 | 상태 |
| --- | --- |
| 주요 화면 캡처와 시연 영상 | **"추가 예정"** |
| 요구사항 명세서와 화면설계 | **"추가 예정"** · [요구사항](buy_car_project/docs/요구사항.md) · [화면설계](buy_car_project/docs/화면설계.md) |
| 팀 배포 주소와 운영 환경 | **"추가 예정"** |
| 향후 개선 방향 및 팀 회고 | **"추가 예정"** |
