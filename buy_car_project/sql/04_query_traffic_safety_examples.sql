-- 읽기 전용 조회 예제다. WHERE의 연도·지역·도로구간 ID를 바꿔 확인한다.
-- start_hour는 2시간 구간의 시작 시각이며 지점 조회는 연간 집계다.
USE safetydb;

-- 서울 종로구에서 사고가 많이 발생한 시간대
SELECT `start_hour`, `start_hour` + 2 AS `종료시각`, `accident_count`, `death_count`, `injury_count`
FROM traffic_accidents_by_hour
WHERE `stat_year` = 2025 AND `province` = '서울' AND `district` = '종로구'
ORDER BY `accident_count` DESC, `start_hour`;

-- 같은 지역의 연도별 합계
SELECT `stat_year`, SUM(`accident_count`) AS `사고합계`, SUM(`death_count`) AS `사망합계`, SUM(`injury_count`) AS `부상합계`
FROM traffic_accidents_by_hour
WHERE `province` = '서울' AND `district` = '종로구'
GROUP BY `stat_year`
ORDER BY `stat_year` DESC;

-- 종로구 사고다발 지점과 지도 좌표
SELECT `stat_year`, `spot_name`, `accident_count`, `casualty_count`, `latitude`, `longitude`
FROM traffic_accident_hotspots
WHERE `stat_year` = 2025 AND `district_code` = '11110'
ORDER BY `accident_count` DESC, `spot_code`
LIMIT 10;

SELECT `overall_score`, `overall_grade`, `group_rank`, `pedestrian_grade`, `road_environment_grade`
FROM traffic_safety_index
WHERE `stat_year` = 2025 AND `province` = '서울' AND `district` = '종로구';

-- 서울 종로구의 도로형태별 사고와 인명피해를 조회합니다.
SELECT a.`stat_year`, a.`province`, a.`district`, s.`road_shape_group`, a.`road_shape`,
       a.`accident_count`, a.`death_count`, a.`injury_count`
FROM traffic_accidents_by_road_shape AS a
JOIN safety_road_shape AS s ON s.`road_shape` = a.`road_shape`
WHERE a.`stat_year` = 2025 AND a.`province` = '서울' AND a.`district` = '종로구'
ORDER BY a.`accident_count` DESC, a.`road_shape`;

-- 같은 지역의 가해운전자 차종별 사고 집계를 별도로 조회합니다.
SELECT `stat_year`, `province`, `district`, `at_fault_vehicle_type`, `accident_count`, `death_count`, `injury_count`
FROM traffic_accidents_by_vehicle_type
WHERE `stat_year` = 2025 AND `province` = '서울' AND `district` = '종로구'
ORDER BY `accident_count` DESC, `at_fault_vehicle_type`;

-- 선택한 연도의 전체 수록 구간 중 도로위험도지수가 높은 10개 구간을 조회합니다.
SELECT `stat_year`, `segment_link_id`, `road_risk_index`, `link_length_m`,
       `fatal_accident_count`, `serious_injury_accident_count`, `minor_injury_accident_count`
FROM road_segment_safety_risk
WHERE `stat_year` = 2025
ORDER BY `road_risk_index` DESC, `segment_link_id`
LIMIT 10;

-- 연도와 구간 ID로 상세 정보를 조회합니다. 원본 WKT의 좌표계는 지도에 쓰기 전에 확인합니다.
SELECT `stat_year`, `segment_link_id`, `road_risk_index`, `link_length_m`, `geometry_wkt`
FROM road_segment_safety_risk
WHERE `stat_year` = 2025 AND `segment_link_id` = '3950026800_48860250_25';

-- TAAS·TMACS 시도별 합계와 중대사고 지표를 함께 조회합니다.
SELECT * FROM province_safety;
