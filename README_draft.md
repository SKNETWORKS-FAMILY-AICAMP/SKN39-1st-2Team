# 🚗 차량 구매자를 위한...

**신차·중고차를 비교하고, 차량과 도로의 안전 정보까지 살펴볼 수 있는 자동차 구매 가이드**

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

### 필요성

차량을 구매하기 전에는 제조사별 가격과 제원, 중고차 매물, 연비·전비, 안전등급을 여러 곳에서 확인해야 합니다. 이 프로젝트는 차량을 고르는 데 필요한 정보를 검색과 비교 화면에 모으고, 거주지나 주행 지역의 교통안전 정보와 구매 팁을 함께 제공합니다.

### 목표

- 제조사·차종·예산 등 원하는 조건으로 신차와 중고차 후보를 좁힐 수 있게 합니다.
- 공시 연비·전비, IIHS 수상 이력, 보험개발원 참조요율을 비교해 구매 판단을 돕습니다.
- 사고다발지역과 교통안전지수를 지도와 표로 보여 주고, 구매 단계에서 확인할 항목을 FAQ와 구매 팁으로 제공합니다.

## 🔎 주요 기능

| 화면 | 기능 |
| --- | --- |
| 신차 구매 정보 | 제조사와 모델을 검색하고 가격, 제원, 트림, 선택품목을 확인합니다. 신차 카탈로그 테이블이 없으면 출시연도별 공시 차량을 표시합니다. |
| 중고차 매물 검색 | 제조사, 모델, 차종, 가격, 주행거리로 매물을 검색하고 상세 정보와 원문 링크를 확인합니다. |
| IIHS 차량 안전등급 | 브랜드·차종별 수상 차량을 조회합니다. 국내 신차 카탈로그와 연결된 모델은 해당 차량의 신차 상세 화면으로 이동할 수 있습니다. |
| 연비·전비 비교 | 복합·도심·고속도로 공시 효율을 같은 단위로 비교합니다. 전기차의 1회 충전 주행거리도 확인할 수 있습니다. |
| 자동차 보험등급 | 차량모델 등급을 비교하고, 보험개발원 참조요율을 바탕으로 주요 담보의 연간 순보험료와 자기차량손해 순보험료를 추정합니다. |
| 지역별 교통사고 정보 | 사고다발지역과 교통안전지수를 시도·시군구별로 조회하고 지도, 표, 그래프로 확인합니다. |
| 직접 둘러보기 | 신차·중고차·전기차·연비·전비와 지역별 교통사고 현황을 선택해 검색합니다. |
| FAQ | 자동차 FAQ와 공공기관 구매 팁을 키워드로 검색합니다. FAQ는 사이트별로, 구매 팁은 차종·구매 단계·출처별로 필터링합니다. |

## 🛠️ 기술 스택

| 구분 | 기술 |
| --- | --- |
| 언어 및 화면 | Python 3.13, Streamlit |
| 데이터베이스 및 설정 | MySQL, PyMySQL, python-dotenv |
| 데이터 처리 및 지도 | pandas, PyDeck, GeoJSON |
| 데이터 수집 | Selenium, BeautifulSoup4, pypdf |
| 배포 | Docker, Fly.io |

## 📅 WBS 및 개발 일정

| 구분 | 주요 작업 | 일정 |
| --- | --- | --- |
| 기획·설계 | 조회 항목 선정, 데이터 출처 검토, 화면 설계 | **"추가 예정"** |
| 데이터 수집·DB | 차량·매물·교통안전 데이터 수집과 정제, MySQL 연동 | **"추가 예정"** |
| 화면 구현 | 차량 상세, 안전등급, 연비·전비, 보험등급, 교통사고 지도, FAQ | **"추가 예정"** |
| 배포·문서화 | 배포 설정, 실행 가이드, 시연 자료 정리 | **"추가 예정"** |

## 📁 프로젝트 구조

