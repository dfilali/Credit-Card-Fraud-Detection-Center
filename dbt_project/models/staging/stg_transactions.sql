with source as (
    select * from {{ source('raw', 'raw_transactions') }}
)

select
    cast(Time as double) as transaction_time,
    cast(V1 as double) as V1,
    cast(V2 as double) as V2,
    cast(V3 as double) as V3,
    cast(V4 as double) as V4,
    cast(V5 as double) as V5,
    cast(V6 as double) as V6,
    cast(V7 as double) as V7,
    cast(V8 as double) as V8,
    cast(V9 as double) as V9,
    cast(V10 as double) as V10,
    cast(V11 as double) as V11,
    cast(V12 as double) as V12,
    cast(V13 as double) as V13,
    cast(V14 as double) as V14,
    cast(V15 as double) as V15,
    cast(V16 as double) as V16,
    cast(V17 as double) as V17,
    cast(V18 as double) as V18,
    cast(V19 as double) as V19,
    cast(V20 as double) as V20,
    cast(V21 as double) as V21,
    cast(V22 as double) as V22,
    cast(V23 as double) as V23,
    cast(V24 as double) as V24,
    cast(V25 as double) as V25,
    cast(V26 as double) as V26,
    cast(V27 as double) as V27,
    cast(V28 as double) as V28,
    cast(Amount as double) as amount,
    cast(Class as integer) as is_fraud
from source
