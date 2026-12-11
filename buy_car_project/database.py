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
    "body_types": """
        SELECT DISTINCT brand AS maker, model, body_type
        FROM safetydb.vehicle_safety_assessments
        WHERE body_type IS NOT NULL AND body_type <> ''
    """,
    "iihs": """
        SELECT id, vehicle_type, model_name AS model, award, detail_url
        FROM carsdb.iihs_safety_ratings
        ORDER BY id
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
}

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
                cursor.execute("SHOW SESSION STATUS LIKE 'Ssl_cipher'")
                tls_status = cursor.fetchone()
                if not tls_status or not tls_status[1]:
                    raise DatabaseError("MySQL 암호화 연결을 확인할 수 없습니다.")
                cursor.execute("SET SESSION TRANSACTION READ ONLY")
                yield cursor
    except (pymysql.MySQLError, OSError) as error:
        raise DatabaseError("MySQL 데이터를 불러오지 못했습니다. 접속 설정과 DB 상태를 확인해 주세요.") from error


def query(cursor, sql: str, parameters: tuple = ()) -> pd.DataFrame:
    cursor.execute(sql, parameters)
    return pd.DataFrame.from_records(
        cursor.fetchall(), columns=[column[0] for column in cursor.description], coerce_float=True,
    )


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
            raise


@st.cache_data(ttl=300, show_spinner=False)
def load_model_details(model_id: str) -> dict[str, pd.DataFrame]:
    with connection() as cursor:
        return {name: query(cursor, sql, (model_id,)) for name, sql in MODEL_DETAILS.items()}