```text
skn39-drive-guide/
├── streamlit_app.py          # 앱 진입점, 홈과 화면 이동
├── database.py               # MySQL 읽기 전용 조회와 캐시
├── vehicles.py               # 신차·중고차·전기차 검색과 연비·전비 비교
├── vehicle_safety.py         # IIHS 검색과 차량 상세 연결
├── insurance.py              # 보험등급 검색과 참조 순보험료 계산
├── traffic_safety.py         # 교통사고 지도, 표, 그래프
├── faq.py                    # FAQ와 구매 팁 검색
├── ui_components.py          # 공통 검색·표·상세 컴포넌트
├── data/                     # 공개 데이터 CSV, 원본 통계, 지도 경계
├── docs/ui-architecture.md   # 화면 이동과 데이터 연결
├── .streamlit/config.toml     # Streamlit 테마
├── .env.example              # MySQL 접속 설정 예시
├── requirements-app.txt      # 앱 실행 의존성
├── schema.sql                # MySQL 테이블 정의와 외래 키
├── sql/schema.erd.json        # VS Code ERD Editor 미리보기
├── Dockerfile                # 배포 이미지 구성
└── fly.toml                  # Fly.io 배포 설정
```

## 🗂️ 데이터 및 DB 구성

| 데이터 | 출처 또는 저장 위치 | 사용 화면 |
| --- | --- | --- |
| 신차 제원·트림 | 국내 제조사 공식 자료, `carsdb.newcar_models` 및 관련 테이블 | 신차·전기차 조회 |
| 중고차 매물 | 다나와 자동차 공개 매물, `carsdb.used_cars_tbl` | 중고차 매물 검색 |
| 연비·전비 공시값 | `carsdb.vehicle_fuel_efficiency` | 연비·전비 비교, 신차 공시 차량 조회 |
| 차량 안전 및 보험 | IIHS 수상 자료, 보험개발원 참조요율, `carsdb.iihs_safety_ratings`와 `carsdb.all_cars` | IIHS 차량 안전등급, 보험등급 |
| 지역별 교통안전 | 한국도로교통공단 교통안전지수, 전국교통사고다발지역표준데이터, SGIS 시군구 경계 | 지역별 교통사고 지도·표·그래프 |
| FAQ와 구매 팁 | 제조사 고객지원과 자동차365 등 공개 자료 | FAQ 및 구매 팁 검색 |

수집 자료는 저장소에서도 확인할 수 있습니다. [차량 제원](data/vehicle_specs_wide.csv) · [중고차 매물](data/danawa_used_cars.csv) · [자동차 FAQ](data/car_faq.csv) · [차량 구매 팁](data/car_purchase_tips.csv) · [시군구 경계](data/traffic_district_boundaries.geojson)

### Streamlit 화면별 DB 쿼리

화면별 목록 조회는 `QUERIES`에, 신차의 트림·기본 품목·선택품목 상세 조회는 `MODEL_DETAILS`에 정의되어 있습니다. `load_data()`와 `load_model_details()`가 읽기 전용 세션에서 조회를 실행합니다. [쿼리 정의 및 실행 코드](database.py)

| 화면 | 쿼리 | 조회 및 테이블 연결 | 호출 파일 |
| --- | --- | --- | --- |
| 홈 | `counts`, `counts_without_catalog` | `carsdb.newcar_models`의 제조사·신차 모델 수와 `carsdb.used_cars_tbl`의 매물 수를 집계합니다. 신차 카탈로그 테이블이 없으면 `carsdb.all_cars`에서 제조사·모델 수를 조회합니다. | [streamlit_app.py](streamlit_app.py) |
| 신차·신차 전기차 | `new`, `body_types`, `trims`, `includes`, `options` | `newcar_models.id`에 제원·트림의 `model_id`를 연결합니다. 상세 조회는 같은 `model_id`로 트림·기본 품목·선택품목을 가져옵니다. | [vehicles.py](vehicles.py) |
| 중고차·중고 전기차 | `used`, `body_types` | `used_cars_tbl`과 `all_cars`의 `maker`·`model_name`이 일치하면 기준 차량의 차종을 가져옵니다. | [vehicles.py](vehicles.py) |
| 연비·전비 | `efficiency`, `body_types` | `carsdb.vehicle_fuel_efficiency`에서 공시 효율을 조회합니다. 신차 카탈로그 테이블이 없을 때 공시 차량 목록에도 이 쿼리를 사용합니다. | [vehicles.py](vehicles.py) |
| IIHS 차량 안전등급 | `iihs`, `new` | `carsdb.iihs_safety_ratings`를 조회한 뒤 브랜드·모델명을 Python에서 맞춰 신차 카탈로그의 상세 화면과 연결합니다. | [vehicle_safety.py](vehicle_safety.py) |
| 자동차 보험등급 | `insurance` | `carsdb.all_cars`에서 차량모델 등급을 가져오고 참조 순보험료를 Python에서 계산합니다. | [insurance.py](insurance.py) |
| 지역별 교통사고 | `hotspot_years`, `hotspots`, `safety_index` | `safetydb.traffic_accident_hotspots`와 `safety_hotspot_region`을 통계연도·지점코드로 연결합니다. 교통안전지수는 `safetydb.traffic_safety_index`에서 조회합니다. | [traffic_safety.py](traffic_safety.py) |

