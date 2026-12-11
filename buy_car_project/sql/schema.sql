-- carsdb.all_cars 정의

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
  `page` int DEFAULT null
  PRIMARY KEY (`id`),
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


-- 1. 모델
CREATE TABLE IF NOT EXISTS models (
    id VARCHAR(100) PRIMARY KEY,
    brand VARCHAR(100),
    model VARCHAR(200),
    fuelLabel VARCHAR(200),
    vehicleClass VARCHAR(100),
    asOf VARCHAR(20),
    discontinued BOOLEAN,
    verifiedAt VARCHAR(20),
    notice TEXT,
    evSubsidyNational INT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4

-- 2. 트림
CREATE TABLE IF NOT EXISTS models_trims (
    trim_pk BIGINT AUTO_INCREMENT PRIMARY KEY,
    model_id VARCHAR(100) NOT NULL,
    id VARCHAR(100),
    label VARCHAR(200),
    price INT,
    basedOn VARCHAR(100),
    colors JSON,
    evSubsidyNational INT,

    INDEX idx_trim_model_id (model_id),

    CONSTRAINT fk_trims_model
        FOREIGN KEY (model_id)
        REFERENCES models(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4

-- 3. 옵션
CREATE TABLE IF NOT EXISTS models_options (
    option_pk BIGINT AUTO_INCREMENT PRIMARY KEY,
    model_id VARCHAR(100) NOT NULL,
    trim_pk BIGINT NOT NULL,
    id VARCHAR(100),
    label VARCHAR(300),
    price INT,
    hint TEXT,
    details TEXT,
    excludes JSON,

    INDEX idx_option_model_id (model_id),
    INDEX idx_option_trim_pk (trim_pk),

    CONSTRAINT fk_options_model
        FOREIGN KEY (model_id)
        REFERENCES models(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_options_trim
        FOREIGN KEY (trim_pk)
        REFERENCES models_trims(trim_pk)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4

-- 4. 기본 포함 품목
CREATE TABLE IF NOT EXISTS models_includes (
    include_pk BIGINT AUTO_INCREMENT PRIMARY KEY,
    model_id VARCHAR(100) NOT NULL,
    trim_pk BIGINT NOT NULL,
    `includes` TEXT NOT NULL,

    INDEX idx_include_model_id (model_id),
    INDEX idx_include_trim_pk (trim_pk),

    CONSTRAINT fk_includes_model
        FOREIGN KEY (model_id)
        REFERENCES models(id)
        ON DELETE CASCADE,

    CONSTRAINT fk_includes_trim
        FOREIGN KEY (trim_pk)
        REFERENCES models_trims(trim_pk)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4

-- 5. 제원
CREATE TABLE IF NOT EXISTS models_specs (
    model_id VARCHAR(100) PRIMARY KEY,
    lengthMm INT,
    widthMm INT,
    heightMm INT,
    wheelbaseMm INT,
    weightKg INT,
    engineCc INT,
    fuelEff VARCHAR(300),
    seats VARCHAR(100),
    basis TEXT,
    modelYear INT,
    marketName VARCHAR(200),

    CONSTRAINT fk_specs_model
        FOREIGN KEY (model_id)
        REFERENCES models(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4