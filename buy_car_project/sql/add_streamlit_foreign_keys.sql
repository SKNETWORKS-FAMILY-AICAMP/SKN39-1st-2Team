-- 이미 생성된 carsdb와 safetydb에 schema.sql의 외래 키 9개를 적용합니다.
-- MySQL 8.4에서 실행하며, 동일한 정의의 외래 키가 있으면 해당 관계를 건너뜁니다.
-- MySQL은 ALTER TABLE마다 커밋합니다. 오류를 수정한 뒤 전체 스크립트를 다시 실행할 수 있습니다.
SET SESSION foreign_key_checks = 1;

DROP TEMPORARY TABLE IF EXISTS carsdb.tmp_streamlit_fk_plan;
CREATE TEMPORARY TABLE carsdb.tmp_streamlit_fk_plan (
    schema_name VARCHAR(64) NOT NULL,
    child_table VARCHAR(64) NOT NULL,
    fk_name VARCHAR(64) NOT NULL,
    child_columns VARCHAR(128) NOT NULL,
    parent_table VARCHAR(64) NOT NULL,
    parent_columns VARCHAR(128) NOT NULL,
    delete_rule VARCHAR(12) NOT NULL,
    add_clause VARCHAR(512),
    needs_add BOOLEAN NOT NULL DEFAULT TRUE,
    PRIMARY KEY (schema_name, fk_name)
);

INSERT INTO carsdb.tmp_streamlit_fk_plan
    (schema_name, child_table, fk_name, child_columns, parent_table, parent_columns, delete_rule)
VALUES
    ('carsdb', 'newcar_models_specs', 'fk_specs_model', 'model_id', 'newcar_models', 'id', 'CASCADE'),
    ('carsdb', 'newcar_models_trims', 'fk_trims_model', 'model_id', 'newcar_models', 'id', 'CASCADE'),
    ('carsdb', 'newcar_models_includes', 'fk_includes_model', 'model_id', 'newcar_models', 'id', 'CASCADE'),
    ('carsdb', 'newcar_models_includes', 'fk_includes_trim', 'trim_pk', 'newcar_models_trims', 'trim_pk', 'CASCADE'),
    ('carsdb', 'newcar_models_options', 'fk_options_model', 'model_id', 'newcar_models', 'id', 'CASCADE'),
    ('carsdb', 'newcar_models_options', 'fk_options_trim', 'trim_pk', 'newcar_models_trims', 'trim_pk', 'CASCADE'),
    ('safetydb', 'safety_hotspot_region', 'fk_safety_hotspot_region_spot', 'stat_year,spot_code',
     'traffic_accident_hotspots', 'stat_year,spot_code', 'RESTRICT'),
    ('safetydb', 'safety_hotspot_region', 'fk_safety_hotspot_reporting_region', 'province,district',
     'safety_region', 'province,district', 'RESTRICT'),
    ('safetydb', 'traffic_safety_index', 'fk_safety_index_region', 'province,district',
     'safety_region', 'province,district', 'RESTRICT');

-- 이름이 달라도 컬럼 순서, 참조 대상과 동작이 같으면 기존 외래 키를 사용합니다.
UPDATE carsdb.tmp_streamlit_fk_plan AS plan
JOIN (
    SELECT rc.constraint_schema, rc.table_name, rc.unique_constraint_schema, rc.referenced_table_name,
           CASE WHEN rc.delete_rule = 'NO ACTION' THEN 'RESTRICT' ELSE rc.delete_rule END AS delete_rule,
           GROUP_CONCAT(k.column_name ORDER BY k.ordinal_position) AS child_columns,
           GROUP_CONCAT(k.referenced_column_name ORDER BY k.ordinal_position) AS parent_columns
    FROM information_schema.referential_constraints AS rc
    JOIN information_schema.key_column_usage AS k
      ON k.constraint_schema = rc.constraint_schema
     AND k.table_name = rc.table_name
     AND k.constraint_name = rc.constraint_name
    WHERE rc.constraint_schema IN ('carsdb', 'safetydb')
      AND rc.update_rule IN ('RESTRICT', 'NO ACTION')
      AND k.referenced_table_name IS NOT NULL
    GROUP BY rc.constraint_schema, rc.table_name, rc.constraint_name, rc.unique_constraint_schema,
             rc.referenced_table_name, rc.delete_rule
) AS existing_fk
  ON existing_fk.constraint_schema = plan.schema_name
 AND existing_fk.table_name = plan.child_table
 AND existing_fk.child_columns = plan.child_columns
 AND existing_fk.unique_constraint_schema = plan.schema_name
 AND existing_fk.referenced_table_name = plan.parent_table
 AND existing_fk.parent_columns = plan.parent_columns
 AND existing_fk.delete_rule = plan.delete_rule
SET plan.needs_add = FALSE;