`body_types`는 `safetydb.vehicle_safety_assessments`를 조회합니다. 차량 화면은 조회 결과를 제조사·모델명으로 맞춰 차체 형태를 표시합니다. FAQ와 구매 팁은 CSV에서 읽습니다. [차체 형태 연결](vehicles.py) · [FAQ 데이터 로딩](faq.py)

### ERD와 외래 키

VS Code에서 `sql/schema.erd.json`을 ERD Editor로 열면 `carsdb`와 `safetydb` 테이블 14개와 MySQL에 설정된 외래 키 9개를 확인할 수 있습니다. `schema.sql`에는 두 스키마의 테이블 정의와 `FOREIGN KEY … REFERENCES` 구문을 담았습니다. [ERD 미리보기](sql/schema.erd.json) · [MySQL 스키마](schema.sql)

테이블이 이미 만들어진 MySQL 8.4 DB에는 스키마 변경 권한과 `carsdb`의 `CREATE TEMPORARY TABLES` 권한이 있는 계정으로 외래 키 적용 스크립트를 실행합니다. 저장소 루트에서 연 MySQL 클라이언트에서는 `SOURCE sql/add_streamlit_foreign_keys.sql`을 실행합니다. 같은 정의의 제약은 건너뛰며, 추가할 외래 키는 기존 행의 참조 무결성을 검사합니다. [외래 키 ALTER 스크립트](sql/add_streamlit_foreign_keys.sql)

| 외래 키를 가진 테이블 | 참조 대상 |
| --- | --- |
| `carsdb.newcar_models_specs`, `carsdb.newcar_models_trims` | `model_id` → `newcar_models.id` |
| `carsdb.newcar_models_includes`, `carsdb.newcar_models_options` | `model_id` → `newcar_models.id`, `trim_pk` → `newcar_models_trims.trim_pk` |
| `safetydb.safety_hotspot_region` | `(stat_year, spot_code)` → `traffic_accident_hotspots(stat_year, spot_code)`, `(province, district)` → `safety_region(province, district)` |
| `safetydb.traffic_safety_index` | `(province, district)` → `safety_region(province, district)` |

중고차 매물과 기준 차량은 제조사·모델명으로 연결합니다. 2026년 12월 11일 DB에서 기준 차량의 중복 조합 126개와 일치하는 기준 차량이 없는 매물 1,348건을 확인했습니다. 중고차 차종, IIHS 안전등급, 차량안전평가에 쓰는 이름 매칭은 ERD 메모에 조회 관계로 표시했습니다. [중고차 조인 SQL](database.py) · [IIHS 차량 연결](vehicle_safety.py) · [차체 형태 연결](vehicles.py)

- **DB 초기화 및 데이터 적재 절차** · **"추가 예정"**

## ➡️ 화면 구성과 데이터 흐름

- 상단 메뉴에서 홈, 직접 둘러보기, FAQ로 이동합니다. 홈에서 신차, 중고차, IIHS, 연비·전비, 보험등급, 교통사고 화면을 열 수 있습니다.
- 차량과 교통안전 정보는 `carsdb`와 `safetydb`를 읽기 전용으로 조회해 표시합니다. FAQ와 구매 팁은 CSV를 읽고, 교통안전 지도는 DB 조회 결과에 GeoJSON 경계를 결합합니다.

