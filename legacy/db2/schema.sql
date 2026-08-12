------------------------------------------------------------------------
-- DB2 for z/OS  -  PLANT STORES SCHEMA (LEGACY SOURCE OF TRUTH)
-- These are the original DB2 DDL definitions used by STOREOPS.cbl.
-- The modernized app maps these to Azure SQL Hyperscale (already
-- migrated by the customer's data track).  Kept here for reference so
-- the target SQLAlchemy models stay faithful to the mainframe schema.
------------------------------------------------------------------------

CREATE TABLE PART_MASTER (
    PART_NUMBER    CHAR(10)      NOT NULL,
    PART_DESC      VARCHAR(40)   NOT NULL,
    WAREHOUSE_LOC  CHAR(8)       NOT NULL,
    QTY_ON_HAND    INTEGER       NOT NULL WITH DEFAULT 0,
    REORDER_POINT  INTEGER       NOT NULL WITH DEFAULT 0,
    REORDER_QTY    INTEGER       NOT NULL WITH DEFAULT 0,
    UNIT_COST      DECIMAL(9,2)  NOT NULL WITH DEFAULT 0,
    STATUS_CODE    CHAR(1)       NOT NULL WITH DEFAULT 'A',
    PRIMARY KEY (PART_NUMBER)
);

CREATE TABLE STOCK_TXN (
    TXN_ID         INTEGER       NOT NULL GENERATED ALWAYS AS IDENTITY,
    PART_NUMBER    CHAR(10)      NOT NULL,
    TXN_TYPE       CHAR(1)       NOT NULL,   -- I = ISSUE, R = RECEIPT
    TXN_QTY        INTEGER       NOT NULL,
    TXN_REFERENCE  VARCHAR(20),
    TXN_TIMESTAMP  TIMESTAMP     NOT NULL WITH DEFAULT CURRENT TIMESTAMP,
    PRIMARY KEY (TXN_ID),
    FOREIGN KEY (PART_NUMBER) REFERENCES PART_MASTER (PART_NUMBER)
);

CREATE INDEX XPART_STATUS ON PART_MASTER (STATUS_CODE, QTY_ON_HAND);
CREATE INDEX XTXN_PART    ON STOCK_TXN   (PART_NUMBER, TXN_TIMESTAMP);