-- 복합 키의 컬럼 순서와 삭제 동작을 schema.sql과 동일하게 적용합니다.
UPDATE carsdb.tmp_streamlit_fk_plan
SET add_clause = CONCAT(
    'ADD CONSTRAINT `', fk_name, '` FOREIGN KEY (`', REPLACE(child_columns, ',', '`, `'),
    '`) REFERENCES `', schema_name, '`.`', parent_table, '` (`', REPLACE(parent_columns, ',', '`, `'), '`)',
    IF(delete_rule = 'CASCADE', ' ON DELETE CASCADE', '')
)
WHERE needs_add;

-- MySQL은 ADD FOREIGN KEY의 IF NOT EXISTS를 지원하지 않아 누락된 관계만 ALTER에 넣습니다.
SELECT COALESCE(CONCAT('ALTER TABLE `carsdb`.`newcar_models_specs` ',
                       GROUP_CONCAT(add_clause ORDER BY fk_name SEPARATOR ', ')), 'DO 0')
INTO @streamlit_fk_sql FROM carsdb.tmp_streamlit_fk_plan
WHERE schema_name = 'carsdb' AND child_table = 'newcar_models_specs' AND needs_add;
PREPARE streamlit_fk_stmt FROM @streamlit_fk_sql;
EXECUTE streamlit_fk_stmt;
DEALLOCATE PREPARE streamlit_fk_stmt;

SELECT COALESCE(CONCAT('ALTER TABLE `carsdb`.`newcar_models_trims` ',
                       GROUP_CONCAT(add_clause ORDER BY fk_name SEPARATOR ', ')), 'DO 0')
INTO @streamlit_fk_sql FROM carsdb.tmp_streamlit_fk_plan
WHERE schema_name = 'carsdb' AND child_table = 'newcar_models_trims' AND needs_add;
PREPARE streamlit_fk_stmt FROM @streamlit_fk_sql;
EXECUTE streamlit_fk_stmt;
DEALLOCATE PREPARE streamlit_fk_stmt;

SELECT COALESCE(CONCAT('ALTER TABLE `carsdb`.`newcar_models_includes` ',
                       GROUP_CONCAT(add_clause ORDER BY fk_name SEPARATOR ', ')), 'DO 0')
INTO @streamlit_fk_sql FROM carsdb.tmp_streamlit_fk_plan
WHERE schema_name = 'carsdb' AND child_table = 'newcar_models_includes' AND needs_add;
PREPARE streamlit_fk_stmt FROM @streamlit_fk_sql;
EXECUTE streamlit_fk_stmt;
DEALLOCATE PREPARE streamlit_fk_stmt;

SELECT COALESCE(CONCAT('ALTER TABLE `carsdb`.`newcar_models_options` ',
                       GROUP_CONCAT(add_clause ORDER BY fk_name SEPARATOR ', ')), 'DO 0')
INTO @streamlit_fk_sql FROM carsdb.tmp_streamlit_fk_plan
WHERE schema_name = 'carsdb' AND child_table = 'newcar_models_options' AND needs_add;
PREPARE streamlit_fk_stmt FROM @streamlit_fk_sql;
EXECUTE streamlit_fk_stmt;
DEALLOCATE PREPARE streamlit_fk_stmt;

SELECT COALESCE(CONCAT('ALTER TABLE `safetydb`.`safety_hotspot_region` ',
                       GROUP_CONCAT(add_clause ORDER BY fk_name SEPARATOR ', ')), 'DO 0')
INTO @streamlit_fk_sql FROM carsdb.tmp_streamlit_fk_plan
WHERE schema_name = 'safetydb' AND child_table = 'safety_hotspot_region' AND needs_add;
PREPARE streamlit_fk_stmt FROM @streamlit_fk_sql;
EXECUTE streamlit_fk_stmt;
DEALLOCATE PREPARE streamlit_fk_stmt;

SELECT COALESCE(CONCAT('ALTER TABLE `safetydb`.`traffic_safety_index` ',
                       GROUP_CONCAT(add_clause ORDER BY fk_name SEPARATOR ', ')), 'DO 0')
INTO @streamlit_fk_sql FROM carsdb.tmp_streamlit_fk_plan
WHERE schema_name = 'safetydb' AND child_table = 'traffic_safety_index' AND needs_add;
PREPARE streamlit_fk_stmt FROM @streamlit_fk_sql;
EXECUTE streamlit_fk_stmt;
DEALLOCATE PREPARE streamlit_fk_stmt;

SELECT constraint_schema, table_name, constraint_name, referenced_table_name, delete_rule, update_rule
FROM information_schema.referential_constraints
WHERE (constraint_schema = 'carsdb' AND table_name IN (
           'newcar_models_specs', 'newcar_models_trims', 'newcar_models_includes', 'newcar_models_options'))
   OR (constraint_schema = 'safetydb' AND table_name IN ('safety_hotspot_region', 'traffic_safety_index'))
ORDER BY constraint_schema, table_name, constraint_name;

DROP TEMPORARY TABLE carsdb.tmp_streamlit_fk_plan;
SET @streamlit_fk_sql = NULL;