화면 이동도와 데이터 흐름도는 [UI 아키텍처](docs/ui-architecture.md)에서 확인할 수 있습니다.

- **주요 화면 캡처** · **"추가 예정"**
- **요구사항 명세서** · **"추가 예정"**

## ⚙️ 실행 가이드

### 1. 저장소 복제 및 패키지 설치

Python 3.13이 설치된 Windows PowerShell에서 실행합니다.

```powershell
git clone https://github.com/yd9875/skn39-drive-guide.git
cd skn39-drive-guide
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-app.txt
```

### 2. MySQL 접속 설정

차량과 교통안전 기능을 사용하려면 `carsdb`와 `safetydb`가 준비된 MySQL 서버와 조회 권한이 있는 계정이 필요합니다. 최초 실행 시 아래 명령으로 템플릿을 복사합니다.

```powershell
Copy-Item -LiteralPath .env.example -Destination .env
```

`.env`에 `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`를 입력합니다. 서버 인증서 검증에 CA 파일을 사용하려면 `MYSQL_SSL_CA`에 파일 경로를 입력합니다. 앱은 TLS와 읽기 전용 세션을 사용하며, 같은 이름의 환경 변수가 있으면 그 값을 우선합니다. FAQ와 구매 팁은 저장소의 CSV로 조회할 수 있습니다. [환경 변수 템플릿](.env.example)

