-- DRAFT / ILLUSTRATIVE ONLY.
-- The source() and target() placeholders are intentionally unresolved until
-- Phase 0 confirms the existing DDL project's rendering mechanism.

CREATE OR REPLACE FUNCTION {{ target("position_as_of") }}(
    P_AS_OF_DATE DATE
)
RETURNS TABLE (
    ACCOUNT_ID VARCHAR,
    INSTRUMENT_ID VARCHAR,
    AS_OF_DATE DATE,
    QUANTITY NUMBER(20, 6)
)
LANGUAGE SQL
AS
$$
    SELECT
        ACCOUNT_ID,
        INSTRUMENT_ID,
        P_AS_OF_DATE AS AS_OF_DATE,
        SUM(QUANTITY)::NUMBER(20, 6) AS QUANTITY
    FROM {{ source("trades") }}
    WHERE STATUS = 'ACTIVE'
      AND TRADE_DATE <= P_AS_OF_DATE
    GROUP BY
        ACCOUNT_ID,
        INSTRUMENT_ID
$$;
