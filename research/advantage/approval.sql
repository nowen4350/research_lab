-- A second reader, using a different parser and exact decimal sizes.
-- Archive members have a one-column footer. NULL padding removes the
-- footer rows via missing Utility. Eligible totals are checked separately.
with candidate as (
    select upper(trim("Utility")) as utility, upper(trim("Service County")) as county,
        upper(trim("Service City")) as city, trim("CSLB Number") as license,
        cast(trim("App Approved Date") as date) as when_approved,
        cast(trim("System Size DC") as decimal(38,24)) as kw
    from raw
    where upper(trim("Customer Sector"))='RESIDENTIAL'
      and upper(trim("Technology Type")) in ('SOLAR PV',
              case when $revised then 'PHOTOVOLTAIC' end,
              case when $revised then 'PHOTOVOLTAIC, EXTERNAL INVERTER' end)
      and coalesce(trim("Preceding Id"),'')=''
      and upper(trim("Self Installer"))='NO'
)
select utility, county, city,
       case when regexp_full_match(license,'[0-9]+(\.0+)?')
          and try_cast(license as bigint) between 10000 and 99999999
          then cast(cast(license as bigint) as varchar)
          else '?' end as firm,
       cast(round(kw*1000) as bigint) as watts,when_approved
from candidate
where county<>'' and city<>'' and kw between 0.0005 and 10 and when_approved is not null
