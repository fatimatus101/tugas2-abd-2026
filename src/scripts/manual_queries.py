
from src import queries as q

con = q.buat_koneksi()

try:
    where, params = q.bangun_filter(
        tgl_awal="2025-01-01",
        tgl_akhir="2025-03-31"
    )

    print("\n=== KPI ===")
    print(q.query_kpi(con, where, params))

    print("\n=== AGREGASI BULANAN ===")
    print(q.query_bulanan(con, where, params))

    print("\n=== POLA JAM ===")
    print(q.query_pola_jam(con, where, params))

    print("\n=== TOP 10 WILAYAH ===")
    print(q.query_top_n(con, where, params))

finally:
    con.close()
