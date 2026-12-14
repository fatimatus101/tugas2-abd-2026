"""Contoh menjalankan kueri manual; tidak dijalankan saat pytest collection."""


def main() -> None:
    from src import queries as q

    connection = q.buat_koneksi()
    try:
        where, params = q.bangun_filter()
        print(q.query_kpi(connection, where, params))
        print(q.query_agregasi_temporal(connection, where, params, "day").head())
    finally:
        connection.close()


if __name__ == "__main__":
    main()
