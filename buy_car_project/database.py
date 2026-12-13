"""Read-only queries for the vehicle and road-safety screens."""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path

import pandas as pd
import pymysql
import streamlit as st
from dotenv import dotenv_values
from pymysql.constants import ER

ENV_FILE = Path(__file__).resolve().with_name(".env")


class DatabaseError(RuntimeError):
    pass


class NewCarCatalogUnavailable(DatabaseError):
    pass


class IihsRatingsUnavailable(DatabaseError):
    pass


# 화면별 읽기 전용 쿼리와 데이터 필드 매핑
QUERIES = {
    "counts": """
        SELECT COUNT(DISTINCT brand) AS makers, COUNT(DISTINCT brand, model) AS models,
               '신차 모델' AS model_label,
               (SELECT COUNT(*) FROM carsdb.used_cars_tbl) AS used_listings
        FROM carsdb.newcar_models WHERE COALESCE(discontinued, 0) <> 1
    """,
    "counts_without_catalog": """
        SELECT COUNT(DISTINCT maker) AS makers, COUNT(DISTINCT maker, model_name) AS models,
               '기준 차량 모델' AS model_label,
               (SELECT COUNT(*) FROM carsdb.used_cars_tbl) AS used_listings
        FROM carsdb.all_cars
    """,
    "new": """
        SELECT m.id, m.brand AS maker, m.model, m.fuelLabel AS fuel, m.vehicleClass AS vehicle_class,
               m.asOf AS as_of, m.discontinued, m.verifiedAt AS verified_at, m.notice,
               m.evSubsidyNational AS subsidy, s.marketName AS market_name, s.modelYear AS model_year,
               s.fuelEff AS efficiency_note, s.lengthMm AS length_mm, s.widthMm AS width_mm,
               s.heightMm AS height_mm, s.wheelbaseMm AS wheelbase_mm, s.weightKg AS weight_kg,
               s.engineCc AS displacement, s.seats, s.basis,
               t.min_price, t.trim_names
        FROM carsdb.newcar_models m
        LEFT JOIN carsdb.newcar_models_specs s ON s.model_id = m.id
        LEFT JOIN (
            SELECT model_id, MIN(NULLIF(price, 0)) AS min_price,
                   GROUP_CONCAT(label ORDER BY trim_pk SEPARATOR ' ') AS trim_names
            FROM carsdb.newcar_models_trims GROUP BY model_id
        ) t ON t.model_id = m.id
        ORDER BY m.brand, m.model, m.fuelLabel, m.id
    """,
    "used": """
        SELECT u.used_idx AS id, u.maker, u.model_name AS model, u.trim_name AS trim,
               u.listing_title AS title, u.model_year, u.mileage_km AS mileage,
               u.price_krw AS price, u.fuel, u.transmission, u.color, u.region,
               u.dealer_com AS dealer, u.listed_date, u.detail_url, u.collected_at_kst,
               c.vehicle_types
        FROM carsdb.used_cars_tbl u
        LEFT JOIN (
            SELECT BINARY maker AS maker_key, BINARY model_name AS model_key,
                   GROUP_CONCAT(DISTINCT vehicle_type ORDER BY vehicle_type SEPARATOR ' / ') AS vehicle_types
            FROM carsdb.all_cars WHERE vehicle_type IS NOT NULL AND vehicle_type <> '기타'
            GROUP BY BINARY maker, BINARY model_name
        ) c ON c.maker_key = BINARY u.maker AND c.model_key = BINARY u.model_name
        ORDER BY u.used_idx
    """,
    "efficiency": """
        SELECT HEX(spec_id) AS id, brand AS maker, model, fuel_type AS fuel, transmission,
               powertrain_type AS powertrain, vehicle_category AS vehicle_class,
               rated_efficiency AS combined, city_efficiency AS city, highway_efficiency AS highway,
               co2_g_per_km AS co2, range_per_charge_km AS charge_range, displacement_cc AS displacement,
               efficiency_grade, release_year, record_source,
               annual_energy_cost_file_krw AS published_energy_cost,
               annual_energy_cost_api_krw AS api_energy_cost
        FROM carsdb.vehicle_fuel_efficiency
        ORDER BY brand, model, spec_id
    """,
    "insurance": """
        SELECT id, maker, model_name AS model, vehicle_type AS vehicle_class,
               maker_type, grade, release_date, remarks
        FROM carsdb.all_cars
        WHERE grade IS NOT NULL
        ORDER BY grade DESC, maker, model_name, id
    """,
    "iihs": """
        SELECT id, vehicle_type, model_name AS model, award, detail_url
        FROM carsdb.iihs_safety_ratings
        ORDER BY id
    """,
    "kncap": """
        SELECT assessment_id AS id, assessment_year AS rating_year, brand AS maker, model, source_title,
               overall_grade, overall_score_reported, crash_percent, road_user_percent, crash_prevention_percent,
               crash_stars, road_user_stars, crash_prevention_stars, source_url
        FROM carsdb.kncap_official_assessments
        ORDER BY overall_grade IS NULL, overall_grade ASC, assessment_year DESC, brand, model, assessment_id
    """,
    "used_models": """
        SELECT DISTINCT maker, model_name AS model
        FROM carsdb.used_cars_tbl
        WHERE maker IS NOT NULL AND model_name IS NOT NULL
        ORDER BY maker, model_name
    """,
    "hotspot_years": """
        SELECT DISTINCT stat_year AS year FROM safetydb.traffic_accident_hotspots ORDER BY 1 DESC
    """,
    "hotspots": """
        SELECT a.spot_code AS id, a.stat_year AS year, r.province, r.district, a.source_region_name,
               a.spot_name AS location, a.accident_count AS accidents, a.casualty_count AS casualties,
               a.death_count AS deaths, a.serious_injury_count AS serious, a.minor_injury_count AS minor,
               a.reported_injury_count AS reported, a.longitude, a.latitude
        FROM safetydb.traffic_accident_hotspots a
        LEFT JOIN safetydb.safety_hotspot_region r USING (stat_year, spot_code)
        WHERE a.stat_year = %s
        ORDER BY a.spot_code
    """,
    "safety_index": """
        SELECT stat_year AS year, province, district, district_group, overall_score, group_rank,
               overall_grade, commercial_vehicle_score, commercial_vehicle_grade,
               bicycle_motorcycle_score, bicycle_motorcycle_grade, pedestrian_score, pedestrian_grade,
               vulnerable_user_score, vulnerable_user_grade, driver_score, driver_grade,
               road_environment_score, road_environment_grade
        FROM safetydb.traffic_safety_index
        ORDER BY stat_year DESC, province, district
    """,
    "traffic_regions": """
        SELECT province, district FROM safetydb.safety_region ORDER BY province, district
    """,
    "local_traffic_years": """
        WITH region AS (SELECT %s AS province, %s AS district)
        SELECT stat_year AS year FROM safetydb.traffic_accidents_by_hour JOIN region USING (province, district)
        UNION
        SELECT stat_year FROM safetydb.safety_hotspot_region JOIN region USING (province, district)
        UNION
        SELECT stat_year FROM safetydb.traffic_safety_index JOIN region USING (province, district)
        UNION
        SELECT stat_year FROM safetydb.traffic_accidents_by_road_shape JOIN region USING (province, district)
        UNION
        SELECT stat_year FROM safetydb.traffic_accidents_by_vehicle_type JOIN region USING (province, district)
        UNION
        SELECT stat_year FROM safetydb.accident_district_stats JOIN region USING (province, district)
        ORDER BY year DESC
    """,
    "local_hourly_accidents": """
        SELECT start_hour, accident_count, death_count, injury_count
        FROM safetydb.traffic_accidents_by_hour
        WHERE province = %s AND district = %s AND stat_year = %s
        ORDER BY start_hour
    """,
    "local_injury_trend": """
        SELECT stat_year AS year, serious_injury_count, minor_injury_count
        FROM safetydb.traffic_accidents_annual_by_severity
        WHERE province = %s AND district = %s
        ORDER BY stat_year
    """,
    "local_annual_injury_totals": """
        SELECT stat_year AS year, SUM(injury_count) AS injury_count
        FROM safetydb.traffic_accidents_by_hour
        WHERE province = %s AND district = %s
        GROUP BY stat_year
        ORDER BY stat_year
    """,
    "local_road_shape_accidents": """
        SELECT c.road_shape_group, s.road_shape, s.accident_count, s.death_count, s.injury_count
        FROM safetydb.traffic_accidents_by_road_shape s
        JOIN safetydb.safety_road_shape c USING (road_shape)
        WHERE s.province = %s AND s.district = %s AND s.stat_year = %s
        ORDER BY c.road_shape_group, s.road_shape
    """,
    "local_vehicle_type_accidents": """
        SELECT at_fault_vehicle_type, accident_count
        FROM safetydb.traffic_accidents_by_vehicle_type
        WHERE province = %s AND district = %s AND stat_year = %s
        ORDER BY accident_count DESC, at_fault_vehicle_type
    """,
    "local_district_accident_stats": """
        SELECT CASE WHEN s.category_axis = '차량용도' THEN REPLACE(s.category_code, '|', ' · ')
                    ELSE c.display_name END AS category,
               s.accident_count, s.death_count, s.injury_count
        FROM safetydb.accident_district_stats s
        JOIN safetydb.accident_category c USING (category_axis, category_code)
        WHERE s.province = %s AND s.district = %s AND s.stat_year = %s AND s.category_axis = %s
        ORDER BY s.accident_count DESC, s.category_code
    """,
    "national_accident_cross_stats": """
        SELECT s.stat_year AS year, s.aggregation_type, s.category_axis_a, s.category_axis_b,
               CASE WHEN s.category_axis_a = '차량용도' THEN REPLACE(s.category_code_a, '|', ' · ')
                    ELSE a.display_name END AS category_a,
               b.display_name AS category_b, a.numeric_code AS sort_a, b.numeric_code AS sort_b,
               s.accident_count
        FROM safetydb.accident_national_cross_stats s
        JOIN safetydb.accident_category a ON (a.category_axis, a.category_code) = (s.category_axis_a, s.category_code_a)
        JOIN safetydb.accident_category b ON (b.category_axis, b.category_code) = (s.category_axis_b, s.category_code_b)
        ORDER BY s.stat_year DESC, s.aggregation_type
    """,
    "province_period_accident_stats": """
        SELECT p.period_id, p.start_year, p.end_year, c.display_name AS province,
               s.accident_count, s.major_accident_count, s.serious_passenger_accident_count,
               s.serious_freight_accident_count, s.death_count
        FROM safetydb.accident_province_period_stats s
        JOIN safetydb.dim_period p USING (period_id)
        JOIN safetydb.accident_category c ON (c.category_axis, c.category_code) = (s.province_axis, s.province_code)
        ORDER BY p.end_year DESC, p.start_year DESC, s.major_accident_count DESC, s.province_code
    """,
    "novice_accident_patterns": """
        SELECT p.period_id, p.start_year, p.end_year, g.display_name AS gender, h.display_name AS time_slot,
               v.display_name AS vehicle_type, r.display_name AS road_shape, s.accident_count
        FROM safetydb.accident_driver_context d
        JOIN safetydb.dim_period p ON p.period_id = d.period_id
        JOIN safetydb.accident_driver_environment_stats s ON s.context_id = d.context_id
        JOIN safetydb.accident_category g ON (g.category_axis, g.category_code) = (d.gender_axis, d.gender_code)
        JOIN safetydb.accident_category h ON (h.category_axis, h.category_code) = (d.time_slot_axis, d.time_slot_code)
        JOIN safetydb.accident_category v ON (v.category_axis, v.category_code) = (d.vehicle_type_axis, d.vehicle_type_code)
        JOIN safetydb.accident_category r ON (r.category_axis, r.category_code) = (s.environment_axis, s.environment_code)
        WHERE d.experience_axis = '경력' AND d.experience_code = '1' AND s.environment_axis = '도로형태'
        ORDER BY p.end_year DESC, p.start_year DESC, h.numeric_code
    """,
    "road_risk_years": """
        SELECT DISTINCT stat_year AS year FROM safetydb.road_segment_safety_risk ORDER BY stat_year DESC
    """,
    "road_risk_ranking": """
        SELECT segment_link_id, road_risk_index, geometry_wkt,
               fatal_accident_count + serious_injury_accident_count + minor_injury_accident_count
                   + reported_injury_accident_count AS accident_count
        FROM safetydb.road_segment_safety_risk
        WHERE stat_year = %s
        ORDER BY road_risk_index DESC, segment_link_id
        LIMIT 100
    """,
}

