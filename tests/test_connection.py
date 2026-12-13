from src import queries as q

con = q.buat_koneksi()

print("Koneksi DuckDB berhasil!")

result = con.execute("""
    SELECT COUNT(*) AS total_rows
    FROM transaksi
""").fetchone()

print("Total baris:", result[0])

con.close()