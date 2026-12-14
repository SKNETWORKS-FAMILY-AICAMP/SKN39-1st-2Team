

SET autocommit = 0;

-- 중고차 DB 생성 (다나와 기준)

create TABLE used_cars_tbl (
    used_idx       int auto_increment NOT NULL,
    maker          VARCHAR(64) NOT NULL,
    model_name        VARCHAR(128) NOT NULL,
    trim_name        VARCHAR(255) NULL,
    listing_title    VARCHAR(255) NOT NULL,
    model_year       SMALLINT UNSIGNED NULL,
    mileage_km       INT UNSIGNED NULL,
    price_krw        BIGINT UNSIGNED NULL,
    fuel             VARCHAR(32) NULL,
    transmission     VARCHAR(32) NULL,
    color            VARCHAR(32) NULL,
    region           VARCHAR(64) NULL,
    dealer_com       VARCHAR(128) NULL,
    listed_date      DATE NULL,
    detail_url       VARCHAR(2048) NOT NULL,
    crawl_method     VARCHAR(128) NOT NULL,
    collected_at_kst DATETIME NOT NULL COMMENT 'KST (UTC+09:00)',
    PRIMARY KEY (used_idx),
    KEY idx_used_cars_model (model_name),
    KEY idx_used_cars_manufacturer (maker)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8;


-- 차량 제조사명 변경
-- (예시) 쌍용(KGM) -> KG모빌리티로 변경 (all_cars 테이블에 맞추기)

select REPLACE(maker, '쌍용(KGM)', 'KG모빌리티')
from used_cars_tbl
where maker like '%쌍용(KGM)%';

UPDATE used_cars_tbl
SET maker = REPLACE(maker, '쌍용(KGM)', 'KG모빌리티')
WHERE maker LIKE '%쌍용(KGM)%';



rollback;


commit;








-- 중고차 모델명 all_cars 테이블 기준으로 변경

-- 1. 적용 대상을 고정한다.
-- 아래 구간은 테이블 생성 및 제조사명 변환 예시와 별도로 실행한다.
-- 규칙 열은 원본 제조사, 원본 모델명, 기준 제조사, 기준 모델명, 시작 연식, 끝 연식, 트림 정규식 순이다.
SET NAMES utf8mb4;
SET SESSION innodb_lock_wait_timeout = 8;
SET SESSION lock_wait_timeout = 8;
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
SET @expected_model_count = 4595;
SET @used_car_model_rules = JSON_ARRAY(
    JSON_ARRAY('현대', 'EQ900', '현대', 'G90_3세대(EQ900)_1', NULL, NULL, '^(?!.*리무진)'),
    JSON_ARRAY('현대', 'EQ900', '현대', 'G90_3세대(리무진)_3', NULL, NULL, '리무진'),
    JSON_ARRAY('현대', 'G70', '현대', 'G70_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 뉴G70', '현대', 'G70_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'G80', '현대', 'G80_2세대_2', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'G80 스포츠', '현대', 'G80_2세대_2', NULL, NULL, NULL),
    JSON_ARRAY('현대', '현대DH', '현대', 'G80_2세대(제네시스)_1', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 올뉴G80', '현대', 'G80_3세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '뉴 G80', '현대', 'G80_3세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'eG80', '현대', 'G80EV_3세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'G90', '현대', 'G90_3세대_2', NULL, NULL, '^(?!.*리무진)'),
    JSON_ARRAY('현대', 'G90', '현대', 'G90_3세대(리무진)_3', NULL, NULL, '리무진'),
    JSON_ARRAY('현대', '신형 G90', '현대', 'G90_4세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'GV60', '현대', 'GV60_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'GV70', '현대', 'GV70_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '신형 GV70', '현대', 'GV70_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'GV80', '현대', 'GV80_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '뉴 GV80', '현대', 'GV80_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'LF쏘나타', '현대', '쏘나타_7세대_LF', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'LF쏘나타 뉴라이즈', '현대', '쏘나타_7세대_LF', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'LF쏘나타 뉴라이즈 하이브리드', '현대', '쏘나타_7세대_LF', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'LF쏘나타 하이브리드', '현대', '쏘나타_7세대_LF', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'YF쏘나타 하이브  드', '현대', '쏘나타_6세대_YF', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'YF쏘나타 하이브리드', '현대', '쏘나타_6세대_YF', NULL, NULL, NULL),
    JSON_ARRAY('현대', '쏘나타 더 브릴리언트', '현대', '쏘나타_6세대_YF', NULL, NULL, NULL),
    JSON_ARRAY('현대', '쏘나타 디 엣지', '현대', '쏘나타_8세대_DN8', NULL, NULL, NULL),
    JSON_ARRAY('현대', '쏘나타 디 엣지 하이브리드', '현대', '쏘나타_8세대_DN8', NULL, NULL, NULL),
    JSON_ARRAY('현대', '쏘나타(DN8)', '현대', '쏘나타_8세대_DN8', NULL, NULL, NULL),
    JSON_ARRAY('현대', '쏘나타(DN8) 하이브리드', '현대', '쏘나타_8세대_DN8', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'i30 PD', '현대', 'I30_3세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '신형 i30', '현대', 'I30_2세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', 'i40', '현대', 'i40_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 뉴 i40', '현대', 'i40_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 럭셔리 그랜저', '현대', '그랜저_4세대_TG', NULL, NULL, NULL),
    JSON_ARRAY('현대', '그랜저HG', '현대', '그랜저_5세대_HG', NULL, NULL, NULL),
    JSON_ARRAY('현대', '그랜저HG 하이브리드', '현대', '그랜저_5세대_HG', NULL, NULL, NULL),
    JSON_ARRAY('현대', '디 올뉴그랜저', '현대', '그랜저_7세대_GN7', NULL, NULL, NULL),
    JSON_ARRAY('현대', '디 올뉴그랜저 하이브리드', '현대', '그랜저_7세대_GN7', NULL, NULL, NULL),
    JSON_ARRAY('현대', '넥쏘', '현대', '넥쏘_1세대', 2018, 2024, NULL),
    JSON_ARRAY('현대', '맥스크루즈', '현대', '맥스크루즈_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 뉴맥스크루즈', '현대', '맥스크루즈_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '베뉴', '현대', '베뉴_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '베라크루즈', '현대', '베라크루즈_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '벨로스터', '현대', '벨로스터_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '신형 벨로스터', '현대', '벨로스터_2세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '스타리아', '현대', '스타리아_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '스타리아 하이브리드', '현대', '스타리아_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 뉴스타리아', '현대', '스타리아_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 뉴스타리아 하이브리드', '현대', '스타리아_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '싼타페(CM)', '현대', '싼타페_2세대_CM', NULL, NULL, NULL),
    JSON_ARRAY('현대', '싼타페(DM)', '현대', '싼타페_3세대_DM', NULL, NULL, NULL),
    JSON_ARRAY('현대', '싼타페 더 프라임', '현대', '싼타페_3세대_DM', NULL, NULL, NULL),
    JSON_ARRAY('현대', '신형 싼타페', '현대', '싼타페_4세대_TM', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 뉴싼타페', '현대', '싼타페_4세대_TM', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 뉴싼타페 하이브리드', '현대', '싼타페_4세대_TM', NULL, NULL, NULL),
    JSON_ARRAY('현대', '디 올뉴싼타페', '현대', '싼타페_5세대_MX5', NULL, NULL, NULL),
    JSON_ARRAY('현대', '디 올뉴싼타페 하이브리드', '현대', '싼타페_5세대_MX5', NULL, NULL, NULL),
    JSON_ARRAY('현대', '아반떼AD', '현대', '아반떼_6세대_AD', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 뉴아반떼AD', '현대', '아반떼_6세대_AD', NULL, NULL, NULL),
    JSON_ARRAY('현대', '아반떼(CN7)', '현대', '아반떼_7세대_CN7', NULL, NULL, NULL),
    JSON_ARRAY('현대', '아반떼 하이브리드(CN7)', '현대', '아반떼_7세대_CN7', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 뉴아반떼(CN7)', '현대', '아반떼_7세대_CN7', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 뉴아반떼 하이브리드(CN7)', '현대', '아반떼_7세대_CN7', NULL, NULL, NULL),
    JSON_ARRAY('현대', '아슬란', '현대', '아슬란_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '아이오닉 5', '현대', '아이오닉5_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 뉴아이오닉 5', '현대', '아이오닉5_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '아이오닉 6', '현대', '아이오닉6_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '아이오닉 9', '현대', '아이오닉9_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '아이오닉 일렉트릭', '현대', '아이오닉EV_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '아이오닉 하이브리드', '현대', '아이오닉_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 뉴아이오닉 하이브리드', '현대', '아이오닉_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '신형에쿠스', '현대', '에쿠스_2세대', NULL, NULL, '^VS'),
    JSON_ARRAY('현대', '신형에쿠스', '현대', '에쿠스_2세대(리무진)', NULL, NULL, '^VL'),
    JSON_ARRAY('현대', '현대 쿠페', '현대', '제네시스쿠페_1세대', NULL, NULL, '^(200 터보|380 GT)'),
    JSON_ARRAY('현대', '엑센트 신형', '현대', '엑센트_4세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '캐스퍼', '현대', '캐스퍼_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 뉴캐스퍼', '현대', '캐스퍼_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '코나', '현대', '코나_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '코나 하이브리드', '현대', '코나_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '더 뉴코나', '현대', '코나_1세대', NULL, NULL, NULL),
    JSON_ARRAY('현대', '디 올뉴코나', '현대', '코나_2세대', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'CLS클래스(2세대)', 'MERCEDESBENZ', 'CLS_CLASS', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'CLS클래스(3세대)', 'MERCEDESBENZ', 'CLS_CLASS', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'C클래스(3세대)', 'MERCEDESBENZ', 'C_CLASS', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'C클래스(4세대)', 'MERCEDESBENZ', 'C_CLASS', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'C클래스(5세대)', 'MERCEDESBENZ', 'C_CLASS', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'E클래스(4세대)', 'MERCEDESBENZ', 'E_CLASS', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'E클래스(6세대)', 'MERCEDESBENZ', 'E_CLASS', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'GLA클래스', 'MERCEDESBENZ', 'GLA_CLASS', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'GLA클래스(2세대)', 'MERCEDESBENZ', 'GLA_CLASS', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'GLB클래스', 'MERCEDESBENZ', 'GLB_CLASS', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'GLC클래스', 'MERCEDESBENZ', 'GLC_CLASS', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'GLC클래스(2세대)', 'MERCEDESBENZ', 'GLC_CLASS', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'S클래스(5세대)', 'MERCEDESBENZ', 'S_CLASS', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'S클래스(6세대)', 'MERCEDESBENZ', 'S_CLASS', NULL, NULL, NULL),
    JSON_ARRAY('MERCEDESBENZ', 'S클래스(7세대)', 'MERCEDESBENZ', 'S_CLASS_7세대(대형)', NULL, NULL, NULL),
    JSON_ARRAY('MINI(BMW)', '컨트리맨', 'MINI(BMW)', 'COUNTRYMAN', NULL, NULL, NULL),
    JSON_ARRAY('MINI(BMW)', '컨트리맨(2세대)', 'MINI(BMW)', 'COUNTRYMAN', NULL, NULL, NULL),
    JSON_ARRAY('MINI(BMW)', '컨트리맨(3세대)', 'MINI(BMW)', 'COUNTRYMAN', NULL, NULL, NULL),
    JSON_ARRAY('MINI(BMW)', '쿠퍼(2세대)', 'MINI(BMW)', 'COOPER', NULL, NULL, NULL),
    JSON_ARRAY('MINI(BMW)', '쿠퍼(3세대)', 'MINI(BMW)', 'COOPER', NULL, NULL, NULL),
    JSON_ARRAY('MINI(BMW)', '클럽맨', 'MINI(BMW)', 'CLUBMAN', NULL, NULL, NULL),
    JSON_ARRAY('MINI(BMW)', '클럽맨(2세대)', 'MINI(BMW)', 'CLUBMAN', NULL, NULL, NULL),
    JSON_ARRAY('NISSAN', '알티마(4세대)', 'NISSAN', 'ALTIMA', NULL, NULL, NULL),
    JSON_ARRAY('NISSAN', '알티마(5세대F/L)', 'NISSAN', 'ALTIMA', NULL, NULL, NULL),
    JSON_ARRAY('PEUGEOT', '5008 (2세대)', 'PEUGEOT', '5008_2세대(다인승2)', NULL, NULL, NULL),
    JSON_ARRAY('POLESTAR', 'POLESTAR 2', 'POLESTAR', 'POLESTAR2_1세대(중형)', NULL, NULL, NULL),
    JSON_ARRAY('PORSCHE', '카이엔(2세대)', 'PORSCHE', 'CAYENNE', NULL, NULL, NULL),
    JSON_ARRAY('PORSCHE', '카이엔(3세대)', 'PORSCHE', 'CAYENNE', NULL, NULL, NULL),
    JSON_ARRAY('PORSCHE', '파나메라', 'PORSCHE', 'PANAMERA', NULL, NULL, NULL),
    JSON_ARRAY('PORSCHE', '파나메라(2세대)', 'PORSCHE', 'PANAMERA', NULL, NULL, NULL),
    JSON_ARRAY('TESLA', '모델 3', 'TESLA', 'MODEL 3', NULL, NULL, NULL),
    JSON_ARRAY('TESLA', '모델 Y', 'TESLA', 'MODEL Y', NULL, NULL, NULL),
    JSON_ARRAY('TOYOTA', '라브4(4세대)', 'TOYOTA', 'RAV4', NULL, NULL, NULL),
    JSON_ARRAY('TOYOTA', '라브4(5세대)', 'TOYOTA', 'RAV4', NULL, NULL, NULL),
    JSON_ARRAY('TOYOTA', '캠리(9세대)', 'TOYOTA', 'CAMRY', NULL, NULL, NULL),
    JSON_ARRAY('TOYOTA', '캠리(10세대)', 'TOYOTA', 'CAMRY_10세대(대형)', NULL, NULL, NULL),
    JSON_ARRAY('TOYOTA', '프리우스(3세대)', 'TOYOTA', 'PRIUS', NULL, NULL, NULL),
    JSON_ARRAY('TOYOTA', '프리우스(5세대)', 'TOYOTA', 'PRIUS', NULL, NULL, NULL),
    JSON_ARRAY('VOLKSWAGEN', '아테온', 'VOLKSWAGEN', 'ARTEON', NULL, NULL, NULL),
    JSON_ARRAY('VOLKSWAGEN', '골프(7세대)', 'VOLKSWAGEN', 'GOLF', NULL, NULL, NULL),
    JSON_ARRAY('VOLKSWAGEN', '골프(8세대)', 'VOLKSWAGEN', 'GOLF', NULL, NULL, NULL),
    JSON_ARRAY('VOLKSWAGEN', '제타(7세대)', 'VOLKSWAGEN', 'JETTA', NULL, NULL, NULL),
    JSON_ARRAY('VOLKSWAGEN', '뉴파사트(6세대)', 'VOLKSWAGEN', 'PASSAT', NULL, NULL, NULL),
    JSON_ARRAY('VOLKSWAGEN', '파사트 GT(8세대)', 'VOLKSWAGEN', 'PASSAT_8세대(더뉴파사트GT)', NULL, NULL, NULL),
    JSON_ARRAY('VOLKSWAGEN', '티구안', 'VOLKSWAGEN', 'TIGUAN', NULL, NULL, NULL),
    JSON_ARRAY('VOLVO', 'S60(3세대)', 'VOLVO', 'S60_3세대', NULL, NULL, NULL),
    JSON_ARRAY('VOLVO', 'V60 크로스컨트리(2세대)', 'VOLVO', 'V60CC_3세대', NULL, NULL, NULL),
    JSON_ARRAY('VOLVO', 'V90 크로스컨트리', 'VOLVO', 'V90CC_2세대', NULL, NULL, NULL),
    JSON_ARRAY('VOLVO', 'XC40', 'VOLVO', 'XC40_1세대', NULL, NULL, NULL),
    JSON_ARRAY('VOLVO', 'XC60(2세대)', 'VOLVO', 'XC60_2세대', NULL, NULL, NULL),
    JSON_ARRAY('VOLVO', '더 뉴 S90', 'VOLVO', 'S90_2세대', NULL, NULL, NULL)
);






START TRANSACTION;



WITH
model_rules AS (
    SELECT r.*
    FROM JSON_TABLE(
        @used_car_model_rules, '$[*]' COLUMNS (
            source_maker VARCHAR(64) PATH '$[0]',
            source_model VARCHAR(128) PATH '$[1]',
            reference_maker VARCHAR(50) PATH '$[2]',
            target_model VARCHAR(50) PATH '$[3]',
            year_from SMALLINT PATH '$[4]',
            year_to SMALLINT PATH '$[5]',
            trim_pattern VARCHAR(200) PATH '$[6]'
        )
    ) AS r
),
valid_rules AS (
    SELECT r.*
    FROM model_rules AS r
    WHERE EXISTS (
        SELECT 1
        FROM carsdb.all_cars AS a
        WHERE BINARY a.maker = BINARY r.reference_maker
          AND BINARY a.model_name = BINARY r.target_model
    )
),
candidate_models AS (
    SELECT u.used_idx, COUNT(*) AS candidate_count,
           MIN(r.reference_maker) AS reference_maker, MIN(r.target_model) AS target_model
    FROM carsdb.used_cars_tbl AS u
    JOIN valid_rules AS r
      ON BINARY u.maker = BINARY r.source_maker
     AND BINARY u.model_name = BINARY r.source_model
     AND BINARY u.model_name <> BINARY r.target_model
     AND (r.year_from IS NULL OR u.model_year BETWEEN r.year_from AND r.year_to)
     AND (r.trim_pattern IS NULL OR REGEXP_LIKE(
         CONVERT(u.trim_name USING utf8mb4) COLLATE utf8mb4_0900_ai_ci,
         CONVERT(r.trim_pattern USING utf8mb4) COLLATE utf8mb4_0900_ai_ci, 'i'
     ))
    GROUP BY u.used_idx
),
review AS (
    SELECT u.used_idx, u.maker, u.model_name AS current_model,
           c.reference_maker, c.target_model,
           CASE
             WHEN EXISTS (
                 SELECT 1 FROM carsdb.all_cars AS a
                 WHERE BINARY a.model_name = BINARY u.model_name
                   AND BINARY a.maker = BINARY u.maker
             ) THEN 'already_matched'
             WHEN c.candidate_count > 1 THEN 'ambiguous'
             WHEN c.candidate_count = 1 THEN 'same_maker'
             ELSE 'needs_review'
           END AS status
    FROM carsdb.used_cars_tbl AS u
    LEFT JOIN candidate_models AS c ON c.used_idx = u.used_idx
)
SELECT COUNT(*), JSON_ARRAYAGG(JSON_ARRAY(
    u.used_idx, u.maker, u.model_name, r.target_model, u.model_year,
    SHA2(u.trim_name, 256), SHA2(u.detail_url, 256), u.collected_at_kst
))
INTO @approved_model_count, @approved_model_rows
FROM review AS r
JOIN carsdb.used_cars_tbl AS u ON u.used_idx = r.used_idx
WHERE r.status = 'same_maker';

SELECT 'candidate_count' AS check_name, @approved_model_count AS listing_count;

-- 2. 검토한 건수와 같을 때 기존 모델명이 일치하는 행을 수정한다.
UPDATE carsdb.used_cars_tbl AS u
JOIN JSON_TABLE(@approved_model_rows, '$[*]' COLUMNS (
    used_idx INT PATH '$[0]',
    maker VARCHAR(64) PATH '$[1]',
    old_model VARCHAR(128) PATH '$[2]',
    new_model VARCHAR(50) PATH '$[3]',
    model_year SMALLINT PATH '$[4]',
    trim_hash CHAR(64) PATH '$[5]',
    detail_hash CHAR(64) PATH '$[6]',
    collected_at DATETIME PATH '$[7]'
)) AS expected
  ON u.used_idx = expected.used_idx
 AND BINARY u.maker = BINARY expected.maker
 AND (u.model_year <=> expected.model_year)
 AND (SHA2(u.trim_name, 256) <=> expected.trim_hash)
 AND SHA2(u.detail_url, 256) = expected.detail_hash
 AND u.collected_at_kst = expected.collected_at
SET u.model_name = expected.new_model
WHERE @approved_model_count = @expected_model_count
  AND BINARY u.model_name = BINARY expected.old_model
  AND EXISTS (
      SELECT 1
      FROM carsdb.all_cars AS a
      WHERE BINARY a.maker = BINARY expected.maker
        AND BINARY a.model_name = BINARY expected.new_model
  );

SET @updated_model_count = ROW_COUNT();

SELECT 'updated_rows' AS check_name, @updated_model_count AS listing_count;
SELECT 'matching_models_in_transaction' AS check_name, COUNT(*) AS listing_count
FROM carsdb.used_cars_tbl AS u
JOIN JSON_TABLE(@approved_model_rows, '$[*]' COLUMNS (
    used_idx INT PATH '$[0]',
    maker VARCHAR(64) PATH '$[1]',
    old_model VARCHAR(128) PATH '$[2]',
    new_model VARCHAR(50) PATH '$[3]',
    model_year SMALLINT PATH '$[4]',
    trim_hash CHAR(64) PATH '$[5]',
    detail_hash CHAR(64) PATH '$[6]',
    collected_at DATETIME PATH '$[7]'
)) AS expected
  ON u.used_idx = expected.used_idx
 AND BINARY u.maker = BINARY expected.maker
 AND (u.model_year <=> expected.model_year)
 AND (SHA2(u.trim_name, 256) <=> expected.trim_hash)
 AND SHA2(u.detail_url, 256) = expected.detail_hash
 AND u.collected_at_kst = expected.collected_at
WHERE BINARY u.model_name = BINARY expected.new_model
  AND EXISTS (
      SELECT 1
      FROM carsdb.all_cars AS a
      WHERE BINARY a.maker = BINARY expected.maker
        AND BINARY a.model_name = BINARY expected.new_model
  );

-- 3. 변경 건수와 모델명 일치 건수를 확인한 뒤 트랜잭션을 종료한다.
-- 세 검증 결과가 모두 4595이고 원래 모델명 백업을 저장한 다음 COMMIT을 실행한다.
-- 검증 건수가 다르면 ROLLBACK을 실행한다.
-- COMMIT;
-- ROLLBACK;

-- 커밋된 이름 재검증
SELECT 'committed_matching_models' AS check_name, COUNT(*) AS listing_count
FROM carsdb.used_cars_tbl AS u
JOIN JSON_TABLE(@approved_model_rows, '$[*]' COLUMNS (
    used_idx INT PATH '$[0]',
    maker VARCHAR(64) PATH '$[1]',
    old_model VARCHAR(128) PATH '$[2]',
    new_model VARCHAR(50) PATH '$[3]',
    model_year SMALLINT PATH '$[4]',
    trim_hash CHAR(64) PATH '$[5]',
    detail_hash CHAR(64) PATH '$[6]',
    collected_at DATETIME PATH '$[7]'
)) AS expected
  ON u.used_idx = expected.used_idx
 AND BINARY u.maker = BINARY expected.maker
 AND (u.model_year <=> expected.model_year)
 AND (SHA2(u.trim_name, 256) <=> expected.trim_hash)
 AND SHA2(u.detail_url, 256) = expected.detail_hash
 AND u.collected_at_kst = expected.collected_at
WHERE BINARY u.model_name = BINARY expected.new_model
  AND EXISTS (
      SELECT 1
      FROM carsdb.all_cars AS a
      WHERE BINARY a.maker = BINARY expected.maker
        AND BINARY a.model_name = BINARY expected.new_model
  );