### 3. 로컬 앱 실행

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py --server.address 127.0.0.1 --server.port 8502
```

실행 후 브라우저에서 앱을 엽니다. [로컬 앱](http://127.0.0.1:8502)

### Fly.io 배포

배포 설정은 도쿄(`nrt`) 리전에서 Streamlit의 `8501` 포트를 사용합니다. 차량과 교통안전 데이터를 조회하려면 Fly.io 앱에 MySQL 접속 정보를 비밀 환경 변수로 등록해야 합니다. [배포 앱](https://skn39-drive-guide.fly.dev/) · [fly.toml](fly.toml) · [Dockerfile](Dockerfile)

```powershell
fly deploy --remote-only --ha=false
```

## 🔧 트러블슈팅

| 증상 | 확인할 항목 |
| --- | --- |
| `MySQL 접속 설정이 필요합니다.` | `.env`의 `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`와 같은 이름의 환경 변수를 확인합니다. |
| `MySQL 데이터를 불러오지 못했습니다.` | MySQL 서버 주소·포트, 계정의 조회 권한, TLS 설정을 확인합니다. |
| 신차 화면에 공시 차량 목록이 표시됩니다. | `carsdb.newcar_models`와 관련 카탈로그 테이블의 준비 여부를 확인합니다. |

## 📈 향후 개선 방향

**"추가 예정"**

## 💬 회고

**"추가 예정"**

## 📎 데이터 수집 기록

<details>
<summary>국내 판매 차량 제원과 다나와 중고차 매물 수집 기록</summary>

아래는 데이터가 만들어진 과정에 대한 기록입니다. 재수집 명령은 수집 스크립트와 보조 파일이 있는 작업 폴더에서 실행합니다.

### 국내 판매 차량 제원 수집

2026년 12월 10일 한국 시간 기준으로 14개 제조사의 국내 공식 모델 페이지와 공개 자료를 확인했습니다. 혼다와 일부 수입차는 매뉴얼 또는 출시 자료 기준이므로 해당 조건과 연식은 트림 열 및 원문에 표시됩니다.

- `data/vehicle_specs.csv`에 제조사, 모델, 트림·조건, 항목, 값, 출처 URL, 수집 방법과 수집일을 저장했습니다. 제원 항목 하나가 한 행입니다. 숫자와 단위는 출처에 표시된 형태를 최대한 유지했습니다.
- `data/vehicle_coverage.csv`에서 확인한 모델별 수집 상태와 출처를 볼 수 있습니다. 공식 목록 접근이 제한된 제조사는 확인 가능한 개별 출처를 기준으로 기록했습니다. 여러 트림에 공통으로 해당하는 값이나 트림을 특정하기 어려운 값은 트림을 비웠습니다.
- `vehicle_verified.json`에는 브라우저에서 직접 확인하거나 제조사의 공식 PDF, 매뉴얼, 보도자료에서 확인한 제원을 저장했습니다. 수동 확인한 값은 다시 실행해도 자동으로 갱신되지 않습니다.

두 CSV는 Excel에서 한글을 읽을 수 있도록 UTF-8 BOM으로 저장했습니다. 연비·전비와 주행거리를 비교할 때는 열에 표시된 단위와 트림 조건을 함께 확인하세요.

### 차량 제원 수집 다시 실행

Python 3.10 이상과 Chrome이 필요합니다. Selenium Manager가 호환 ChromeDriver를 찾거나 설치합니다. PowerShell에서 실행합니다.

```powershell
python -m pip install -r requirements.txt
python vehicle_documents.py --cache .vehicle-pdfs
python vehicle_documents.py --cache .vehicle-pdfs --hyundai-catalog
python crawl_vehicles.py --delay 3.5
```

HTML 수집에는 Selenium과 BeautifulSoup을 사용합니다. 기본값은 한 번에 한 페이지를 처리하고, 각 페이지 처리 후 3.5~4.5초를 기다립니다. 공개 PDF 다운로드에도 같은 기본 간격을 둡니다. `--workers 3`을 지정하면 독립 제조사를 최대 세 개까지 처리하고, 브라우저 탐색 시작 사이에 최소 2초의 간격을 추가로 유지합니다. 캐시는 재실행 시 재사용됩니다.

```powershell
python crawl_vehicles.py --brand 기아 --limit 3 --out sample
python crawl_vehicles.py --offline
```

접속 제한 응답이 표시된 호스트는 해당 수집 프로세스에서 일시 중단됩니다. 화면 표시와 다운로드 경로가 바뀌면 `vehicle_sources.json`과 `vehicle_documents.json`의 공식 주소를 확인하세요. 명령은 개별 HTML이나 PDF 캐시에 있는 값과 확인용 JSON을 합쳐 CSV를 생성합니다.

### 다나와 중고차 매물

`data/danawa_used_cars.csv`는 2026년 12월 10일 한국 시간에 다나와 자동차 전체 검색의 1~211페이지를 확인해 저장한 공개 매물 5,964건입니다. 엠파크시티 5,467건과 롯데렌탈 T car 497건이 확인됐습니다. 전체 검색 화면에는 6,316건이 표시됐지만, 199페이지에는 24건이 있었고 200~211페이지에는 검색 결과가 없었습니다.

표시가격은 원 단위 정수로 변환했고, 다나와의 가격 원문도 같이 남겼습니다. 매물 ID는 다나와 상세 링크의 제휴사 코드와 매물 번호를 조합했습니다. 실거래가, 차량 번호, 판매자 연락처는 포함하지 않습니다.

초기 20페이지는 Chrome에서 직접 확인했고, 이어지는 페이지는 일반 Chrome 창에서 Selenium과 BeautifulSoup으로 수집했습니다. 페이지 이동 사이에는 10초 이상의 간격을 두었습니다. `danawa_browser_capture.js`의 `danawaSnapshot()`은 현재 열린 목록 페이지를 JSON 형식으로 읽습니다. 여러 페이지에서 저장한 스냅샷은 `--capture` 인수를 반복해 한 CSV로 합칠 수 있습니다.

```powershell
python crawl_danawa_used.py --capture page_01.json --capture page_02.json
```

공개 목록이 Selenium 환경에서 열리는 경우 아래 명령으로 수집할 수 있습니다. 접속 제한이 표시되면 자동 수집을 중단합니다.

```powershell
python crawl_danawa_used.py --pages 20 --delay 10
```

전체 목록을 수집하려면 아래 명령을 실행합니다. 일반 Chrome 창에서 페이지를 순차적으로 엽니다. 기존 CSV에 있는 첫 페이지와 이어받을 마지막 페이지를 대조하고, 일치하면 다음 페이지부터 시작합니다. 진행 내역은 출력 폴더의 체크포인트에 저장됩니다. 마지막 페이지까지 확인한 뒤 고유 매물을 CSV에 저장하고, 화면 표기 수와 실제 매물 수가 다르면 두 수를 모두 출력합니다.

```powershell
python crawl_danawa_used.py --complete --delay 10
```

</details>
