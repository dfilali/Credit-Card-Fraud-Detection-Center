with staging as (
    select * from {{ ref('stg_transactions') }}
),

binned_analytics as (
    select
        is_fraud,
        case 
            when amount < 10 then '01. Low (<10)'
            when amount < 50 then '02. Medium-Low (10-50)'
            when amount < 100 then '03. Medium (50-100)'
            when amount < 500 then '04. Medium-High (100-500)'
            else '05. High (500+)'
        end as amount_bucket,
        count(*) as transaction_count,
        sum(amount) as total_amount,
        avg(amount) as avg_amount
    from staging
    group by is_fraud, amount_bucket
)

select * from binned_analytics
