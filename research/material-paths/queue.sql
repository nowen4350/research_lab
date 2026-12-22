-- Synthetic monthly deliveries and capacity. One material, no scrap, no substitution.
-- All other required inputs assumed available. No real manufacturer is represented.
WITH RECURSIVE
recipe AS (
    SELECT kg_per_turbine::DECIMAL(18,7) AS copper_kg
    FROM base.current_material_quantity_per_turbine
    WHERE facility_id='land-based wind' AND material_type_id='copper'
),
periods(month_no, deliveries_kg, slots) AS (VALUES (1,10000,4),(2,18000,2),(3,0,3)),
variants(scenario,extra_kg,extra_slots) AS (
    VALUES ('baseline',0,0),('extra delivery in month 1',4000,0),('extra slot in month 2',0,1)
),
schedule AS (
    SELECT scenario,month_no,deliveries_kg+if(month_no=1,extra_kg,0) AS arrivals,
           slots+if(month_no=2,extra_slots,0) AS capacity,copper_kg
    FROM periods CROSS JOIN variants CROSS JOIN recipe
),
stock(scenario,month_no,completed,remaining_kg,possible,capacity) AS (
    SELECT scenario,0,0,0::DECIMAL(18,7),0,0 FROM variants
    UNION ALL
    SELECT s.scenario,s.month_no,units,available-units*s.copper_kg,possible_units,s.capacity
    FROM stock prev JOIN schedule s
      ON s.scenario=prev.scenario AND s.month_no=prev.month_no+1
    CROSS JOIN LATERAL (SELECT prev.remaining_kg+s.arrivals AS available)
    CROSS JOIN LATERAL (SELECT floor(available/s.copper_kg)::INTEGER AS possible_units)
    CROSS JOIN LATERAL (SELECT least(possible_units,s.capacity) AS units)
)
SELECT scenario,month_no,completed,remaining_kg,possible,capacity,
       sum(completed) OVER (PARTITION BY scenario ORDER BY month_no) AS cumulative
FROM stock WHERE month_no>0 ORDER BY scenario,month_no
