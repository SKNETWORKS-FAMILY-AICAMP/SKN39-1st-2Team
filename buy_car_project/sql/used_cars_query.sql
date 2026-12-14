-- 중고차 DB 생성 (다나와 기준)

create TABLE danawa_used_cars (
    used_idx       int auto_increment NOT NULL,
    manufacturer     VARCHAR(64) NOT NULL,
    -- danawa_brand     VARCHAR(64) NOT NULL,
    model_name        VARCHAR(128) NOT NULL,
    trim_name        VARCHAR(255) NULL,
    listing_title    VARCHAR(255) NOT NULL,
    model_year       SMALLINT UNSIGNED NULL,
    mileage_km       INT UNSIGNED NULL,
    price_krw        BIGINT UNSIGNED NULL,
    -- price_text       VARCHAR(64) NULL,
    fuel             VARCHAR(32) NULL,
    transmission     VARCHAR(32) NULL,
    color            VARCHAR(32) NULL,
    region           VARCHAR(64) NULL,
    dealer_com   VARCHAR(128) NULL,
    listed_date      DATE NULL,
    detail_url       VARCHAR(2048) NOT NULL,
    -- list_url         VARCHAR(2048) NOT NULL,
    -- crawl_scope      VARCHAR(128) NOT NULL,
    crawl_method     VARCHAR(128) NOT NULL,
    collected_at_kst DATETIME NOT NULL COMMENT 'KST (UTC+09:00)',
    PRIMARY KEY (used_idx),
    KEY idx_used_cars_model (model_name),
    KEY idx_used_cars_manufacturer (manufacturer)
) ENGINE = InnoDB DEFAULT CHARACTER SET = utf8;


commit;