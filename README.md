# SKN39-1st-2Team

History
26.12.09 - 주제 정하기 대략적인 프로젝트 구조 생성하기.

📁 프로젝트 구조 (Directory Structure)
```

📁buy_car_project/
│
├── README.md
├── .env.example              # 환경변수 예시 (.env로 복사)
│
├── 📁 docs/                  # 설계 문서
│   ├── 요구사항.md
│   ├── ERD.md
│   └── 화면설계.md
│
├── 📁 data/                  # 수집 데이터 (CSV 등)
│
├── 📁 notebooks/             # 데이터 테스트 및 분석용 노트북
│
├── 📁 sql/                   # 데이터베이스 관련 SQL
│   └── schema.sql            #  테이블 생성
│
├── 📁 cars/                  # 자동차 정보 모듈
│   ├── __init__.py
│   ├── config.py             # 환경변수 설정
│   ├── models.py             # 자동차 데이터 모델
│   ├── cars_api.py           # 자동차 API 호출
│   ├── repository.py         # DB 저장 및 조회
│   └── service.py            # DB 조회 및 API 연동 서비스
│
├── 📁 parts/                 # 자동차 부품 정보 모듈
│   ├── __init__.py
│   ├── config.py             # 환경변수 설정
│   ├── models.py             # 부품 데이터 모델
│   ├── parts_api.py          # 부품 API 호출
│   ├── repository.py         # DB 저장 및 조회
│   └── service.py            # DB 조회 및 API 연동 서비스
│
├── 📁 safety/                # 자동차 안전 정보 모듈
│   ├── __init__.py
│   ├── config.py             # 환경변수 설정
│   ├── models.py             # 안전 데이터 모델
│   ├── safety_api.py         # 안전 API 호출
│   ├── repository.py         # DB 저장 및 조회
│   └── service.py            # DB 조회 및 API 연동 서비스
│
└── view.py                   # Streamlit 화면 구성



```


