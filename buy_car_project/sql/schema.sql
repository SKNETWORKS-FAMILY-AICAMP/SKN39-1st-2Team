-- Streamlit 화면에서 조회하는 MySQL 테이블의 스키마입니다.
-- 실제 DB에서 SHOW CREATE TABLE로 확인한 정의이며 데이터는 포함하지 않습니다.
-- 기존 테이블을 확인하거나 외래 키와 인덱스를 비교할 때 사용합니다.

CREATE DATABASE IF NOT EXISTS `carsdb`;
USE `carsdb`;

CREATE TABLE `all_cars` (
  `id` int NOT NULL AUTO_INCREMENT,
  `maker_type` varchar(50) DEFAULT NULL,
  `maker` varchar(50) DEFAULT NULL,
  `model_name` varchar(50) DEFAULT NULL,
  `vehicle_type` varchar(50) DEFAULT NULL,
  `grade` int DEFAULT NULL,
  `release_date` varchar(50) DEFAULT NULL,
  `remarks` varchar(50) DEFAULT NULL,
  `image_url` varchar(50) DEFAULT NULL,
  `page` int DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `iihs_safety_ratings` (
  `id` int NOT NULL AUTO_INCREMENT,
  `vehicle_type` varchar(100) DEFAULT NULL,
  `model_name` varchar(150) DEFAULT NULL,
  `award` varchar(50) DEFAULT NULL,
  `detail_url` varchar(500) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_vehicle_model` (`vehicle_type`,`model_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `used_cars_tbl` (
  `used_idx` int NOT NULL AUTO_INCREMENT,
  `maker` varchar(64) NOT NULL,
  `model_name` varchar(128) NOT NULL,
  `trim_name` varchar(255) DEFAULT NULL,
  `listing_title` varchar(255) NOT NULL,
  `model_year` smallint unsigned DEFAULT NULL,
  `mileage_km` int unsigned DEFAULT NULL,
  `price_krw` bigint unsigned DEFAULT NULL,
  `fuel` varchar(32) DEFAULT NULL,
  `transmission` varchar(32) DEFAULT NULL,
  `color` varchar(32) DEFAULT NULL,
  `region` varchar(64) DEFAULT NULL,
  `dealer_com` varchar(128) DEFAULT NULL,
  `listed_date` date DEFAULT NULL,
  `detail_url` varchar(2048) NOT NULL,
  `crawl_method` varchar(128) NOT NULL,
  `collected_at_kst` datetime NOT NULL COMMENT 'KST (UTC+09:00)',
  PRIMARY KEY (`used_idx`),
  KEY `idx_used_cars_model` (`model_name`),
  KEY `idx_used_cars_manufacturer` (`maker`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3;

CREATE TABLE `vehicle_fuel_efficiency` (
  `spec_id` binary(32) NOT NULL,
  `brand` varchar(80) NOT NULL COMMENT '업체명',
  `model` varchar(120) NOT NULL COMMENT '모델명',
  `fuel_type` varchar(20) NOT NULL COMMENT '연료',
  `transmission` varchar(20) NOT NULL COMMENT '변속형식',
  `powertrain_type` varchar(20) NOT NULL COMMENT '차량형식',
  `vehicle_category` varchar(20) NOT NULL COMMENT '자동차 종류',
  `rated_efficiency` decimal(8,3) NOT NULL COMMENT '표시연비',
  `city_efficiency` decimal(8,3) DEFAULT NULL COMMENT '도심주행연비',
  `highway_efficiency` decimal(8,3) DEFAULT NULL COMMENT '고속도로연비',
  `co2_g_per_km` smallint unsigned DEFAULT NULL COMMENT 'CO2배출량(g/km)',
  `range_per_charge_km` decimal(8,3) DEFAULT NULL COMMENT '1회충전주행거리(km)',
  `displacement_cc` smallint unsigned DEFAULT NULL COMMENT '배기량',
  `efficiency_grade` varchar(16) NOT NULL COMMENT '등급',
  `release_year` smallint unsigned NOT NULL COMMENT '출시연도',
  `record_source` varchar(16) NOT NULL COMMENT '출처',
  `api_registered_dates` text COMMENT 'API 데이터 등록일',
  `annual_energy_cost_file_krw` int unsigned DEFAULT NULL COMMENT '예상 연간유류비(파일)',
  `annual_energy_cost_api_krw` int unsigned DEFAULT NULL COMMENT '예상 연간유류비(API)',
  PRIMARY KEY (`spec_id`),
  KEY `idx_vehicle_model` (`brand`,`model`),
  KEY `idx_fuel_release_year` (`fuel_type`,`release_year`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `newcar_models` (
  `id` varchar(100) NOT NULL,
  `brand` varchar(100) DEFAULT NULL,
  `model` varchar(200) DEFAULT NULL,
  `fuelLabel` varchar(200) DEFAULT NULL,
  `vehicleClass` varchar(100) DEFAULT NULL,
  `asOf` varchar(20) DEFAULT NULL,
  `discontinued` tinyint(1) DEFAULT NULL,
  `verifiedAt` varchar(20) DEFAULT NULL,
  `notice` text,
  `evSubsidyNational` int DEFAULT NULL,
  `sub_model` varchar(200) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `newcar_models_specs` (
  `model_id` varchar(100) NOT NULL,
  `lengthMm` int DEFAULT NULL,
  `widthMm` int DEFAULT NULL,
  `heightMm` int DEFAULT NULL,
  `wheelbaseMm` int DEFAULT NULL,
  `weightKg` int DEFAULT NULL,
  `engineCc` int DEFAULT NULL,
  `fuelEff` varchar(300) DEFAULT NULL,
  `seats` varchar(100) DEFAULT NULL,
  `basis` text,
  `modelYear` int DEFAULT NULL,
  `marketName` varchar(200) DEFAULT NULL,
  PRIMARY KEY (`model_id`),
  CONSTRAINT `fk_specs_model` FOREIGN KEY (`model_id`) REFERENCES `newcar_models` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `newcar_models_trims` (
  `trim_pk` bigint NOT NULL AUTO_INCREMENT,
  `model_id` varchar(100) NOT NULL,
  `id` varchar(100) DEFAULT NULL,
  `label` varchar(200) DEFAULT NULL,
  `price` int DEFAULT NULL,
  `basedOn` varchar(100) DEFAULT NULL,
  `colors` json DEFAULT NULL,
  `evSubsidyNational` int DEFAULT NULL,
  PRIMARY KEY (`trim_pk`),
  KEY `idx_trim_model_id` (`model_id`),
  CONSTRAINT `fk_trims_model` FOREIGN KEY (`model_id`) REFERENCES `newcar_models` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `newcar_models_includes` (
  `include_pk` bigint NOT NULL AUTO_INCREMENT,
  `model_id` varchar(100) NOT NULL,
  `trim_pk` bigint NOT NULL,
  `includes` text NOT NULL,
  PRIMARY KEY (`include_pk`),
  KEY `idx_include_model_id` (`model_id`),
  KEY `idx_include_trim_pk` (`trim_pk`),
  CONSTRAINT `fk_includes_model` FOREIGN KEY (`model_id`) REFERENCES `newcar_models` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_includes_trim` FOREIGN KEY (`trim_pk`) REFERENCES `newcar_models_trims` (`trim_pk`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `newcar_models_options` (
  `option_pk` bigint NOT NULL AUTO_INCREMENT,
  `model_id` varchar(100) NOT NULL,
  `trim_pk` bigint NOT NULL,
  `id` varchar(100) DEFAULT NULL,
  `label` varchar(300) DEFAULT NULL,
  `price` int DEFAULT NULL,
  `hint` text,
  `details` text,
  `excludes` json DEFAULT NULL,
  PRIMARY KEY (`option_pk`),
  KEY `idx_option_model_id` (`model_id`),
  KEY `idx_option_trim_pk` (`trim_pk`),
  CONSTRAINT `fk_options_model` FOREIGN KEY (`model_id`) REFERENCES `newcar_models` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_options_trim` FOREIGN KEY (`trim_pk`) REFERENCES `newcar_models_trims` (`trim_pk`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE DATABASE IF NOT EXISTS `safetydb`;
USE `safetydb`;

CREATE TABLE `safety_region` (
  `province` varchar(24) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `district` varchar(48) COLLATE utf8mb4_0900_as_cs NOT NULL,
  PRIMARY KEY (`province`,`district`),
  CONSTRAINT `ck_safety_region_name` CHECK (((char_length(trim(`province`)) > 0) and (char_length(trim(`district`)) > 0) and (`province` <> _utf8mb4'합계') and (`district` <> _utf8mb4'합계')))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

CREATE TABLE `traffic_accident_hotspots` (
  `stat_year` smallint unsigned NOT NULL,
  `spot_code` varchar(32) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `record_source` varchar(32) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `afos_fid` varchar(32) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `afos_id` varchar(32) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `legal_dong_code` char(10) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `district_code` char(5) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `source_region_name` varchar(100) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `spot_name` varchar(255) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `accident_count` int unsigned NOT NULL,
  `casualty_count` int unsigned NOT NULL,
  `death_count` int unsigned NOT NULL,
  `serious_injury_count` int unsigned NOT NULL,
  `minor_injury_count` int unsigned NOT NULL,
  `reported_injury_count` int unsigned NOT NULL,
  `longitude` decimal(16,12) NOT NULL,
  `latitude` decimal(16,12) NOT NULL,
  `geometry_json` json NOT NULL,
  PRIMARY KEY (`stat_year`,`spot_code`),
  KEY `idx_hotspot_region_year` (`district_code`,`stat_year`),
  CONSTRAINT `ck_safety_hotspot_casualties` CHECK ((`casualty_count` = (((`death_count` + `serious_injury_count`) + `minor_injury_count`) + `reported_injury_count`))),
  CONSTRAINT `ck_safety_hotspot_coordinates` CHECK (((`longitude` between -(180) and 180) and (`latitude` between -(90) and 90)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

CREATE TABLE `safety_hotspot_region` (
  `stat_year` smallint unsigned NOT NULL,
  `spot_code` varchar(32) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `province` varchar(24) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `district` varchar(48) COLLATE utf8mb4_0900_as_cs NOT NULL,
  PRIMARY KEY (`stat_year`,`spot_code`),
  KEY `idx_safety_hotspot_reporting_region` (`province`,`district`,`stat_year`),
  CONSTRAINT `fk_safety_hotspot_region_spot` FOREIGN KEY (`stat_year`, `spot_code`) REFERENCES `traffic_accident_hotspots` (`stat_year`, `spot_code`),
  CONSTRAINT `fk_safety_hotspot_reporting_region` FOREIGN KEY (`province`, `district`) REFERENCES `safety_region` (`province`, `district`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

CREATE TABLE `traffic_safety_index` (
  `stat_year` smallint unsigned NOT NULL,
  `province` varchar(24) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `district` varchar(48) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `district_group` varchar(48) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `overall_score` decimal(5,2) DEFAULT NULL,
  `group_rank` smallint unsigned DEFAULT NULL,
  `overall_grade` char(1) COLLATE utf8mb4_0900_as_cs DEFAULT NULL,
  `commercial_vehicle_score` decimal(5,2) DEFAULT NULL,
  `commercial_vehicle_grade` char(1) COLLATE utf8mb4_0900_as_cs DEFAULT NULL,
  `bicycle_motorcycle_score` decimal(5,2) DEFAULT NULL,
  `bicycle_motorcycle_grade` char(1) COLLATE utf8mb4_0900_as_cs DEFAULT NULL,
  `pedestrian_score` decimal(5,2) DEFAULT NULL,
  `pedestrian_grade` char(1) COLLATE utf8mb4_0900_as_cs DEFAULT NULL,
  `vulnerable_user_score` decimal(5,2) DEFAULT NULL,
  `vulnerable_user_grade` char(1) COLLATE utf8mb4_0900_as_cs DEFAULT NULL,
  `driver_score` decimal(5,2) DEFAULT NULL,
  `driver_grade` char(1) COLLATE utf8mb4_0900_as_cs DEFAULT NULL,
  `road_environment_score` decimal(5,2) DEFAULT NULL,
  `road_environment_grade` char(1) COLLATE utf8mb4_0900_as_cs DEFAULT NULL,
  PRIMARY KEY (`stat_year`,`province`,`district`),
  KEY `idx_safety_index_region_year` (`province`,`district`,`stat_year`),
  CONSTRAINT `fk_safety_index_region` FOREIGN KEY (`province`, `district`) REFERENCES `safety_region` (`province`, `district`),
  CONSTRAINT `ck_safety_index_grades` CHECK (((`overall_grade` in (_utf8mb4'A',_utf8mb4'B',_utf8mb4'C',_utf8mb4'D',_utf8mb4'E')) and (`commercial_vehicle_grade` in (_utf8mb4'A',_utf8mb4'B',_utf8mb4'C',_utf8mb4'D',_utf8mb4'E')) and (`bicycle_motorcycle_grade` in (_utf8mb4'A',_utf8mb4'B',_utf8mb4'C',_utf8mb4'D',_utf8mb4'E')) and (`pedestrian_grade` in (_utf8mb4'A',_utf8mb4'B',_utf8mb4'C',_utf8mb4'D',_utf8mb4'E')) and (`vulnerable_user_grade` in (_utf8mb4'A',_utf8mb4'B',_utf8mb4'C',_utf8mb4'D',_utf8mb4'E')) and (`driver_grade` in (_utf8mb4'A',_utf8mb4'B',_utf8mb4'C',_utf8mb4'D',_utf8mb4'E')) and (`road_environment_grade` in (_utf8mb4'A',_utf8mb4'B',_utf8mb4'C',_utf8mb4'D',_utf8mb4'E')))),
  CONSTRAINT `ck_safety_index_rank` CHECK ((`group_rank` > 0)),
  CONSTRAINT `ck_safety_index_scores` CHECK (((`overall_score` between 0 and 100) and (`commercial_vehicle_score` between 0 and 100) and (`bicycle_motorcycle_score` between 0 and 100) and (`pedestrian_score` between 0 and 100) and (`vulnerable_user_score` between 0 and 100) and (`driver_score` between 0 and 100) and (`road_environment_score` between 0 and 100)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;

CREATE TABLE `vehicle_safety_assessments` (
  `assessment_year` smallint unsigned NOT NULL,
  `brand` varchar(80) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `model` varchar(120) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `powertrain` varchar(24) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `body_type` varchar(16) COLLATE utf8mb4_0900_as_cs NOT NULL,
  `overall_grade` tinyint unsigned NOT NULL,
  `overall_score` decimal(5,1) NOT NULL,
  `crash_score` decimal(6,3) NOT NULL,
  `road_user_score` decimal(6,3) NOT NULL,
  `crash_prevention_score` decimal(6,3) NOT NULL,
  `source_url` varchar(500) COLLATE utf8mb4_0900_as_cs NOT NULL,
  PRIMARY KEY (`assessment_year`,`brand`,`model`,`powertrain`),
  KEY `idx_assessment_model` (`brand`,`model`,`assessment_year`),
  CONSTRAINT `ck_safety_vehicle_grade` CHECK ((`overall_grade` between 1 and 5)),
  CONSTRAINT `ck_safety_vehicle_scores` CHECK (((`overall_score` between 0 and 101) and (`crash_score` between 0 and 61) and (`road_user_score` between 0 and 20) and (`crash_prevention_score` between 0 and 20)))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_as_cs;
