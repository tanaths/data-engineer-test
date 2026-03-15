import pymysql
import pandas as pd

DB_CONFIG = {
    "host": "localhost",
    "port": 3307,
    "user": "root",
    "password": "admin123",
    "database": "de_database",
    "connect_timeout": 10
}

def get_conn():
    return pymysql.connect(**DB_CONFIG)

def create_tables(conn):
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS DM_SalesReport (
            Period     VARCHAR(10),
            Class       VARCHAR(10),
            Model       VARCHAR(50),
            Total       DECIMAL(15,6)
        )            
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS DM_AfterSalesReport (
            Period         VARCHAR(10),
            Vin             VARCHAR(255),
            CustomerName   VARCHAR(255),
            Address         VARCHAR(255),
            CountService   INT,
            Priority        VARCHAR(10)
        )
    """)
    conn.commit()
    cursor.close()
    print(f"Table created")

def load_data(conn):
    cursor = conn.cursor()

    # DM_SalesReport
    cursor.execute("TRUNCATE TABLE DM_SalesReport")
    try:
        cursor.execute("""
            INSERT INTO DM_SalesReport (Period, Class, Model, Total)
            WITH cte AS (
                SELECT
                    DATE_FORMAT(InvoiceDate, '%Y-%m') AS Period,
                    Model,
                    SUM(Price) AS Total
                FROM Sales
                GROUP BY DATE_FORMAT(InvoiceDate, '%Y-%m'), Model
            )
            SELECT
                Period,
                CASE
                    WHEN Total BETWEEN 100000000 AND 250000000 THEN 'LOW'
                    WHEN Total BETWEEN 250000001 AND 400000000 THEN 'MEDIUM'
                    WHEN Total > 400000000 THEN 'HIGH'
                END AS Class,
                Model,
                Total
            FROM cte
            ORDER BY Period, Class, Model
        """)
        print("[OK] DM_SalesReport selesai")
    except Exception as e:
        print(f"[ERROR] DM_SalesReport: {e}")

    # DM_AfterSalesReport
    cursor.execute("TRUNCATE TABLE DM_AfterSalesReport")
    try:
        cursor.execute("""
            INSERT INTO DM_AfterSalesReport (Period, Vin, CustomerName, Address, CountService, Priority)
            WITH cte AS (
                SELECT
                    c.ID,
                    c.Name,
                    ca.Address,
                    a.Vin,
                    a.ServiceTicket,
                    a.ServiceDate,
                    a.ServiceType
                FROM Customers c
                LEFT JOIN CustomerAddresses ca ON c.ID = ca.CustomerID
                LEFT JOIN AfterSales a ON c.ID = a.CustomerID
            ),
            service_count AS (
                SELECT Vin, COUNT(ServiceType) AS CountService
                FROM AfterSales
                GROUP BY Vin
            )
            SELECT
                COALESCE(DATE_FORMAT(cte.ServiceDate, '%Y-%m'), 'N/A') AS Period,
                cte.Vin,
                cte.Name AS CustomerName,
                cte.Address,
                COALESCE(sc.CountService, 0) AS CountService,
                CASE
                    WHEN COALESCE(sc.CountService, 0) > 10 THEN 'HIGH'
                    WHEN COALESCE(sc.CountService, 0) BETWEEN 5 AND 10 THEN 'MED'
                    ELSE 'LOW'
                END AS Priority
            FROM cte
            LEFT JOIN service_count sc ON cte.Vin = sc.Vin
            GROUP BY
                COALESCE(DATE_FORMAT(cte.ServiceDate, '%Y-%m'), 'N/A'),
                cte.Vin,
                CustomerName,
                Address,
                sc.CountService,
                Priority
            ORDER BY Period, Priority
        """)
        print("[OK] DM_AfterSalesReport selesai")
    except Exception as e:
        print(f"[ERROR] DM_AfterSalesReport: {e}")

    conn.commit()
    cursor.close()

def run():
    conn = get_conn()
    create_tables(conn)
    load_data(conn)
if __name__ == "__main__":
    run()

