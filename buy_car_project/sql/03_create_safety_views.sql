-- 팀 DB 조회 뷰 6개. 기존 한글 조회 헤더와 연결 권한 방식을 유지합니다.
USE safetydb;

SET NAMES utf8mb4 COLLATE utf8mb4_0900_as_cs;
CREATE OR REPLACE SQL SECURITY INVOKER VIEW `experience_hour_safety` AS
with `context_codes` as (select `c`.`context_id` AS `context_id`,`c`.`period_id` AS `period_id`,`e`.`numeric_code` AS `experience_code`,`h`.`numeric_code` AS `start_hour`,`v`.`numeric_code` AS `vehicle_type_code` 
    from (((`safetydb`.`accident_driver_context` `c` 
    join `safetydb`.`accident_category` `e` on(((`e`.`category_axis` = `c`.`experience_axis`) and (`e`.`category_code` = `c`.`experience_code`)))) 
    join `safetydb`.`accident_category` `h` on(((`h`.`category_axis` = `c`.`time_slot_axis`) and (`h`.`category_code` = `c`.`time_slot_code`)))) 
    join `safetydb`.`accident_category` `v` on(((`v`.`category_axis` = `c`.`vehicle_type_axis`) and (`v`.`category_code` = `c`.`vehicle_type_code`))))),
    `taas` as (select `p`.`period_id` AS `period_id`,`a`.`experience_code` AS `experience_code`,`a`.`start_hour` AS `start_hour`,sum(`a`.`accident_count`) AS `accident_count`,sum(`a`.`death_count`) AS `death_count`,sum(`a`.`injury_count`) AS `injury_count` 
    from (`safetydb`.`dim_period` `p` 
    join (select `f`.`stat_year` AS `stat_year`,`x`.`numeric_code` AS `experience_code`,`h`.`numeric_code` AS `start_hour`,`f`.`accident_count` AS `accident_count`,`f`.`death_count` AS `death_count`,`f`.`injury_count` AS `injury_count` 
    from ((`safetydb`.`accident_national_cross_stats` `f` 
    join `safetydb`.`accident_category` `x` on(((`x`.`category_axis` = `f`.`category_axis_a`) and (`x`.`category_code` = `f`.`category_code_a`)))) 
    join `safetydb`.`accident_category` `h` on(((`h`.`category_axis` = `f`.`category_axis_b`) and (`h`.`category_code` = `f`.`category_code_b`)))) 
    where (`f`.`aggregation_type` = '경력×시간대')) `a` on((`a`.`stat_year` between `p`.`start_year` and `p`.`end_year`))) 
    group by `p`.`period_id`,`a`.`experience_code`,`a`.`start_hour` 
    having (count(distinct `a`.`stat_year`) = max(((`p`.`end_year` - `p`.`start_year`) + 1)))),
    `tmacs` as (select `c`.`period_id` AS `period_id`,`c`.`experience_code` AS `experience_code`,`c`.`start_hour` AS `start_hour`,sum(`a`.`accident_count`) AS `accident_count`,sum(`a`.`death_count`) AS `death_count`,sum(`a`.`major_accident_count`) AS `major_accident_count`,sum(`a`.`serious_passenger_accident_count`) AS `serious_passenger_accident_count`,sum(`a`.`serious_freight_accident_count`) AS `serious_freight_accident_count` 
    from (`safetydb`.`accident_driver_environment_stats` `a` 
    join `context_codes` `c` on((`a`.`context_id` = `c`.`context_id`))) 
    where (`a`.`environment_axis` = '도로종류') 
    group by `c`.`period_id`,`c`.`experience_code`,`c`.`start_hour`),
    `comparison_keys` as (select `taas`.`period_id` AS `period_id`,`taas`.`experience_code` AS `experience_code`,`taas`.`start_hour` AS `start_hour` 
    from `taas` union select `tmacs`.`period_id` AS `period_id`,`tmacs`.`experience_code` AS `experience_code`,`tmacs`.`start_hour` AS `start_hour` 
    from `tmacs`) select `k`.`period_id` AS `period_id`,`p`.`start_year` AS `start_year`,`p`.`end_year` AS `end_year`,`k`.`experience_code` AS `experience_code`,`k`.`start_hour` AS `start_hour`,(cast(`e`.`taas_category_name` as char(24) charset utf8mb4) collate utf8mb4_0900_as_cs) AS `TAAS경력명`,(cast(`e`.`tmacs_category_name` as char(24) charset utf8mb4) collate utf8mb4_0900_as_cs) AS `TMACS경력명`,(`k`.`start_hour` + 2) AS `종료시각`,(case when ((`a`.`period_id` is null) or (`b`.`period_id` is null) or (`a`.`accident_count` = `b`.`accident_count`)) then coalesce(`a`.`accident_count`,`b`.`accident_count`) end) AS `accident_count`,(case when ((`a`.`period_id` is null) or (`b`.`period_id` is null) or (`a`.`death_count` = `b`.`death_count`)) then coalesce(`a`.`death_count`,`b`.`death_count`) end) AS `death_count`,`a`.`injury_count` AS `injury_count`,`b`.`major_accident_count` AS `major_accident_count`,`b`.`serious_passenger_accident_count` AS `serious_passenger_accident_count`,`b`.`serious_freight_accident_count` AS `serious_freight_accident_count`,round(((100.0 * `b`.`death_count`) / nullif(`b`.`accident_count`,0)),2) AS `TMACS치사율`,`a`.`accident_count` AS `TAAS사고건수`,`b`.`accident_count` AS `TMACS사고건수`,`a`.`death_count` AS `TAAS사망자수`,`b`.`death_count` AS `TMACS사망자수`,((case when (`a`.`period_id` is null) then 'TMACS만' when (`b`.`period_id` is null) then 'TAAS만' when ((`a`.`accident_count` = `b`.`accident_count`) and (`a`.`death_count` = `b`.`death_count`)) then '일치' else '차이' end) collate utf8mb4_0900_ai_ci) AS `일치상태` 
    from ((((`comparison_keys` `k` 
    join `safetydb`.`dim_period` `p` on((`p`.`period_id` = `k`.`period_id`))) 
    join `safetydb`.`accident_category` `e` on(((`e`.`category_axis` = '경력') and (`e`.`numeric_code` = `k`.`experience_code`)))) left 
    join `taas` `a` on(((`a`.`period_id` = `k`.`period_id`) and (`a`.`experience_code` = `k`.`experience_code`) and (`a`.`start_hour` = `k`.`start_hour`)))) left 
    join `tmacs` `b` on(((`b`.`period_id` = `k`.`period_id`) and (`b`.`experience_code` = `k`.`experience_code`) and (`b`.`start_hour` = `k`.`start_hour`))));

