      ******************************************************************
      * PROGRAM  : STOREOPS
      * SYSTEM   : PLANT MAINTENANCE & STORES (MANUFACTURING)
      * PURPOSE  : ON-LINE / BATCH MANAGEMENT OF SPARE-PART INVENTORY
      *            HELD IN THE PLANT STORES.  SUPPORTS PART ISSUE,
      *            PART RECEIPT, STOCK ENQUIRY AND RE-ORDER REPORTING.
      * DATABASE : DB2  -  TABLE PART_MASTER, TABLE STOCK_TXN
      * NOTE     : LEGACY MAINFRAME SOURCE - INPUT TO MODERNIZATION.
      ******************************************************************
       IDENTIFICATION DIVISION.
       PROGRAM-ID. STOREOPS.
       AUTHOR. PLANT-IT.

       ENVIRONMENT DIVISION.
       CONFIGURATION SECTION.

       DATA DIVISION.
       WORKING-STORAGE SECTION.

      *----------------------------------------------------------------*
      *    DB2 COMMUNICATION AREA + HOST VARIABLES                      *
      *----------------------------------------------------------------*
           EXEC SQL INCLUDE SQLCA END-EXEC.

           EXEC SQL BEGIN DECLARE SECTION END-EXEC.
       01  HV-PART-NUMBER        PIC X(10).
       01  HV-DESCRIPTION        PIC X(40).
       01  HV-WAREHOUSE-LOC      PIC X(08).
       01  HV-QTY-ON-HAND        PIC S9(07) COMP-3.
       01  HV-REORDER-POINT      PIC S9(07) COMP-3.
       01  HV-REORDER-QTY        PIC S9(07) COMP-3.
       01  HV-UNIT-COST          PIC S9(07)V99 COMP-3.
       01  HV-STATUS-CODE        PIC X(01).
       01  HV-TXN-TYPE           PIC X(01).
       01  HV-TXN-QTY            PIC S9(07) COMP-3.
       01  HV-TXN-REFERENCE      PIC X(20).
           EXEC SQL END DECLARE SECTION END-EXEC.

      *----------------------------------------------------------------*
      *    TRANSACTION INPUT AREA (FROM CICS MAP OR BATCH FILE)         *
      *----------------------------------------------------------------*
       01  WS-INPUT.
           05  WS-FUNCTION       PIC X(01).
               88  FN-ENQUIRE    VALUE 'Q'.
               88  FN-ISSUE      VALUE 'I'.
               88  FN-RECEIPT    VALUE 'R'.
               88  FN-ADD-PART   VALUE 'A'.
               88  FN-REORDER    VALUE 'P'.
           05  WS-IN-PART-NUM    PIC X(10).
           05  WS-IN-QTY         PIC S9(07).
           05  WS-IN-REFERENCE   PIC X(20).

       01  WS-MESSAGES.
           05  WS-MSG            PIC X(60).
           05  WS-RETURN-CODE    PIC 9(02) VALUE 00.

       PROCEDURE DIVISION.
      *================================================================*
       0000-MAIN.
           PERFORM 1000-EVALUATE-FUNCTION
           PERFORM 9000-COMMIT-AND-EXIT
           GOBACK.

      *================================================================*
       1000-EVALUATE-FUNCTION.
           EVALUATE TRUE
               WHEN FN-ENQUIRE
                   PERFORM 2000-STOCK-ENQUIRY
               WHEN FN-ISSUE
                   PERFORM 3000-ISSUE-PART
               WHEN FN-RECEIPT
                   PERFORM 4000-RECEIVE-PART
               WHEN FN-ADD-PART
                   PERFORM 5000-ADD-PART
               WHEN FN-REORDER
                   PERFORM 6000-REORDER-REPORT
               WHEN OTHER
                   MOVE 'INVALID FUNCTION CODE'      TO WS-MSG
                   MOVE 12                            TO WS-RETURN-CODE
           END-EVALUATE.

      *================================================================*
      *    STOCK ENQUIRY - READ A SINGLE PART                           *
      *================================================================*
       2000-STOCK-ENQUIRY.
           MOVE WS-IN-PART-NUM TO HV-PART-NUMBER
           EXEC SQL
               SELECT PART_DESC, WAREHOUSE_LOC, QTY_ON_HAND,
                      REORDER_POINT, REORDER_QTY, UNIT_COST, STATUS_CODE
                 INTO :HV-DESCRIPTION, :HV-WAREHOUSE-LOC, :HV-QTY-ON-HAND,
                      :HV-REORDER-POINT, :HV-REORDER-QTY, :HV-UNIT-COST,
                      :HV-STATUS-CODE
                 FROM PART_MASTER
                WHERE PART_NUMBER = :HV-PART-NUMBER
           END-EXEC
           EVALUATE SQLCODE
               WHEN 0
                   MOVE 'ENQUIRY OK'          TO WS-MSG
               WHEN 100
                   MOVE 'PART NOT FOUND'      TO WS-MSG
                   MOVE 04                     TO WS-RETURN-CODE
               WHEN OTHER
                   MOVE 'DB2 ERROR ON ENQUIRY' TO WS-MSG
                   MOVE 16                     TO WS-RETURN-CODE
           END-EVALUATE.

      *================================================================*
      *    ISSUE PART - DECREMENT STOCK, WRITE TRANSACTION             *
      *================================================================*
       3000-ISSUE-PART.
           MOVE WS-IN-PART-NUM TO HV-PART-NUMBER
           MOVE WS-IN-QTY      TO HV-TXN-QTY
           EXEC SQL
               SELECT QTY_ON_HAND INTO :HV-QTY-ON-HAND
                 FROM PART_MASTER
                WHERE PART_NUMBER = :HV-PART-NUMBER
                  FOR UPDATE OF QTY_ON_HAND
           END-EXEC
           IF SQLCODE = 100
               MOVE 'PART NOT FOUND'          TO WS-MSG
               MOVE 04                         TO WS-RETURN-CODE
           ELSE
               IF HV-QTY-ON-HAND < HV-TXN-QTY
                   MOVE 'INSUFFICIENT STOCK'  TO WS-MSG
                   MOVE 08                     TO WS-RETURN-CODE
               ELSE
                   SUBTRACT HV-TXN-QTY FROM HV-QTY-ON-HAND
                   EXEC SQL
                       UPDATE PART_MASTER
                          SET QTY_ON_HAND = :HV-QTY-ON-HAND
                        WHERE PART_NUMBER = :HV-PART-NUMBER
                   END-EXEC
                   MOVE 'I'              TO HV-TXN-TYPE
                   MOVE WS-IN-REFERENCE  TO HV-TXN-REFERENCE
                   PERFORM 7000-WRITE-TRANSACTION
                   MOVE 'PART ISSUED'    TO WS-MSG
               END-IF
           END-IF.

      *================================================================*
      *    RECEIVE PART - INCREMENT STOCK, WRITE TRANSACTION          *
      *================================================================*
       4000-RECEIVE-PART.
           MOVE WS-IN-PART-NUM TO HV-PART-NUMBER
           MOVE WS-IN-QTY      TO HV-TXN-QTY
           EXEC SQL
               SELECT QTY_ON_HAND INTO :HV-QTY-ON-HAND
                 FROM PART_MASTER
                WHERE PART_NUMBER = :HV-PART-NUMBER
                  FOR UPDATE OF QTY_ON_HAND
           END-EXEC
           IF SQLCODE = 100
               MOVE 'PART NOT FOUND'          TO WS-MSG
               MOVE 04                         TO WS-RETURN-CODE
           ELSE
               ADD HV-TXN-QTY TO HV-QTY-ON-HAND
               EXEC SQL
                   UPDATE PART_MASTER
                      SET QTY_ON_HAND = :HV-QTY-ON-HAND
                    WHERE PART_NUMBER = :HV-PART-NUMBER
               END-EXEC
               MOVE 'R'              TO HV-TXN-TYPE
               MOVE WS-IN-REFERENCE  TO HV-TXN-REFERENCE
               PERFORM 7000-WRITE-TRANSACTION
               MOVE 'PART RECEIVED'  TO WS-MSG
           END-IF.

      *================================================================*
      *    ADD A NEW PART TO THE MASTER                                *
      *================================================================*
       5000-ADD-PART.
           MOVE WS-IN-PART-NUM TO HV-PART-NUMBER
           EXEC SQL
               INSERT INTO PART_MASTER
                   (PART_NUMBER, PART_DESC, WAREHOUSE_LOC,
                    QTY_ON_HAND, REORDER_POINT, REORDER_QTY,
                    UNIT_COST, STATUS_CODE)
               VALUES
                   (:HV-PART-NUMBER, :HV-DESCRIPTION, :HV-WAREHOUSE-LOC,
                    :HV-QTY-ON-HAND, :HV-REORDER-POINT, :HV-REORDER-QTY,
                    :HV-UNIT-COST, :HV-STATUS-CODE)
           END-EXEC
           EVALUATE SQLCODE
               WHEN 0
                   MOVE 'PART ADDED'            TO WS-MSG
               WHEN -803
                   MOVE 'PART ALREADY EXISTS'   TO WS-MSG
                   MOVE 08                       TO WS-RETURN-CODE
               WHEN OTHER
                   MOVE 'DB2 ERROR ON INSERT'   TO WS-MSG
                   MOVE 16                       TO WS-RETURN-CODE
           END-EVALUATE.

      *================================================================*
      *    RE-ORDER REPORT - LIST PARTS AT / BELOW RE-ORDER POINT     *
      *================================================================*
       6000-REORDER-REPORT.
           EXEC SQL
               DECLARE REORDER_CUR CURSOR FOR
                   SELECT PART_NUMBER, PART_DESC, QTY_ON_HAND,
                          REORDER_POINT, REORDER_QTY
                     FROM PART_MASTER
                    WHERE QTY_ON_HAND <= REORDER_POINT
                      AND STATUS_CODE = 'A'
                    ORDER BY PART_NUMBER
           END-EXEC
           EXEC SQL OPEN REORDER_CUR END-EXEC
           PERFORM UNTIL SQLCODE NOT = 0
               EXEC SQL
                   FETCH REORDER_CUR
                    INTO :HV-PART-NUMBER, :HV-DESCRIPTION,
                         :HV-QTY-ON-HAND, :HV-REORDER-POINT,
                         :HV-REORDER-QTY
               END-EXEC
               IF SQLCODE = 0
                   PERFORM 6100-PRINT-REORDER-LINE
               END-IF
           END-PERFORM
           EXEC SQL CLOSE REORDER_CUR END-EXEC
           MOVE 'REORDER REPORT COMPLETE' TO WS-MSG.

       6100-PRINT-REORDER-LINE.
           DISPLAY 'REORDER '  HV-PART-NUMBER ' '
                   HV-DESCRIPTION ' OH=' HV-QTY-ON-HAND
                   ' RP=' HV-REORDER-POINT
                   ' SUGGEST=' HV-REORDER-QTY.

      *================================================================*
      *    WRITE STOCK TRANSACTION HISTORY ROW                         *
      *================================================================*
       7000-WRITE-TRANSACTION.
           EXEC SQL
               INSERT INTO STOCK_TXN
                   (PART_NUMBER, TXN_TYPE, TXN_QTY,
                    TXN_REFERENCE, TXN_TIMESTAMP)
               VALUES
                   (:HV-PART-NUMBER, :HV-TXN-TYPE, :HV-TXN-QTY,
                    :HV-TXN-REFERENCE, CURRENT TIMESTAMP)
           END-EXEC
           IF SQLCODE NOT = 0
               MOVE 'DB2 ERROR WRITING TXN' TO WS-MSG
               MOVE 16                       TO WS-RETURN-CODE
           END-IF.

      *================================================================*
       9000-COMMIT-AND-EXIT.
           IF WS-RETURN-CODE = 00
               EXEC SQL COMMIT WORK END-EXEC
           ELSE
               EXEC SQL ROLLBACK WORK END-EXEC
           END-IF
           DISPLAY 'STOREOPS RC=' WS-RETURN-CODE ' ' WS-MSG.