# 신차 모델에 연결된 트림·기본 품목·선택품목 조회
MODEL_DETAILS = {
    "trims": """
        SELECT trim_pk, id, label, price, basedOn AS parent, colors, evSubsidyNational AS subsidy
        FROM carsdb.newcar_models_trims WHERE model_id = %s ORDER BY trim_pk
    """,
    "includes": """
        SELECT trim_pk, includes FROM carsdb.newcar_models_includes
        WHERE model_id = %s ORDER BY include_pk
    """,
    "options": """
        SELECT trim_pk, id, label, price, hint, details, excludes
        FROM carsdb.newcar_models_options WHERE model_id = %s ORDER BY option_pk
    """,
}


# 실행 환경의 MySQL 설정 우선 적용과 접속 값 검증
def mysql_settings() -> dict:
    file_values = dotenv_values(ENV_FILE, encoding="utf-8-sig", interpolate=False)
    settings = {
        name: os.getenv(f"MYSQL_{name.upper()}", file_values.get(f"MYSQL_{name.upper()}"))
        for name in ("host", "port", "user", "password", "ssl_ca")
    }
    if not all(settings[name] for name in ("host", "user", "password")):
        raise DatabaseError("MySQL 접속 설정이 필요합니다.")
    ca = settings.pop("ssl_ca")
    try:
        settings["port"] = int(settings["port"] or 3306)
    except (TypeError, ValueError) as error:
        raise DatabaseError("MySQL 포트 설정을 확인해 주세요.") from error
    settings["ssl"] = {"ca": ca, "check_hostname": True} if ca else {"verify_mode": False}
    return settings