SET NAMES utf8mb4 COLLATE utf8mb4_0900_as_cs;
CREATE OR REPLACE SQL SECURITY INVOKER VIEW `hour_safety` AS
with `context_codes` as (select `c`.`context_id` AS `context_id`,`c`.`period_id` AS `period_id`,`e`.`numeric_code` AS `experience_code`,`h`.`numeric_code` AS `start_hour`,`v`.`numeric_code` AS `vehicle_type_code` 
    from (((`safetydb`.`accident_driver_context` `c` 
    join `safetydb`.`accident_category` `e` on(((`e`.`category_axis` = `c`.`experience_axis`) and (`e`.`category_code` = `c`.`experience_code`)))) 
    join `safetydb`.`accident_category` `h` on(((`h`.`category_axis` = `c`.`time_slot_axis`) and (`h`.`category_code` = `c`.`time_slot_code`)))) 
    join `safetydb`.`accident_category` `v` on(((`v`.`category_axis` = `c`.`vehicle_type_axis`) and (`v`.`category_code` = `c`.`vehicle_type_code`))))),
    `taas` as (select `p`.`period_id` AS `period_id`,`a`.`start_hour` AS `start_hour`,sum(`a`.`accident_count`) AS `accident_count`,sum(`a`.`death_count`) AS `death_count`,sum(`a`.`injury_count`) AS `injury_count` 
    from (`safetydb`.`dim_period` `p` 
    join `safetydb`.`traffic_accidents_by_hour` `a` on((`a`.`stat_year` between `p`.`start_year` and `p`.`end_year`))) 
    group by `p`.`period_id`,`a`.`start_hour` 
    having (count(distinct `a`.`stat_year`) = max(((`p`.`end_year` - `p`.`start_year`) + 1)))),
    `tmacs` as (select `c`.`period_id` AS `period_id`,`c`.`start_hour` AS `start_hour`,sum(`a`.`accident_count`) AS `accident_count`,sum(`a`.`death_count`) AS `death_count`,sum(`a`.`major_accident_count`) AS `major_accident_count`,sum(`a`.`serious_passenger_accident_count`) AS `serious_passenger_accident_count`,sum(`a`.`serious_freight_accident_count`) AS `serious_freight_accident_count` 
    from (`safetydb`.`accident_driver_environment_stats` `a` 
    join `context_codes` `c` on((`a`.`context_id` = `c`.`context_id`))) 
    where (`a`.`environment_axis` = '도로종류') 
    group by `c`.`period_id`,`c`.`start_hour`),
    `comparison_keys` as (select `taas`.`period_id` AS `period_id`,`taas`.`start_hour` AS `start_hour` 
    from `taas` union select `tmacs`.`period_id` AS `period_id`,`tmacs`.`start_hour` AS `start_hour` 
    from `tmacs`) select `k`.`period_id` AS `period_id`,`p`.`start_year` AS `start_year`,`p`.`end_year` AS `end_year`,`k`.`start_hour` AS `start_hour`,(`k`.`start_hour` + 2) AS `종료시각`,(case when ((`a`.`period_id` is null) or (`b`.`period_id` is null) or (`a`.`accident_count` = `b`.`accident_count`)) then coalesce(`a`.`accident_count`,`b`.`accident_count`) end) AS `accident_count`,(case when ((`a`.`period_id` is null) or (`b`.`period_id` is null) or (`a`.`death_count` = `b`.`death_count`)) then coalesce(`a`.`death_count`,`b`.`death_count`) end) AS `death_count`,`a`.`injury_count` AS `injury_count`,`b`.`major_accident_count` AS `major_accident_count`,`b`.`serious_passenger_accident_count` AS `serious_passenger_accident_count`,`b`.`serious_freight_accident_count` AS `serious_freight_accident_count`,round(((100.0 * `b`.`death_count`) / nullif(`b`.`accident_count`,0)),2) AS `TMACS치사율`,`a`.`accident_count` AS `TAAS사고건수`,`b`.`accident_count` AS `TMACS사고건수`,`a`.`death_count` AS `TAAS사망자수`,`b`.`death_count` AS `TMACS사망자수`,((case when (`a`.`period_id` is null) then 'TMACS만' when (`b`.`period_id` is null) then 'TAAS만' when ((`a`.`accident_count` = `b`.`accident_count`) and (`a`.`death_count` = `b`.`death_count`)) then '일치' else '차이' end) collate utf8mb4_0900_ai_ci) AS `일치상태` 
    from (((`comparison_keys` `k` 
    join `safetydb`.`dim_period` `p` on((`p`.`period_id` = `k`.`period_id`))) left 
    join `taas` `a` on(((`a`.`period_id` = `k`.`period_id`) and (`a`.`start_hour` = `k`.`start_hour`)))) left 
    join `tmacs` `b` on(((`b`.`period_id` = `k`.`period_id`) and (`b`.`start_hour` = `k`.`start_hour`))));

