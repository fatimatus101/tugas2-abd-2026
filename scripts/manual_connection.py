"""Pemeriksaan koneksi manual; tidak dijalankan saat pytest mengumpulkan tes."""


def main() -> None:
    from src import queries as q

    connection = q.buat_koneksi()
    try:
        print(connection.execute("SELECT count(*) FROM transaksi").fetchone())
    finally:
        connection.close()


if __name__ == "__main__":
    main()