@contextmanager
def connection():
    try:
        settings = mysql_settings()
        with pymysql.connect(
            **settings, charset="utf8mb4", connect_timeout=5, read_timeout=15, write_timeout=5,
            autocommit=True,
        ) as client:
            with client.cursor() as cursor:
                # 세션 암호화 상태 확인 후 읽기 전용 조회 사용
                cursor.execute("SHOW SESSION STATUS LIKE 'Ssl_cipher'")
                tls_status = cursor.fetchone()
                if not tls_status or not tls_status[1]:
                    raise DatabaseError("MySQL 암호화 연결을 확인할 수 없습니다.")
                cursor.execute("SET SESSION TRANSACTION READ ONLY")
                yield cursor
    except (pymysql.MySQLError, OSError) as error:
        raise DatabaseError("MySQL 데이터를 불러오지 못했습니다. 접속 설정과 DB 상태를 확인해 주세요.") from error


# 쿼리 결과와 커서의 컬럼명을 데이터프레임으로 변환
def query(cursor, sql: str, parameters: tuple = ()) -> pd.DataFrame:
    cursor.execute(sql, parameters)
    return pd.DataFrame.from_records(
        cursor.fetchall(), columns=[column[0] for column in cursor.description], coerce_float=True,
    )


# 자료 조회 결과의 5분 캐시와 테이블 부재 시 대체 처리
@st.cache_data(ttl=300, show_spinner=False)
def load_data(dataset: str, parameters: tuple = ()) -> pd.DataFrame:
    with connection() as cursor:
        try:
            return query(cursor, QUERIES[dataset], parameters)
        except pymysql.ProgrammingError as error:
            if error.args[0] == ER.NO_SUCH_TABLE:
                if dataset == "counts":
                    return query(cursor, QUERIES["counts_without_catalog"])
                if dataset == "new":
                    raise NewCarCatalogUnavailable("신차 카탈로그를 조회할 수 없습니다.") from error
                if dataset == "iihs":
                    raise IihsRatingsUnavailable("IIHS 안전등급 자료를 조회할 수 없습니다.") from error
                if dataset == "kncap":
                    raise DatabaseError("KNCAP 평가 자료를 조회할 수 없습니다.") from error
                if dataset == "used_models":
                    return pd.DataFrame(columns=["maker", "model"])
                if dataset == "local_injury_trend":
                    return pd.DataFrame(columns=["year", "serious_injury_count", "minor_injury_count"])
            raise


# 모델 ID 기준 상세 자료 일괄 조회
@st.cache_data(ttl=300, show_spinner=False)
def load_model_details(model_id: str) -> dict[str, pd.DataFrame]:
    with connection() as cursor:
        return {name: query(cursor, sql, (model_id,)) for name, sql in MODEL_DETAILS.items()}