SET NAMES utf8mb4 COLLATE utf8mb4_0900_as_cs;
CREATE OR REPLACE SQL SECURITY INVOKER VIEW `province_safety` AS
with `taas` as (select `p`.`period_id` AS `period_id`,`a`.`province` AS `province`,sum(`a`.`accident_count`) AS `accident_count`,sum(`a`.`death_count`) AS `death_count`,sum(`a`.`injury_count`) AS `injury_count` 
    from (`safetydb`.`dim_period` `p` 
    join `safetydb`.`traffic_accidents_by_hour` `a` on((`a`.`stat_year` between `p`.`start_year` and `p`.`end_year`))) 
    group by `p`.`period_id`,`a`.`province` 
    having (count(distinct `a`.`stat_year`) = max(((`p`.`end_year` - `p`.`start_year`) + 1)))),
    `tmacs` as (select `a`.`period_id` AS `period_id`,`a`.`province_code` AS `province`,`a`.`accident_count` AS `accident_count`,`a`.`death_count` AS `death_count`,`a`.`major_accident_count` AS `major_accident_count`,`a`.`serious_passenger_accident_count` AS `serious_passenger_accident_count`,`a`.`serious_freight_accident_count` AS `serious_freight_accident_count` 
    from `safetydb`.`accident_province_period_stats` `a`),
    `comparison_keys` as (select `taas`.`period_id` AS `period_id`,`taas`.`province` AS `province` 
    from `taas` union select `tmacs`.`period_id` AS `period_id`,`tmacs`.`province` AS `province` 
    from `tmacs`) select `k`.`period_id` AS `period_id`,`p`.`start_year` AS `start_year`,`p`.`end_year` AS `end_year`,`k`.`province` AS `province`,(case when ((`a`.`period_id` is null) or (`b`.`period_id` is null) or (`a`.`accident_count` = `b`.`accident_count`)) then coalesce(`a`.`accident_count`,`b`.`accident_count`) end) AS `accident_count`,(case when ((`a`.`period_id` is null) or (`b`.`period_id` is null) or (`a`.`death_count` = `b`.`death_count`)) then coalesce(`a`.`death_count`,`b`.`death_count`) end) AS `death_count`,`a`.`injury_count` AS `injury_count`,`b`.`major_accident_count` AS `major_accident_count`,`b`.`serious_passenger_accident_count` AS `serious_passenger_accident_count`,`b`.`serious_freight_accident_count` AS `serious_freight_accident_count`,round(((100.0 * `b`.`death_count`) / nullif(`b`.`accident_count`,0)),2) AS `TMACS치사율`,`a`.`accident_count` AS `TAAS사고건수`,`b`.`accident_count` AS `TMACS사고건수`,`a`.`death_count` AS `TAAS사망자수`,`b`.`death_count` AS `TMACS사망자수`,((case when (`a`.`period_id` is null) then 'TMACS만' when (`b`.`period_id` is null) then 'TAAS만' when ((`a`.`accident_count` = `b`.`accident_count`) and (`a`.`death_count` = `b`.`death_count`)) then '일치' else '차이' end) collate utf8mb4_0900_ai_ci) AS `일치상태` 
    from (((`comparison_keys` `k` 
    join `safetydb`.`dim_period` `p` on((`p`.`period_id` = `k`.`period_id`))) left 
    join `taas` `a` on(((`a`.`period_id` = `k`.`period_id`) and (`a`.`province` = `k`.`province`)))) left 
    join `tmacs` `b` on(((`b`.`period_id` = `k`.`period_id`) and (`b`.`province` = `k`.`province`))));

