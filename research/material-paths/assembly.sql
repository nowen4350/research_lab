-- Rebuild the turbine component of a reference plant, then add other plant components.
WITH turbine AS (
    SELECT facility_id,material_type_id,kg_per_turbine::DOUBLE AS kg,
           assumed_rated_turbine_capacity_mw::DOUBLE AS mw
    FROM base.current_material_quantity_per_turbine
), plant AS (
    SELECT facility_id, material_type_id, assumed_plant_size_mw::DOUBLE AS plant_mw,
           sum(kg_per_plant::DOUBLE) FILTER (WHERE component_id='turbine') AS installed,
           sum(kg_per_plant::DOUBLE) AS total
    FROM base.current_material_quantity_per_plant
    WHERE facility_id IN ('land-based wind','offshore wind')
    GROUP BY ALL
)
SELECT facility_id, material_type_id, mw, plant_mw, plant_mw/mw AS turbines,
       kg AS kg_each, installed AS turbine_kg, total AS known_plant_kg,
       abs(kg*plant_mw/mw-installed) AS residual_kg
FROM turbine LEFT JOIN plant USING (facility_id,material_type_id)
ORDER BY facility_id,material_type_id
