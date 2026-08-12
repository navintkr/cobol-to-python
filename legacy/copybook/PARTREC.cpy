      ******************************************************************
      * COPYBOOK : PARTREC                                             *
      * PURPOSE  : PART MASTER RECORD LAYOUT SHARED ACROSS THE         *
      *            PLANT STORES PROGRAMS (STOREOPS, STORPT, STORLOAD). *
      ******************************************************************
       01  PART-MASTER-RECORD.
           05  PM-PART-NUMBER      PIC X(10).
           05  PM-PART-DESC        PIC X(40).
           05  PM-WAREHOUSE-LOC    PIC X(08).
           05  PM-QTY-ON-HAND      PIC S9(07) COMP-3.
           05  PM-REORDER-POINT    PIC S9(07) COMP-3.
           05  PM-REORDER-QTY      PIC S9(07) COMP-3.
           05  PM-UNIT-COST        PIC S9(07)V99 COMP-3.
           05  PM-STATUS-CODE      PIC X(01).
               88  PM-ACTIVE       VALUE 'A'.
               88  PM-OBSOLETE     VALUE 'O'.
               88  PM-HELD         VALUE 'H'.