SET NAMES utf8mb4 COLLATE utf8mb4_0900_as_cs;
CREATE OR REPLACE SQL SECURITY INVOKER VIEW `road_shape_safety` AS
with `context_codes` as (select `c`.`context_id` AS `context_id`,`c`.`period_id` AS `period_id`,`e`.`numeric_code` AS `experience_code`,`h`.`numeric_code` AS `start_hour`,`v`.`numeric_code` AS `vehicle_type_code` 
    from (((`safetydb`.`accident_driver_context` `c` 
    join `safetydb`.`accident_category` `e` on(((`e`.`category_axis` = `c`.`experience_axis`) and (`e`.`category_code` = `c`.`experience_code`)))) 
    join `safetydb`.`accident_category` `h` on(((`h`.`category_axis` = `c`.`time_slot_axis`) and (`h`.`category_code` = `c`.`time_slot_code`)))) 
    join `safetydb`.`accident_category` `v` on(((`v`.`category_axis` = `c`.`vehicle_type_axis`) and (`v`.`category_code` = `c`.`vehicle_type_code`))))),
    `taas` as (select `p`.`period_id` AS `period_id`,`a`.`road_shape` AS `road_shape`,sum(`a`.`accident_count`) AS `accident_count`,sum(`a`.`death_count`) AS `death_count`,sum(`a`.`injury_count`) AS `injury_count` 
    from (`safetydb`.`dim_period` `p` 
    join `safetydb`.`traffic_accidents_by_road_shape` `a` on((`a`.`stat_year` between `p`.`start_year` and `p`.`end_year`))) 
    group by `p`.`period_id`,`a`.`road_shape` 
    having (count(distinct `a`.`stat_year`) = max(((`p`.`end_year` - `p`.`start_year`) + 1)))),
    `tmacs` as (select `c`.`period_id` AS `period_id`,`m`.`standard_road_shape` AS `road_shape`,sum(`a`.`accident_count`) AS `accident_count`,sum(`a`.`death_count`) AS `death_count`,sum(`a`.`major_accident_count`) AS `major_accident_count`,sum(`a`.`serious_passenger_accident_count`) AS `serious_passenger_accident_count`,sum(`a`.`serious_freight_accident_count`) AS `serious_freight_accident_count` 
    from ((`safetydb`.`accident_driver_environment_stats` `a` 
    join `context_codes` `c` on((`a`.`context_id` = `c`.`context_id`))) 
    join `safetydb`.`accident_category` `m` on(((`m`.`category_axis` = `a`.`environment_axis`) and (`m`.`category_code` = `a`.`environment_code`)))) 
    where (`a`.`environment_axis` = '도로형태') 
    group by `c`.`period_id`,`m`.`standard_road_shape`),
    `comparison_keys` as (select `taas`.`period_id` AS `period_id`,`taas`.`road_shape` AS `road_shape` 
    from `taas` union select `tmacs`.`period_id` AS `period_id`,`tmacs`.`road_shape` AS `road_shape` 
    from `tmacs`) select `k`.`period_id` AS `period_id`,`p`.`start_year` AS `start_year`,`p`.`end_year` AS `end_year`,`k`.`road_shape` AS `road_shape`,`s`.`road_shape_group` AS `road_shape_group`,(case when ((`a`.`period_id` is null) or (`b`.`period_id` is null) or (`a`.`accident_count` = `b`.`accident_count`)) then coalesce(`a`.`accident_count`,`b`.`accident_count`) end) AS `accident_count`,(case when ((`a`.`period_id` is null) or (`b`.`period_id` is null) or (`a`.`death_count` = `b`.`death_count`)) then coalesce(`a`.`death_count`,`b`.`death_count`) end) AS `death_count`,`a`.`injury_count` AS `injury_count`,`b`.`major_accident_count` AS `major_accident_count`,`b`.`serious_passenger_accident_count` AS `serious_passenger_accident_count`,`b`.`serious_freight_accident_count` AS `serious_freight_accident_count`,round(((100.0 * `b`.`death_count`) / nullif(`b`.`accident_count`,0)),2) AS `TMACS치사율`,`a`.`accident_count` AS `TAAS사고건수`,`b`.`accident_count` AS `TMACS사고건수`,`a`.`death_count` AS `TAAS사망자수`,`b`.`death_count` AS `TMACS사망자수`,((case when (`a`.`period_id` is null) then 'TMACS만' when (`b`.`period_id` is null) then 'TAAS만' when ((`a`.`accident_count` = `b`.`accident_count`) and (`a`.`death_count` = `b`.`death_count`)) then '일치' else '차이' end) collate utf8mb4_0900_ai_ci) AS `일치상태` 
    from ((((`comparison_keys` `k` 
    join `safetydb`.`dim_period` `p` on((`p`.`period_id` = `k`.`period_id`))) 
    join `safetydb`.`safety_road_shape` `s` on((`k`.`road_shape` = `s`.`road_shape`))) left 
    join `taas` `a` on(((`a`.`period_id` = `k`.`period_id`) and (`a`.`road_shape` = `k`.`road_shape`)))) left 
    join `tmacs` `b` on(((`b`.`period_id` = `k`.`period_id`) and (`b`.`road_shape` = `k`.`road_shape`))));

