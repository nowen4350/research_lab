-- Narrow public registry links. IDs are namespaced by the source and object type.
CREATE TEMP VIEW us_reports AS
SELECT DISTINCT registry_id,facility_id,company,naics FROM tri;
CREATE TEMP VIEW ca_reports AS
SELECT DISTINCT facility_id,company,naics FROM npri;
CREATE TEMP VIEW us_sites AS
SELECT DISTINCT t.registry_id,t.facility_id,t.company,t.naics,f.state_code,f.city_name
FROM us_reports t JOIN facilities f USING(registry_id);
CREATE TEMP VIEW epa_industries AS
SELECT DISTINCT registry_id,naics_code FROM industry
WHERE regexp_full_match(naics_code,'[0-9]{6}');

-- A listing can refer to a branch or site of the registered organization.
CREATE TEMP VIEW listed AS
SELECT DISTINCT city,district,label,registration FROM municipal;
CREATE TEMP VIEW registrations AS
SELECT DISTINCT lei,registry_id,legal_name FROM reg.lei2
WHERE jurisdiction='CN' AND authority='RA000092';
CREATE TEMP VIEW by_code AS
SELECT l.*,r.lei,r.legal_name FROM listed l JOIN registrations r
 ON l.registration=r.registry_id
WHERE regexp_full_match(l.registration,'[0-9A-HJ-NPQRTUWXY]{18}');
CREATE TEMP VIEW by_name AS
SELECT l.*,r.lei FROM listed l JOIN registrations r ON l.label=r.legal_name;

-- A name node represents a reported spelling. No global company ID is inferred.
CREATE TEMP VIEW registry_edges AS
SELECT DISTINCT 'epa-frs:'||registry_id AS src,'tri_id' AS kind,'epa-tri:'||facility_id AS dst
FROM us_sites
UNION ALL SELECT DISTINCT 'epa-tri:'||facility_id,'reported_parent','tri-name:'||company
 FROM us_sites WHERE company IS NOT NULL
UNION ALL SELECT 'epa-frs:'||registry_id,'industry','us-naics:'||naics_code FROM epa_industries
 WHERE registry_id IS NOT NULL
UNION ALL SELECT DISTINCT 'ca-npri:'||facility_id,'reported_operator','npri-name:'||company
 FROM ca_reports WHERE company IS NOT NULL
UNION ALL SELECT DISTINCT 'ca-npri:'||facility_id,'industry','ca-naics:'||naics
 FROM ca_reports WHERE naics IS NOT NULL
UNION ALL SELECT DISTINCT 'cn-registration:'||registration,'reported_lei','lei:'||lei
 FROM by_code;
