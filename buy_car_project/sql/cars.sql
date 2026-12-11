select DISTINCT(MAKER) from all_cars;

select * from all_cars where model_name like '%EQE%';

select * from newcar_models where model like '%EQE%';

select * from all_cars;

select * from newcar_models;

select * from newcar_models_trims where model_id = 'rexton-diesel';

select * from newcar_models_specs where model_id = 'rexton-diesel';

select DISTINCT(brand) from newcar_models;

select * from all_cars where maker = 'KG모빌리티';

select * from newcar_models where brand = 'KG모빌리티';

select maker, model_name from all_cars where maker = 'KG모빌리티';

select brand, model from newcar_models where brand = 'KG모빌리티';

select maker, model_name from all_cars order by maker asc;

select brand, model from newcar_models order by brand asc;

select
    ac.maker,
    ac.model_name
from 
    all_cars ac
where
    ac.maker in (
        select brand
        from newcar_models
    )
order by ac.maker asc;

select 
    nm.brand,
    nm.model
from
    newcar_models nm
where
    nm.brand in (
    select
        ac.maker
    from 
        all_cars ac
    where
        ac.maker in (
            select brand
            from newcar_models
        )
    )
order by nm.brand asc;

select
    DISTINCT(nm.brand),
    nm.model
from
    newcar_models nm
    left join all_cars ac on ac.maker = nm.brand;



