import json
import config
import os
import mysql.connector

# ==========================================
# 공통 함수
# ==========================================

def json_value(value):
    """
    dict/list 타입은 MySQL JSON 컬럼에 저장할 수 있도록
    JSON 문자열로 변환한다.
    """
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)

    return value


def insert_data(cursor, table, columns, values):
    """
    공통 INSERT 함수
    """
    column_sql = ", ".join(f"`{col}`" for col in columns)
    placeholders = ", ".join(["%s"] * len(columns))

    sql = f"""
        INSERT INTO `{table}` ({column_sql})
        VALUES ({placeholders})
    """

    cursor.execute(sql, tuple(values))


# ==========================================
# 기존 데이터 삭제
# ==========================================

def clear_tables(cursor):

    # FK 관계 때문에 자식 테이블부터 삭제
    cursor.execute("DELETE FROM newcar_models_options")
    cursor.execute("DELETE FROM newcar_models_includes")
    cursor.execute("DELETE FROM newcar_models_trims")
    cursor.execute("DELETE FROM newcar_models_specs")
    cursor.execute("DELETE FROM newcar_models")


# ==========================================
# newcar_models INSERT
# ==========================================

def save_newcar_models(cursor, newcar_models):

    columns = [
        "id",
        "brand",
        "model",
        "fuelLabel",
        "vehicleClass",
        "asOf",
        "discontinued",
        "verifiedAt",
        "notice",
        "evSubsidyNational",
    ]

    for model in newcar_models:

        values = [
            model.get(col)
            for col in columns
        ]

        insert_data(
            cursor,
            "newcar_models",
            columns,
            values
        )


# ==========================================
# newcar_models_trims INSERT
# ==========================================

def save_trims(cursor, newcar_models):

    columns = [
        "model_id",
        "id",
        "label",
        "price",
        "basedOn",
        "colors",
        "evSubsidyNational",
    ]

    # model_id + JSON trim id로 실제 PK 조회
    trim_pk_map = {}

    for model in newcar_models:

        model_id = model["id"]

        for trim in model.get("trims", []):

            values = [
                model_id,
                trim.get("id"),
                trim.get("label"),
                trim.get("price"),
                trim.get("basedOn"),
                json_value(trim.get("colors")),
                trim.get("evSubsidyNational"),
            ]

            insert_data(
                cursor,
                "newcar_models_trims",
                columns,
                values
            )

            trim_pk_map[
                (model_id, trim.get("id"), len(trim_pk_map))
            ] = cursor.lastrowid

    return trim_pk_map


# ==========================================
# options / includes INSERT
# ==========================================

def save_options_and_includes(cursor, newcar_models):

    option_columns = [
        "model_id",
        "trim_pk",
        "id",
        "label",
        "price",
        "hint",
        "details",
        "excludes",
    ]

    include_columns = [
        "model_id",
        "trim_pk",
        "includes",
    ]

    for model in newcar_models:

        model_id = model["id"]

        for trim in model.get("trims", []):

            # 동일 모델 내 동일 trim id가 있을 수 있으므로
            # 방금 저장한 트림을 조건으로 조회한다.
            cursor.execute("""
                SELECT trim_pk
                FROM newcar_models_trims
                WHERE model_id = %s
                  AND id = %s
                ORDER BY trim_pk DESC
                LIMIT 1
            """, (model_id, trim.get("id")))

            result = cursor.fetchone()

            if not result:
                continue

            trim_pk = result[0]

            # 옵션 저장
            for option in trim.get("options", []):

                values = [
                    model_id,
                    trim_pk,
                    option.get("id"),
                    option.get("label"),
                    option.get("price"),
                    option.get("hint"),
                    option.get("details"),
                    json_value(option.get("excludes")),
                ]

                insert_data(
                    cursor,
                    "newcar_models_options",
                    option_columns,
                    values
                )

            # 기본 포함 품목 저장
            for included_item in trim.get("includes", []):

                values = [
                    model_id,
                    trim_pk,
                    included_item,
                ]

                insert_data(
                    cursor,
                    "newcar_models_includes",
                    include_columns,
                    values
                )


# ==========================================
# newcar_models_specs INSERT
# ==========================================

def save_specs(cursor, newcar_models):

    columns = [
        "model_id",
        *config.SPEC_COLUMNS
    ]

    for model in newcar_models:

        specs = model.get("specs") or {}

        values = [
            model["id"],
            *[
                specs.get(col)
                for col in config.SPEC_COLUMNS
            ]
        ]

        insert_data(
            cursor,
            "newcar_models_specs",
            columns,
            values
        )


# ==========================================
# 메인 실행
# ==========================================

def json_insert():

    connection = None

    try:

        # JSON 읽기
        with open(config.JSON_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)

        newcar_models = data.get("models", [])

        print(f"JSON 모델 수: {len(newcar_models)}")

        # DB 연결
        connection = mysql.connector.connect(**config.DB_CONFIG)
        cursor = connection.cursor()

        # 기존 데이터 초기화
        clear_tables(cursor)

        # 데이터 저장
        save_newcar_models(cursor, newcar_models)

        save_trims(cursor, newcar_models)

        save_options_and_includes(cursor, newcar_models)

        save_specs(cursor, newcar_models)

        # 커밋
        connection.commit()

        print("================================")
        print("자동차 데이터 저장 완료")
        print("================================")

        for table in [
            "newcar_models",
            "newcar_models_trims",
            "newcar_models_options",
            "newcar_models_includes",
            "newcar_models_specs",
        ]:
            cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
            count = cursor.fetchone()[0]
            print(f"{table}: {count:,}건")

    except Exception as e:

        if connection:
            connection.rollback()

        print("데이터 저장 실패")
        print(e)

    finally:

        if connection and connection.is_connected():
            cursor.close()
            connection.close()


if __name__ == "__main__":
    main()


json_insert()