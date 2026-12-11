-- =====================================================================
-- newcar_models.model  ->  all_cars.model_name 기준 이름으로 변경 (MySQL 기준)
--
-- 규칙
--  1) brand(newcar_models) = maker(all_cars) 가 같은 것끼리만 매칭
--  2) all_cars.model_name 에서 세대 접미사(_1세대, _4세대(중형), _2 등)를 뺀
--     "기본 모델명"으로 통일  (예: 7시리즈 -> 7SERIES, 쏘나타_8세대_DN8 -> 쏘나타)
--  3) 하이브리드/쿠페/일렉트릭 등 트림·파워트레인 변형은 all_cars 에 별도 이름이
--     없으면 기본 모델명으로 매핑 (아래 [변형->기본] 주석 표시)
--  4) 이미 all_cars 와 이름이 같은 것(X4, X5, X6, X7, X1, X3, K9, EV3 ...)은
--     변경이 필요 없어서 제외
--  5) all_cars 에 대응 모델이 없는 것(i5, i4, XM, Z4, EV 계열 일부, 타스만 등)은
--     변경하지 않음 -> 맨 아래 [미매칭] 목록 참고
--
-- 실행 전 백업 권장:  CREATE TABLE newcar_models_bak AS SELECT * FROM newcar_models;
-- =====================================================================

START TRANSACTION;

DROP TEMPORARY TABLE IF EXISTS tmp_model_map;
CREATE TEMPORARY TABLE tmp_model_map (
    brand      VARCHAR(100) NOT NULL,
    old_model  VARCHAR(200) NOT NULL,
    new_model  VARCHAR(200) NOT NULL,
    PRIMARY KEY (brand, old_model)
);

INSERT INTO tmp_model_map (brand, old_model, new_model) VALUES
-- ---------------- BMW ----------------
('BMW', '1시리즈', '1SERIES'),
('BMW', '2시리즈', '2SERIES'),
('BMW', '3시리즈', '3SERIES'),
('BMW', '4시리즈', '4SERIES'),
('BMW', '5시리즈', '5SERIES'),
('BMW', '7시리즈', '7SERIES'),
-- ---------------- KG모빌리티 ----------------
('KG모빌리티', '액티언 하이브리드', '액티언'),          -- [변형->기본]
('KG모빌리티', '토레스 EVX', '토레스EVX'),
('KG모빌리티', '토레스 하이브리드', '토레스'),          -- [변형->기본]
('KG모빌리티', '무쏘 EV', '무쏘_1세대_1'),              -- [사용자 지정]
('KG모빌리티', '렉스턴 뉴 아레나', '렉스턴_2세대'),     -- [사용자 지정]
-- ---------------- LEXUS(TOYOTA) ----------------
('LEXUS(TOYOTA)', 'ES 300h', 'ES'),                     -- [변형->기본]
('LEXUS(TOYOTA)', 'ES 350e·500e', 'ES'),                -- [변형->기본]
('LEXUS(TOYOTA)', 'ES 350h', 'ES'),                     -- [변형->기본]
('LEXUS(TOYOTA)', 'NX 350h', 'NX'),                     -- [변형->기본]
('LEXUS(TOYOTA)', 'RX 350h', 'RX'),                     -- [변형->기본]
-- ---------------- MERCEDESBENZ ----------------
('MERCEDESBENZ', 'A클래스', 'A_CLASS'),
('MERCEDESBENZ', 'C클래스', 'C_CLASS'),
('MERCEDESBENZ', 'E클래스', 'E_CLASS'),
('MERCEDESBENZ', 'S클래스', 'S_CLASS'),
('MERCEDESBENZ', '더 뉴 S클래스', 'S_CLASS'),
('MERCEDESBENZ', 'CLA', 'CLA_CLASS'),
('MERCEDESBENZ', '신형 CLA', 'CLA_CLASS'),
('MERCEDESBENZ', 'GLA', 'GLA_CLASS'),
('MERCEDESBENZ', 'GLB', 'GLB_CLASS'),
('MERCEDESBENZ', 'GLC', 'GLC_CLASS'),
('MERCEDESBENZ', 'GLC 쿠페', 'GLC_CLASS'),              -- [변형->기본]
('MERCEDESBENZ', 'GLE', 'GLE'),
('MERCEDESBENZ', 'GLE 쿠페', 'GLE'),                    -- [변형->기본]
-- ---------------- MINI(BMW) ----------------
('MINI(BMW)', '컨트리맨', 'COUNTRYMAN'),
('MINI(BMW)', '컨트리맨 일렉트릭', 'COUNTRYMAN'),       -- [변형->기본]
('MINI(BMW)', '쿠퍼', 'COOPER'),
('MINI(BMW)', '쿠퍼 일렉트릭', 'COOPER'),               -- [변형->기본]
('MINI(BMW)', '쿠퍼 컨버터블', 'COOPER'),               -- [변형->기본]
-- ---------------- PEUGEOT ----------------
('PEUGEOT', '5008 스마트 하이브리드', '5008'),          -- [변형->기본]
-- ---------------- POLESTAR ----------------
('POLESTAR', '폴스타 4', 'POLESTAR4'),
-- ---------------- TESLA ----------------
('TESLA', '모델 Y', 'MODEL Y'),
('TESLA', '모델 3', 'MODEL 3'),
-- ---------------- TOYOTA ----------------
('TOYOTA', 'RAV4 하이브리드', 'RAV4'),                  -- [변형->기본]
('TOYOTA', '캠리', 'CAMRY'),
-- ---------------- VOLVO ----------------
('VOLVO', 'EX30 크로스컨트리', 'EX30'),                 -- [변형->기본]
('VOLVO', 'V60 크로스컨트리', 'V60CC'),
-- ---------------- 기아 ----------------
('기아', 'K8 하이브리드', 'K8'),                        -- [변형->기본]
('기아', 'K5 하이브리드', 'K5'),                        -- [변형->기본]
('기아', '레이 EV', '레이'),                            -- [변형->기본]
('기아', '니로 하이브리드', '니로'),                    -- [변형->기본]
('기아', '셀토스 하이브리드', '셀토스'),                -- [변형->기본]
('기아', '쏘렌토 하이브리드', '쏘렌토'),                -- [변형->기본]
('기아', '스포티지 하이브리드', '스포티지'),            -- [변형->기본]
('기아', '카니발 하이브리드', '카니발'),                -- [변형->기본]
-- ---------------- 르노코리아 ----------------
('르노코리아', '그랑 콜레오스', '그랑콜레오스'),
('르노코리아', '그랑 콜레오스 하이브리드', '그랑콜레오스'), -- [변형->기본]
-- ---------------- 한국GM ----------------
('한국GM', '트랙스 크로스오버', '트랙스크로스오버'),
-- ---------------- 현대 ----------------
('현대', '싼타페 하이브리드', '싼타페'),                -- [변형->기본]
('현대', '팰리세이드 하이브리드', '팰리세이드'),        -- [변형->기본]
('현대', '쏘나타 디 엣지', '쏘나타'),
('현대', '쏘나타 하이브리드', '쏘나타'),                -- [변형->기본]
('현대', '코나 일렉트릭', '코나EV'),
('현대', '코나 하이브리드', '코나'),                    -- [변형->기본]
('현대', 'GV80 쿠페', 'GV80'),                          -- [변형->기본]
('현대', 'GV80 하이브리드', 'GV80'),                    -- [변형->기본]
('현대', '스타리아 투어러', '스타리아'),
('현대', '스타리아 투어러 하이브리드', '스타리아'),     -- [변형->기본]
('현대', '캐스퍼 일렉트릭', '캐스퍼일렉트릭'),
('현대', 'GV70 일렉트리파이드', 'GV70EV'),
('현대', '아반떼 하이브리드', '아반떼'),                -- [변형->기본]
('현대', '디 올 뉴 아반떼', '아반떼'),
('현대', '디 올 뉴 아반떼 하이브리드', '아반떼'),       -- [변형->기본]
('현대', '투싼 하이브리드', '투싼'),                    -- [변형->기본]
('현대', '디 올 뉴 투싼', '투싼'),
('현대', '디 올 뉴 투싼 하이브리드', '투싼'),           -- [변형->기본]
('현대', '그랜저 하이브리드', '그랜저'),                -- [변형->기본]
('현대', '아이오닉 5', '아이오닉5'),
('현대', '아이오닉 6', '아이오닉6'),
('현대', '아이오닉 9', '아이오닉9'),
('현대', 'G80 일렉트리파이드', 'G80EV'),
('현대', 'G70 슈팅브레이크', 'G70');                    -- [변형->기본]

