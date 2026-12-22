-- Inspect privately. Include homonyms and distinguish the original applicant from later roles.
SELECT f.serial_no, f.filing_dt, f.registration_no, o.own_type_cd, o.own_entity_cd,
       o.own_addr_country_cd, o.own_nalty_country_cd,
       CASE WHEN o.own_entity_cd <> '01' THEN o.own_name END AS reported_name,
       EXISTS(SELECT 1 FROM base.statement s WHERE s.serial_no=f.serial_no
              AND starts_with(s.statement_type_cd,'GS')
              AND s.statement_text ILIKE '%thermal imaging%') AS imaging_goods
FROM base.case_file f JOIN base.owner o USING (serial_no)
WHERE regexp_replace(upper(f.mark_id_char),'[^A-Z0-9]','','g')='THERMALMASTER'
ORDER BY f.serial_no, o.own_seq