SET NAMES utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE OR REPLACE SQL SECURITY INVOKER VIEW `safety_region_accidents_annual` AS
select `safetydb`.`traffic_accidents_by_hour`.`stat_year` AS `stat_year`,`safetydb`.`traffic_accidents_by_hour`.`province` AS `province`,`safetydb`.`traffic_accidents_by_hour`.`district` AS `district`,sum(`safetydb`.`traffic_accidents_by_hour`.`accident_count`) AS `accident_count`,sum(`safetydb`.`traffic_accidents_by_hour`.`death_count`) AS `death_count`,sum(`safetydb`.`traffic_accidents_by_hour`.`injury_count`) AS `injury_count` 
    from `safetydb`.`traffic_accidents_by_hour` 
    group by `safetydb`.`traffic_accidents_by_hour`.`stat_year`,`safetydb`.`traffic_accidents_by_hour`.`province`,`safetydb`.`traffic_accidents_by_hour`.`district`;

SET NAMES utf8mb4 COLLATE utf8mb4_0900_as_cs;
CREATE OR REPLACE SQL SECURITY INVOKER VIEW `vehicle_hour_safety` AS
with `context_codes` as (select `c`.`context_id` AS `context_id`,`c`.`period_id` AS `period_id`,`e`.`numeric_code` AS `experience_code`,`h`.`numeric_code` AS `start_hour`,`v`.`numeric_code` AS `vehicle_type_code` 
    from (((`safetydb`.`accident_driver_context` `c` 
    join `safetydb`.`accident_category` `e` on(((`e`.`category_axis` = `c`.`experience_axis`) and (`e`.`category_code` = `c`.`experience_code`)))) 
    join `safetydb`.`accident_category` `h` on(((`h`.`category_axis` = `c`.`time_slot_axis`) and (`h`.`category_code` = `c`.`time_slot_code`)))) 
    join `safetydb`.`accident_category` `v` on(((`v`.`category_axis` = `c`.`vehicle_type_axis`) and (`v`.`category_code` = `c`.`vehicle_type_code`))))),
    `taas` as (select `p`.`period_id` AS `period_id`,`a`.`vehicle_type_code` AS `vehicle_type_code`,`a`.`start_hour` AS `start_hour`,sum(`a`.`accident_count`) AS `accident_count`,sum(`a`.`death_count`) AS `death_count`,sum(`a`.`injury_count`) AS `injury_count` 
    from (`safetydb`.`dim_period` `p` 
    join (select `f`.`stat_year` AS `stat_year`,`x`.`numeric_code` AS `vehicle_type_code`,`h`.`numeric_code` AS `start_hour`,`f`.`accident_count` AS `accident_count`,`f`.`death_count` AS `death_count`,`f`.`injury_count` AS `injury_count` 
    from ((`safetydb`.`accident_national_cross_stats` `f` 
    join `safetydb`.`accident_category` `x` on(((`x`.`category_axis` = `f`.`category_axis_a`) and (`x`.`category_code` = `f`.`category_code_a`)))) 
    join `safetydb`.`accident_category` `h` on(((`h`.`category_axis` = `f`.`category_axis_b`) and (`h`.`category_code` = `f`.`category_code_b`)))) 
    where (`f`.`aggregation_type` = '차종×시간대')) `a` on((`a`.`stat_year` between `p`.`start_year` and `p`.`end_year`))) 
    group by `p`.`period_id`,`a`.`vehicle_type_code`,`a`.`start_hour` 
    having (count(distinct `a`.`stat_year`) = max(((`p`.`end_year` - `p`.`start_year`) + 1)))),
    `tmacs` as (select `c`.`period_id` AS `period_id`,`c`.`vehicle_type_code` AS `vehicle_type_code`,`c`.`start_hour` AS `start_hour`,sum(`a`.`accident_count`) AS `accident_count`,sum(`a`.`death_count`) AS `death_count`,sum(`a`.`major_accident_count`) AS `major_accident_count`,sum(`a`.`serious_passenger_accident_count`) AS `serious_passenger_accident_count`,sum(`a`.`serious_freight_accident_count`) AS `serious_freight_accident_count` 
    from (`safetydb`.`accident_driver_environment_stats` `a` 
    join `context_codes` `c` on((`a`.`context_id` = `c`.`context_id`))) 
    where (`a`.`environment_axis` = '도로종류') 
    group by `c`.`period_id`,`c`.`vehicle_type_code`,`c`.`start_hour`),
    `comparison_keys` as (select `taas`.`period_id` AS `period_id`,`taas`.`vehicle_type_code` AS `vehicle_type_code`,`taas`.`start_hour` AS `start_hour` 
    from `taas` union select `tmacs`.`period_id` AS `period_id`,`tmacs`.`vehicle_type_code` AS `vehicle_type_code`,`tmacs`.`start_hour` AS `start_hour` 
    from `tmacs`) select `k`.`period_id` AS `period_id`,`p`.`start_year` AS `start_year`,`p`.`end_year` AS `end_year`,`k`.`vehicle_type_code` AS `vehicle_type_code`,`k`.`start_hour` AS `start_hour`,(cast(`v`.`taas_category_name` as char(32) charset utf8mb4) collate utf8mb4_0900_as_cs) AS `차종`,(`k`.`start_hour` + 2) AS `종료시각`,(case when ((`a`.`period_id` is null) or (`b`.`period_id` is null) or (`a`.`accident_count` = `b`.`accident_count`)) then coalesce(`a`.`accident_count`,`b`.`accident_count`) end) AS `accident_count`,(case when ((`a`.`period_id` is null) or (`b`.`period_id` is null) or (`a`.`death_count` = `b`.`death_count`)) then coalesce(`a`.`death_count`,`b`.`death_count`) end) AS `death_count`,`a`.`injury_count` AS `injury_count`,`b`.`major_accident_count` AS `major_accident_count`,`b`.`serious_passenger_accident_count` AS `serious_passenger_accident_count`,`b`.`serious_freight_accident_count` AS `serious_freight_accident_count`,round(((100.0 * `b`.`death_count`) / nullif(`b`.`accident_count`,0)),2) AS `TMACS치사율`,`a`.`accident_count` AS `TAAS사고건수`,`b`.`accident_count` AS `TMACS사고건수`,`a`.`death_count` AS `TAAS사망자수`,`b`.`death_count` AS `TMACS사망자수`,((case when (`a`.`period_id` is null) then 'TMACS만' when (`b`.`period_id` is null) then 'TAAS만' when ((`a`.`accident_count` = `b`.`accident_count`) and (`a`.`death_count` = `b`.`death_count`)) then '일치' else '차이' end) collate utf8mb4_0900_ai_ci) AS `일치상태` 
    from ((((`comparison_keys` `k` 
    join `safetydb`.`dim_period` `p` on((`p`.`period_id` = `k`.`period_id`))) 
    join `safetydb`.`accident_category` `v` on(((`v`.`category_axis` = '차종') and (`v`.`numeric_code` = `k`.`vehicle_type_code`)))) left 
    join `taas` `a` on(((`a`.`period_id` = `k`.`period_id`) and (`a`.`vehicle_type_code` = `k`.`vehicle_type_code`) and (`a`.`start_hour` = `k`.`start_hour`)))) left 
    join `tmacs` `b` on(((`b`.`period_id` = `k`.`period_id`) and (`b`.`vehicle_type_code` = `k`.`vehicle_type_code`) and (`b`.`start_hour` = `k`.`start_hour`))));