-- 실제 변경
UPDATE newcar_models AS n
JOIN   tmp_model_map AS m
       ON  n.brand = m.brand
       AND n.model = m.old_model
SET    n.sub_model = m.new_model;

DROP TEMPORARY TABLE IF EXISTS tmp_model_map;

COMMIT;

select * from newcar_models;

-- =====================================================================
-- 검증: all_cars 에 대응되지 않는 newcar_models 확인
--  (model_name 이 '모델명' 이거나 '모델명_...' 형태로 시작하면 대응된 것으로 봄)
-- =====================================================================
SELECT n.brand, n.model
FROM   newcar_models AS n
WHERE  NOT EXISTS (
         SELECT 1
         FROM   all_cars AS a
         WHERE  a.maker = n.brand
           AND (a.model_name = n.model
                OR a.model_name LIKE CONCAT(REPLACE(REPLACE(n.model, '\\', '\\\\'), '_', '\\_'), '\\_%'))
       )
ORDER BY n.brand, n.model;

-- =====================================================================
-- [미매칭] all_cars 에 같은 모델이 없어 변경하지 않은 항목 (참고)
--  BMW           : i5, i4, 8시리즈, XM, Z4, i7, iX, iX1, iX2, X2
--  LEXUS         : UX 300h
--  MERCEDESBENZ  : AMG GT 4도어 쿠페, AMG GT 쿠페, EQE SUV, CLE, EQA, EQB, EQE,
--                  EQS SUV, G 580 EQ, G클래스, GLS, SL
--  MINI(BMW)     : 에이스맨
--  TOYOTA        : 크라운
--  VOLVO         : ES90, EX90
--  기아          : 타스만
--  르노코리아    : 아르카나, 아르카나 하이브리드
--  한국GM        : 콜로라도
--  현대          : GV90
-- =====================================================================
