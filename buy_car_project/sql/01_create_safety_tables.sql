-- MySQL 8.4. 팀 safetydb의 영문 컬럼과 키·제약조건을 반영한 초기 생성 SQL입니다.
-- DBA가 safetydb를 만든 뒤 새 DB에서 실행합니다.
SET NAMES utf8mb4 COLLATE utf8mb4_0900_as_cs;
USE safetydb;

-- 집계 기간
CREATE TABLE IF NOT EXISTS `dim_period` (
    `period_id` int unsigned NOT NULL,
    `start_year` smallint unsigned NOT NULL,
    `end_year` smallint unsigned NOT NULL,
    PRIMARY KEY (`period_id`),
    UNIQUE KEY `시작연도` (`start_year`, `end_year`),
    CONSTRAINT `dim_period_chk_1` CHECK ((`start_year` <= `end_year`))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- 도로구간별 연간 위험도와 원본 WKT
CREATE TABLE IF NOT EXISTS `road_segment_safety_risk` (
    `segment_link_id` varchar(64) NOT NULL,
    `stat_year` smallint unsigned NOT NULL,
    `fatal_accident_count` int unsigned NOT NULL,
    `serious_injury_accident_count` int unsigned NOT NULL,
    `minor_injury_accident_count` int unsigned NOT NULL,
    `reported_injury_accident_count` int unsigned NOT NULL,
    `death_count` int unsigned NOT NULL,
    `serious_injury_count` int unsigned NOT NULL,
    `minor_injury_count` int unsigned NOT NULL,
    `reported_injury_count` int unsigned NOT NULL,
    `link_length_m` decimal(18,8) NOT NULL,
    `geometry_wkt` mediumtext NOT NULL,
    `road_risk_index` decimal(14,4) NOT NULL,
    PRIMARY KEY (`stat_year`, `segment_link_id`),
    CONSTRAINT `ck_segment_risk_length` CHECK ((`link_length_m` > 0)),
    CONSTRAINT `ck_segment_risk_score` CHECK ((`road_risk_index` >= 0)),
    CONSTRAINT `ck_segment_risk_wkt` CHECK ((char_length(trim(`geometry_wkt`)) > 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- 시도·시군구 표준 지역 목록
CREATE TABLE IF NOT EXISTS `safety_region` (
    `province` varchar(24) NOT NULL,
    `district` varchar(48) NOT NULL,
    PRIMARY KEY (`province`, `district`),
    CONSTRAINT `ck_safety_region_name` CHECK (((char_length(trim(`province`)) > 0) and (char_length(trim(`district`)) > 0) and (`province` <> _utf8mb4'합계') and (`district` <> _utf8mb4'합계')))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- 도로형태 및 대분류
CREATE TABLE IF NOT EXISTS `safety_road_shape` (
    `road_shape` varchar(32) NOT NULL,
    `road_shape_group` varchar(24) NOT NULL,
    PRIMARY KEY (`road_shape`),
    CONSTRAINT `ck_safety_road_shape_group` CHECK ((`road_shape_group` in (_utf8mb4'단일로',_utf8mb4'교차로',_utf8mb4'철길건널목',_utf8mb4'기타/불명')))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- 지자체 사고다발지점과 GeoJSON
CREATE TABLE IF NOT EXISTS `traffic_accident_hotspots` (
    `stat_year` smallint unsigned NOT NULL,
    `spot_code` varchar(32) NOT NULL,
    `record_source` varchar(32) NOT NULL,
    `afos_fid` varchar(32) NOT NULL,
    `afos_id` varchar(32) NOT NULL,
    `legal_dong_code` char(10) NOT NULL,
    `district_code` char(5) NOT NULL,
    `source_region_name` varchar(100) NOT NULL,
    `spot_name` varchar(255) NOT NULL,
    `accident_count` int unsigned NOT NULL,
    `casualty_count` int unsigned NOT NULL,
    `death_count` int unsigned NOT NULL,
    `serious_injury_count` int unsigned NOT NULL,
    `minor_injury_count` int unsigned NOT NULL,
    `reported_injury_count` int unsigned NOT NULL,
    `longitude` decimal(16,12) NOT NULL,
    `latitude` decimal(16,12) NOT NULL,
    `geometry_json` json NOT NULL,
    KEY `idx_hotspot_region_year` (`district_code`, `stat_year`),
    PRIMARY KEY (`stat_year`, `spot_code`),
    CONSTRAINT `ck_safety_hotspot_casualties` CHECK ((`casualty_count` = (((`death_count` + `serious_injury_count`) + `minor_injury_count`) + `reported_injury_count`))),
    CONSTRAINT `ck_safety_hotspot_coordinates` CHECK (((`longitude` between -(180) and 180) and (`latitude` between -(90) and 90)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- TAAS·TMACS 공통 분류 및 상위 분류
CREATE TABLE IF NOT EXISTS `accident_category` (
    `category_axis` varchar(24) NOT NULL,
    `category_code` varchar(160) NOT NULL,
    `display_name` varchar(160) NOT NULL,
    `numeric_code` tinyint unsigned NULL,
    `taas_category_name` varchar(160) NULL,
    `tmacs_category_name` varchar(160) NULL,
    `parent_category_code` varchar(160) NULL,
    `standard_road_shape` varchar(32) NULL,
    PRIMARY KEY (`category_axis`, `category_code`),
    UNIQUE KEY `분류축` (`category_axis`, `numeric_code`),
    KEY `분류축_2` (`category_axis`, `parent_category_code`),
    KEY `표준도로형태` (`standard_road_shape`),
    CONSTRAINT `accident_category_ibfk_1` FOREIGN KEY (`category_axis`, `parent_category_code`)
        REFERENCES `accident_category` (`category_axis`, `category_code`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_category_ibfk_2` FOREIGN KEY (`standard_road_shape`)
        REFERENCES `safety_road_shape` (`road_shape`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_category_chk_1` CHECK ((`category_axis` in (_utf8mb4'시도',_utf8mb4'연령대',_utf8mb4'성별',_utf8mb4'경력',_utf8mb4'시간대',_utf8mb4'차종',_utf8mb4'차량용도',_utf8mb4'기상',_utf8mb4'노면',_utf8mb4'도로종류',_utf8mb4'도로형태'))),
    CONSTRAINT `accident_category_chk_2` CHECK (((`category_axis` in (_utf8mb4'시간대',_utf8mb4'경력',_utf8mb4'차종')) = (`numeric_code` is not null))),
    CONSTRAINT `accident_category_chk_3` CHECK (((`category_axis` = _utf8mb4'도로형태') = (`standard_road_shape` is not null))),
    CONSTRAINT `accident_category_chk_4` CHECK (((`parent_category_code` is null) or ((`category_axis` = _utf8mb4'차량용도') and (`parent_category_code` <> `category_code`))))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- 사고다발지점과 표준 지역을 연결
CREATE TABLE IF NOT EXISTS `safety_hotspot_region` (
    `stat_year` smallint unsigned NOT NULL,
    `spot_code` varchar(32) NOT NULL,
    `province` varchar(24) NOT NULL,
    `district` varchar(48) NOT NULL,
    KEY `idx_safety_hotspot_reporting_region` (`province`, `district`, `stat_year`),
    PRIMARY KEY (`stat_year`, `spot_code`),
    CONSTRAINT `fk_safety_hotspot_region_spot` FOREIGN KEY (`stat_year`, `spot_code`)
        REFERENCES `traffic_accident_hotspots` (`stat_year`, `spot_code`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `fk_safety_hotspot_reporting_region` FOREIGN KEY (`province`, `district`)
        REFERENCES `safety_region` (`province`, `district`) ON DELETE NO ACTION ON UPDATE NO ACTION
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- 시군구·2시간 구간별 사고 집계
CREATE TABLE IF NOT EXISTS `traffic_accidents_by_hour` (
    `stat_year` smallint unsigned NOT NULL,
    `province` varchar(24) NOT NULL,
    `district` varchar(48) NOT NULL,
    `start_hour` tinyint unsigned NOT NULL,
    `accident_count` int unsigned NOT NULL,
    `death_count` int unsigned NOT NULL,
    `injury_count` int unsigned NOT NULL,
    KEY `idx_safety_hour_region_year` (`province`, `district`, `stat_year`, `start_hour`),
    PRIMARY KEY (`stat_year`, `province`, `district`, `start_hour`),
    CONSTRAINT `fk_safety_hour_region` FOREIGN KEY (`province`, `district`)
        REFERENCES `safety_region` (`province`, `district`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `ck_safety_hour_bucket` CHECK (((`start_hour` between 0 and 22) and ((`start_hour` % 2) = 0)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- 시군구·도로형태별 사고 집계
CREATE TABLE IF NOT EXISTS `traffic_accidents_by_road_shape` (
    `stat_year` smallint unsigned NOT NULL,
    `province` varchar(24) NOT NULL,
    `district` varchar(48) NOT NULL,
    `road_shape` varchar(32) NOT NULL,
    `accident_count` int unsigned NOT NULL,
    `death_count` int unsigned NOT NULL,
    `injury_count` int unsigned NOT NULL,
    KEY `fk_traffic_road_shape_code` (`road_shape`),
    KEY `idx_region_year` (`province`, `district`, `stat_year`),
    PRIMARY KEY (`stat_year`, `province`, `district`, `road_shape`),
    CONSTRAINT `fk_traffic_road_shape_code` FOREIGN KEY (`road_shape`)
        REFERENCES `safety_road_shape` (`road_shape`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `fk_traffic_road_shape_region` FOREIGN KEY (`province`, `district`)
        REFERENCES `safety_region` (`province`, `district`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `ck_traffic_road_shape_year` CHECK ((`stat_year` in (2021,2022,2023,2024,2025)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- 시군구·가해운전자 차종별 사고 집계
CREATE TABLE IF NOT EXISTS `traffic_accidents_by_vehicle_type` (
    `stat_year` smallint unsigned NOT NULL,
    `province` varchar(24) NOT NULL,
    `district` varchar(48) NOT NULL,
    `at_fault_vehicle_type` varchar(32) NOT NULL,
    `accident_count` int unsigned NOT NULL,
    `death_count` int unsigned NOT NULL,
    `injury_count` int unsigned NOT NULL,
    KEY `idx_region_year` (`province`, `district`, `stat_year`),
    PRIMARY KEY (`stat_year`, `province`, `district`, `at_fault_vehicle_type`),
    CONSTRAINT `fk_traffic_vehicle_type_region` FOREIGN KEY (`province`, `district`)
        REFERENCES `safety_region` (`province`, `district`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `ck_traffic_vehicle_type_category` CHECK ((`at_fault_vehicle_type` in (_utf8mb4'승용차',_utf8mb4'승합차',_utf8mb4'화물차',_utf8mb4'특수차',_utf8mb4'이륜차',_utf8mb4'사륜오토바이(ATV)',_utf8mb4'원동기장치자전거',_utf8mb4'자전거',_utf8mb4'개인형이동장치(PM)',_utf8mb4'건설기계',_utf8mb4'농기계',_utf8mb4'기타/불명'))),
    CONSTRAINT `ck_traffic_vehicle_type_year` CHECK ((`stat_year` in (2021,2022,2023,2024,2025)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- 시군구 교통안전 점수와 등급
CREATE TABLE IF NOT EXISTS `traffic_safety_index` (
    `stat_year` smallint unsigned NOT NULL,
    `province` varchar(24) NOT NULL,
    `district` varchar(48) NOT NULL,
    `district_group` varchar(48) NOT NULL,
    `overall_score` decimal(5,2) NULL,
    `group_rank` smallint unsigned NULL,
    `overall_grade` char(1) NULL,
    `commercial_vehicle_score` decimal(5,2) NULL,
    `commercial_vehicle_grade` char(1) NULL,
    `bicycle_motorcycle_score` decimal(5,2) NULL,
    `bicycle_motorcycle_grade` char(1) NULL,
    `pedestrian_score` decimal(5,2) NULL,
    `pedestrian_grade` char(1) NULL,
    `vulnerable_user_score` decimal(5,2) NULL,
    `vulnerable_user_grade` char(1) NULL,
    `driver_score` decimal(5,2) NULL,
    `driver_grade` char(1) NULL,
    `road_environment_score` decimal(5,2) NULL,
    `road_environment_grade` char(1) NULL,
    KEY `idx_safety_index_region_year` (`province`, `district`, `stat_year`),
    PRIMARY KEY (`stat_year`, `province`, `district`),
    CONSTRAINT `fk_safety_index_region` FOREIGN KEY (`province`, `district`)
        REFERENCES `safety_region` (`province`, `district`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `ck_safety_index_grades` CHECK (((`overall_grade` in (_utf8mb4'A',_utf8mb4'B',_utf8mb4'C',_utf8mb4'D',_utf8mb4'E')) and (`commercial_vehicle_grade` in (_utf8mb4'A',_utf8mb4'B',_utf8mb4'C',_utf8mb4'D',_utf8mb4'E')) and (`bicycle_motorcycle_grade` in (_utf8mb4'A',_utf8mb4'B',_utf8mb4'C',_utf8mb4'D',_utf8mb4'E')) and (`pedestrian_grade` in (_utf8mb4'A',_utf8mb4'B',_utf8mb4'C',_utf8mb4'D',_utf8mb4'E')) and (`vulnerable_user_grade` in (_utf8mb4'A',_utf8mb4'B',_utf8mb4'C',_utf8mb4'D',_utf8mb4'E')) and (`driver_grade` in (_utf8mb4'A',_utf8mb4'B',_utf8mb4'C',_utf8mb4'D',_utf8mb4'E')) and (`road_environment_grade` in (_utf8mb4'A',_utf8mb4'B',_utf8mb4'C',_utf8mb4'D',_utf8mb4'E')))),
    CONSTRAINT `ck_safety_index_rank` CHECK ((`group_rank` > 0)),
    CONSTRAINT `ck_safety_index_scores` CHECK (((`overall_score` between 0 and 100) and (`commercial_vehicle_score` between 0 and 100) and (`bicycle_motorcycle_score` between 0 and 100) and (`pedestrian_score` between 0 and 100) and (`vulnerable_user_score` between 0 and 100) and (`driver_score` between 0 and 100) and (`road_environment_score` between 0 and 100)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- TAAS 시군구별 사고 교차 집계
CREATE TABLE IF NOT EXISTS `accident_district_stats` (
    `stat_year` smallint unsigned NOT NULL,
    `province` varchar(24) NOT NULL,
    `district` varchar(48) NOT NULL,
    `category_axis` varchar(24) NOT NULL,
    `category_code` varchar(160) NOT NULL,
    `accident_count` int unsigned NULL,
    `death_count` int unsigned NULL,
    `injury_count` int unsigned NULL,
    PRIMARY KEY (`stat_year`, `province`, `district`, `category_axis`, `category_code`),
    KEY `분류축` (`category_axis`, `category_code`),
    KEY `시도` (`province`, `district`),
    CONSTRAINT `accident_district_stats_ibfk_1` FOREIGN KEY (`province`, `district`)
        REFERENCES `safety_region` (`province`, `district`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_district_stats_ibfk_2` FOREIGN KEY (`category_axis`, `category_code`)
        REFERENCES `accident_category` (`category_axis`, `category_code`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_district_stats_chk_1` CHECK ((`category_axis` in (_utf8mb4'기상',_utf8mb4'연령대',_utf8mb4'노면',_utf8mb4'차량용도')))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- TMACS 성별·경력·시간대·차종 조합
CREATE TABLE IF NOT EXISTS `accident_driver_context` (
    `context_id` int unsigned NOT NULL AUTO_INCREMENT,
    `period_id` int unsigned NOT NULL,
    `gender_axis` varchar(24) NOT NULL DEFAULT '성별',
    `gender_code` varchar(160) NOT NULL,
    `experience_axis` varchar(24) NOT NULL DEFAULT '경력',
    `experience_code` varchar(160) NOT NULL,
    `time_slot_axis` varchar(24) NOT NULL DEFAULT '시간대',
    `time_slot_code` varchar(160) NOT NULL,
    `vehicle_type_axis` varchar(24) NOT NULL DEFAULT '차종',
    `vehicle_type_code` varchar(160) NOT NULL,
    PRIMARY KEY (`context_id`),
    KEY `경력축` (`experience_axis`, `experience_code`),
    UNIQUE KEY `기간ID` (`period_id`, `gender_code`, `experience_code`, `time_slot_code`, `vehicle_type_code`),
    KEY `성별축` (`gender_axis`, `gender_code`),
    KEY `시간대축` (`time_slot_axis`, `time_slot_code`),
    KEY `차종축` (`vehicle_type_axis`, `vehicle_type_code`),
    CONSTRAINT `accident_driver_context_ibfk_1` FOREIGN KEY (`period_id`)
        REFERENCES `dim_period` (`period_id`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_driver_context_ibfk_2` FOREIGN KEY (`gender_axis`, `gender_code`)
        REFERENCES `accident_category` (`category_axis`, `category_code`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_driver_context_ibfk_3` FOREIGN KEY (`experience_axis`, `experience_code`)
        REFERENCES `accident_category` (`category_axis`, `category_code`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_driver_context_ibfk_4` FOREIGN KEY (`time_slot_axis`, `time_slot_code`)
        REFERENCES `accident_category` (`category_axis`, `category_code`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_driver_context_ibfk_5` FOREIGN KEY (`vehicle_type_axis`, `vehicle_type_code`)
        REFERENCES `accident_category` (`category_axis`, `category_code`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_driver_context_chk_1` CHECK ((`gender_axis` = _utf8mb4'성별')),
    CONSTRAINT `accident_driver_context_chk_2` CHECK ((`experience_axis` = _utf8mb4'경력')),
    CONSTRAINT `accident_driver_context_chk_3` CHECK ((`time_slot_axis` = _utf8mb4'시간대')),
    CONSTRAINT `accident_driver_context_chk_4` CHECK ((`vehicle_type_axis` = _utf8mb4'차종'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- TAAS 전국 범위의 두 분류를 교차 집계
CREATE TABLE IF NOT EXISTS `accident_national_cross_stats` (
    `stat_year` smallint unsigned NOT NULL,
    `aggregation_type` varchar(32) NOT NULL,
    `category_axis_a` varchar(24) NOT NULL,
    `category_code_a` varchar(160) NOT NULL,
    `category_axis_b` varchar(24) NOT NULL,
    `category_code_b` varchar(160) NOT NULL,
    `accident_count` int unsigned NOT NULL,
    `death_count` int unsigned NOT NULL,
    `injury_count` int unsigned NOT NULL,
    PRIMARY KEY (`stat_year`, `aggregation_type`, `category_code_a`, `category_code_b`),
    KEY `분류축A` (`category_axis_a`, `category_code_a`),
    KEY `분류축B` (`category_axis_b`, `category_code_b`),
    CONSTRAINT `accident_national_cross_stats_ibfk_1` FOREIGN KEY (`category_axis_a`, `category_code_a`)
        REFERENCES `accident_category` (`category_axis`, `category_code`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_national_cross_stats_ibfk_2` FOREIGN KEY (`category_axis_b`, `category_code_b`)
        REFERENCES `accident_category` (`category_axis`, `category_code`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_national_cross_stats_chk_1` CHECK ((((`aggregation_type` = _utf8mb4'연령대×시간대') and (`category_axis_a` = _utf8mb4'연령대') and (`category_axis_b` = _utf8mb4'시간대')) or ((`aggregation_type` = _utf8mb4'연령대×차종') and (`category_axis_a` = _utf8mb4'연령대') and (`category_axis_b` = _utf8mb4'차종')) or ((`aggregation_type` = _utf8mb4'차종×시간대') and (`category_axis_a` = _utf8mb4'차종') and (`category_axis_b` = _utf8mb4'시간대')) or ((`aggregation_type` = _utf8mb4'차량용도×시간대') and (`category_axis_a` = _utf8mb4'차량용도') and (`category_axis_b` = _utf8mb4'시간대')) or ((`aggregation_type` = _utf8mb4'경력×시간대') and (`category_axis_a` = _utf8mb4'경력') and (`category_axis_b` = _utf8mb4'시간대'))))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- TMACS 기간별 시도 사고 및 중대사고 집계
CREATE TABLE IF NOT EXISTS `accident_province_period_stats` (
    `period_id` int unsigned NOT NULL,
    `province_axis` varchar(24) NOT NULL DEFAULT '시도',
    `province_code` varchar(24) NOT NULL,
    `accident_count` int unsigned NOT NULL,
    `major_accident_count` int unsigned NOT NULL,
    `serious_passenger_accident_count` int unsigned NOT NULL,
    `serious_freight_accident_count` int unsigned NOT NULL,
    `death_count` int unsigned NOT NULL,
    PRIMARY KEY (`period_id`, `province_code`),
    KEY `시도분류축` (`province_axis`, `province_code`),
    CONSTRAINT `accident_province_period_stats_ibfk_1` FOREIGN KEY (`period_id`)
        REFERENCES `dim_period` (`period_id`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_province_period_stats_ibfk_2` FOREIGN KEY (`province_axis`, `province_code`)
        REFERENCES `accident_category` (`category_axis`, `category_code`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_province_period_stats_chk_1` CHECK ((`province_axis` = _utf8mb4'시도'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

-- TMACS 운전자 조건별 도로·기상 집계
CREATE TABLE IF NOT EXISTS `accident_driver_environment_stats` (
    `context_id` int unsigned NOT NULL,
    `environment_axis` varchar(24) NOT NULL,
    `environment_code` varchar(160) NOT NULL,
    `accident_count` int unsigned NOT NULL,
    `major_accident_count` int unsigned NOT NULL,
    `serious_passenger_accident_count` int unsigned NOT NULL,
    `serious_freight_accident_count` int unsigned NOT NULL,
    `death_count` int unsigned NOT NULL,
    PRIMARY KEY (`context_id`, `environment_axis`, `environment_code`),
    KEY `환경축` (`environment_axis`, `environment_code`),
    CONSTRAINT `accident_driver_environment_stats_ibfk_1` FOREIGN KEY (`context_id`)
        REFERENCES `accident_driver_context` (`context_id`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_driver_environment_stats_ibfk_2` FOREIGN KEY (`environment_axis`, `environment_code`)
        REFERENCES `accident_category` (`category_axis`, `category_code`) ON DELETE NO ACTION ON UPDATE NO ACTION,
    CONSTRAINT `accident_driver_environment_stats_chk_1` CHECK ((`environment_axis` in (_utf8mb4'도로종류',_utf8mb4'도로형태',_utf8mb4'기상')))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

