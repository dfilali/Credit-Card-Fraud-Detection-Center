with staging as (
    select * from {{ ref('stg_transactions') }}
),

stats_summary as (
    select
        avg(amount) as avg_amount,
        stddev_samp(amount) as std_amount,
        avg(transaction_time) as avg_time,
        stddev_samp(transaction_time) as std_time
    from staging
),

scaled as (
    select
        (s.transaction_time - stats.avg_time) / stats.std_time as scaled_time,
        s.V1, s.V2, s.V3, s.V4, s.V5, s.V6, s.V7, s.V8, s.V9, s.V10,
        s.V11, s.V12, s.V13, s.V14, s.V15, s.V16, s.V17, s.V18, s.V19, s.V20,
        s.V21, s.V22, s.V23, s.V24, s.V25, s.V26, s.V27, s.V28,
        s.amount,
        ln(s.amount + 1.0) as log_amount,
        (s.amount - stats.avg_amount) / stats.std_amount as scaled_amount,
        s.is_fraud
    from staging s
    cross join stats_summary stats
)

select * from scaled
