"""Dashboard analitik NYC TLC Yellow Taxi Jan-Mar 2025."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import download_data
from src import queries as q

ROOT = Path(__file__).resolve().parent
INK = "#172B4D"
MUTED = "#667085"
ACCENT = "#2563EB"

st.set_page_config(
    page_title="NYC Yellow Taxi | Data Explorer",
    page_icon="🚕",
    layout="wide",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp { background: #F5F7FA; color: #172B4D; }
    [data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #E7EAF0; }
    .block-container { padding-top: 1.7rem; max-width: 1500px; }
    .eyebrow { color: #667085; font-size: .76rem; font-weight: 700; letter-spacing: .12em; }
    .main-title { color: #172B4D; font-size: 2rem; font-weight: 700; margin: .25rem 0; }
    .sub-title { color: #667085; margin-bottom: 1.2rem; }
    div[data-testid="stMetric"] { background: #FFFFFF; border: 1px solid #E7EAF0; padding: 1rem; border-radius: 12px; }
    div[data-testid="stMetricLabel"] { color: #667085; }
    div[data-testid="stMetricValue"] { color: #172B4D; font-weight: 700; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner="Menyiapkan dataset NYC Yellow Taxi...")
def connection():
    """Siapkan Parquet bersih bila belum ada, lalu buat koneksi DuckDB."""
    # Backend memilih sumber berdasarkan DATA_SOURCE.
    # Sumber lokal akan menyiapkan Parquet bila belum tersedia;
    # sumber Hugging Face akan mengambil file dari HF_PARQUET_PATH.
    return q.buat_koneksi()


@st.cache_data(ttl=3600, show_spinner=False)
def filter_options():
    return q.opsi_filter(connection())


@st.cache_data(ttl=300, show_spinner=False)
def run_query(name: str, where: str, params: tuple, *args):
    """Jalankan fungsi query backend dengan parameter yang sesuai."""
    fn = getattr(q, name)
    return fn(connection(), where, list(params), *args)


@st.cache_data(ttl=3600, show_spinner="Memuat geometri zona taksi...")
def load_zone_geojson():
    """Unduh/ekstrak shapefile hanya saat peta diminta, bukan saat startup."""
    import geopandas as gpd

    shp_path = download_data.ensure_shapefile()
    gdf = gpd.read_file(shp_path)
    if gdf.crs is None:
        raise ValueError("Shapefile tidak memiliki informasi CRS.")
    gdf = gdf.to_crs(epsg=4326)
    gdf["LocationID"] = pd.to_numeric(gdf["LocationID"], errors="coerce")
    gdf = gdf.dropna(subset=["LocationID"]).copy()
    gdf["LocationID"] = gdf["LocationID"].astype(int)
    return json.loads(gdf[["LocationID", "geometry"]].to_json())


def usd(value):
    return "—" if value is None or pd.isna(value) else f"${value:,.2f}"


def fmt(value):
    return "—" if value is None or pd.isna(value) else f"{value:,.0f}"


def layout(fig, height=390):
    fig.update_layout(
        height=height,
        margin=dict(l=12, r=12, t=45, b=12),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(family="DM Sans", color=INK),
        legend=dict(orientation="h", y=1.02, x=1, xanchor="right"),
    )
    fig.update_xaxes(showgrid=False, linecolor="#E7EAF0")
    fig.update_yaxes(gridcolor="#EEF1F5", zeroline=False)
    return fig


st.markdown(
    '<div class="eyebrow">TRANSPORTATION INTELLIGENCE · NYC TLC</div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="main-title">Yellow Taxi Data Explorer</div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="sub-title">Analisis perjalanan taksi kuning New York City · Januari–Maret 2025</div>',
    unsafe_allow_html=True,
)

# Persiapan data dan koneksi. Jika gagal, tampilkan pesan dan hentikan render secara aman.
try:
    _ = connection()
    opts = filter_options()
except Exception as exc:
    st.error(f"Dataset atau koneksi backend belum siap: {exc}")
    st.info(
        "Periksa DATA_SOURCE dan konfigurasi HF_PARQUET_PATH jika memakai Hugging Face. "
        "Untuk sumber lokal, pastikan akses unduhan TLC dan modul src.cleaning.clean tersedia."
    )
    st.stop()

boroughs = [value for value in (opts.get("borough") or []) if value]
zones = [value for value in (opts.get("wilayah") or []) if value]
categories = [value for value in (opts.get("kategori") or []) if value]
min_date = opts.get("tgl_min")
max_date = opts.get("tgl_max")
if min_date is None or max_date is None:
    st.error("Rentang tanggal dataset tidak tersedia.")
    st.stop()

# Inisialisasi nilai widget hanya pada sesi pertama.
st.session_state.setdefault("filter_boroughs", [])
st.session_state.setdefault("filter_zones", [])
st.session_state.setdefault("filter_categories", [])
st.session_state.setdefault("filter_dates", (min_date, max_date))
st.session_state.setdefault("filter_metric", "Tarif perjalanan")

with st.sidebar:
    st.header("Filter analisis")
    st.caption("Seluruh KPI dan grafik mengikuti filter aktif.")
    if st.button("Reset Filter", use_container_width=True, type="secondary"):
        st.session_state["filter_boroughs"] = []
        st.session_state["filter_zones"] = []
        st.session_state["filter_categories"] = []
        st.session_state["filter_dates"] = (min_date, max_date)
        st.session_state["filter_metric"] = "Tarif perjalanan"
        st.rerun()

    selected_boroughs = st.multiselect(
        "Borough", boroughs, key="filter_boroughs", placeholder="Semua borough"
    )
    selected_zones = st.multiselect(
        "Zona penjemputan", zones, key="filter_zones", placeholder="Semua zona"
    )
    selected_categories = st.multiselect(
        "Kategori pembayaran",
        categories,
        key="filter_categories",
        placeholder="Semua kategori",
    )
    date_range = st.date_input(
        "Rentang tanggal",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
        format="DD/MM/YYYY",
        key="filter_dates",
    )
    if isinstance(date_range, date):
        date_range = (date_range, date_range)
    if len(date_range) != 2:
        st.warning("Pilih tanggal awal dan akhir.")
        st.stop()
    if date_range[0] > date_range[1]:
        st.warning("Tanggal awal tidak boleh melewati tanggal akhir.")
        st.stop()

    metric_label = st.selectbox(
        "Metrik grafik tren",
        [
            "Tarif perjalanan",
            "Durasi perjalanan",
            "Jarak perjalanan",
            "Total tagihan",
            "Tip",
        ],
        key="filter_metric",
    )
    metric_map = {
        "Tarif perjalanan": ("nilai_metrik", "Tarif rata-rata (USD)"),
        "Durasi perjalanan": ("durasi_menit", "Durasi rata-rata (menit)"),
        "Jarak perjalanan": ("trip_distance", "Jarak rata-rata (mil)"),
        "Total tagihan": ("total_amount", "Total tagihan rata-rata (USD)"),
        "Tip": ("tip_amount", "Tip rata-rata (USD)"),
    }
    metric_col, metric_axis = metric_map[metric_label]
    st.divider()
    st.caption("Sumber data: NYC Taxi & Limousine Commission")

where, params_list = q.bangun_filter(
    borough=tuple(selected_boroughs) or None,
    wilayah=tuple(selected_zones) or None,
    kategori=tuple(selected_categories) or None,
    tgl_awal=date_range[0],
    tgl_akhir=date_range[1],
)
params = tuple(params_list)

# KPI utama mengikuti semua filter aktif.
kpi = run_query("query_kpi", where, params)
busiest = run_query("query_hari_tersibuk", where, params)
monthly = run_query("query_bulanan", where, params)

# KPI perubahan membandingkan bulan penuh Januari dan Maret; filter tanggal sidebar
# sengaja tidak diterapkan agar perbandingan tidak berubah menjadi bulan parsial.
where_months, params_months = q.bangun_filter(
    borough=tuple(selected_boroughs) or None,
    wilayah=tuple(selected_zones) or None,
    kategori=tuple(selected_categories) or None,
    tgl_awal=date(2025, 1, 1),
    tgl_akhir=date(2025, 3, 31),
)
monthly_comparison = run_query("query_bulanan", where_months, tuple(params_months))
change = q.perubahan_akhir_vs_awal(monthly_comparison)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total perjalanan", fmt(kpi.get("total_transaksi")))
k2.metric("Rata-rata tarif", usd(kpi.get("rata_rata_metrik")))
busy_date = busiest["tanggal"].strftime("%d %b %Y") if busiest.get("tanggal") else "—"
k3.metric("Hari tersibuk", busy_date, f'{fmt(busiest.get("volume"))} perjalanan')
k4.metric(
    "Perubahan volume bulanan",
    f"{change:+.1f}%" if change is not None else "—",
    "Maret vs Januari 2025 · bulan penuh",
)
st.caption(
    "KPI perubahan bulanan membandingkan Januari dan Maret 2025 secara penuh; "
    "filter wilayah dan pembayaran tetap diterapkan."
)
st.divider()

t1, t2, t3, t4 = st.tabs(
    ["01  Tren temporal", "02  Distribusi & anomali", "03  Analisis wilayah", "04  Data detail"]
)

with t1:
    st.subheader("Pergerakan perjalanan dari waktu ke waktu")
    st.caption(
        "Grafik batang menunjukkan jumlah perjalanan, sedangkan garis menunjukkan "
        "rata-rata metrik yang dipilih. Gunakan pilihan agregasi untuk melihat "
        "pola harian, mingguan, atau bulanan."
    )

    period = st.radio("Agregasi waktu", ["Harian", "Mingguan", "Bulanan"], horizontal=True)
    interval = {"Harian": "day", "Mingguan": "week", "Bulanan": "month"}[period]
    temporal = run_query("query_agregasi_temporal", where, params, interval, metric_col)
    if temporal.is_empty():
        st.warning("Tidak ada data untuk filter ini.")
    else:
        trend = temporal.to_pandas()
        trend["periode_waktu"] = pd.to_datetime(trend["periode_waktu"])
        fig = go.Figure()
        fig.add_bar(
            x=trend["periode_waktu"],
            y=trend["volume"],
            name="Jumlah perjalanan",
            marker_color="#CBD5E1",
        )
        fig.add_scatter(
            x=trend["periode_waktu"],
            y=trend["rata_nilai"],
            name=metric_axis,
            mode="lines+markers",
            line=dict(color=ACCENT, width=2.5),
            yaxis="y2",
        )
        fig.update_layout(
            title="Volume perjalanan dan metrik rata-rata",
            yaxis=dict(title="Jumlah perjalanan"),
            yaxis2=dict(title=metric_axis, overlaying="y", side="right", showgrid=False),
            barmode="overlay",
        )
        fig.update_xaxes(rangeslider_visible=(period == "Harian"))
        st.plotly_chart(layout(fig, 430), use_container_width=True)

    st.markdown("#### Moving average volume 7 hari")
    daily_for_ma = run_query("query_agregasi_temporal", where, params, "day", metric_col)
    if daily_for_ma.height:
        ma_df = q.hitung_moving_average_polars(
            daily_for_ma.sort("periode_waktu"), col_name="volume", window_size=7
        ).to_pandas()
        ma_df["periode_waktu"] = pd.to_datetime(ma_df["periode_waktu"])
        ma_fig = go.Figure()
        ma_fig.add_scatter(
            x=ma_df["periode_waktu"], y=ma_df["volume"], mode="lines",
            name="Volume harian", line=dict(color="#CBD5E1", width=1.5),
        )
        ma_fig.add_scatter(
            x=ma_df["periode_waktu"], y=ma_df["ma_7d"], mode="lines",
            name="Moving average 7 hari", line=dict(color=ACCENT, width=2.8),
        )
        ma_fig.update_layout(
            title="Volume perjalanan harian dan moving average 7 hari",
            xaxis_title="Tanggal", yaxis_title="Jumlah perjalanan",
        )
        st.plotly_chart(layout(ma_fig, 350), use_container_width=True)
        st.caption("Enam hari pertama belum memiliki nilai MA karena jendela 7 hari belum lengkap.")

    monthly_df = monthly.to_pandas()
    if not monthly_df.empty:
        monthly_df["bulan"] = pd.to_datetime(monthly_df["bulan"]).dt.strftime("%B %Y")
        monthly_df = monthly_df.rename(
            columns={
                "bulan": "Bulan",
                "volume": "Jumlah perjalanan",
                "rata_nilai": "Rata-rata tarif (USD)",
                "persen_perubahan": "Perubahan (%)",
            }
        )
        st.markdown("#### Ringkasan bulanan")
        st.dataframe(monthly_df, hide_index=True, use_container_width=True)

    st.markdown("#### Pola perjalanan berdasarkan hari dan jam")
    hourly = run_query("query_pola_jam", where, params)
    heat = q.pivot_heatmap(hourly)
    if not heat.is_empty():
        heat_pd = heat.to_pandas().set_index("hari").reindex(range(1, 8)).fillna(0)
        heat_pd.index = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
        heat_fig = px.imshow(
            heat_pd,
            aspect="auto",
            color_continuous_scale="Blues",
            labels={"x": "Jam", "y": "Hari", "color": "Perjalanan"},
        )
        st.plotly_chart(layout(heat_fig, 350), use_container_width=True)
    else:
        st.info("Tidak ada data pola jam untuk filter ini.")

with t2:
    st.subheader("Distribusi kategori pembayaran dan nilai perjalanan")
    st.caption(
        "Komposisi pembayaran memperlihatkan proporsi setiap kategori. "
        "Box plot membandingkan sebaran nilai perjalanan antarkategori, "
        "sedangkan deteksi anomali IQR menandai volume harian yang berada "
        "di luar batas statistik."
    )

    distribution = run_query("query_distribusi_kategori", where, params)
    if distribution.is_empty():
        st.warning("Tidak ada data untuk filter ini.")
    else:
        distribution_pd = distribution.to_pandas()
        col_a, col_b = st.columns(2)
        with col_a:
            pie = px.pie(
                distribution_pd,
                names="kategori",
                values="jumlah_item",
                hole=0.58,
                title="Komposisi kategori pembayaran",
            )
            pie.update_traces(textposition="inside", textinfo="percent")
            st.plotly_chart(layout(pie), use_container_width=True)
        with col_b:
            bar = px.bar(
                distribution_pd.sort_values("jumlah_item"),
                x="jumlah_item",
                y="kategori",
                orientation="h",
                title="Jumlah perjalanan per kategori",
                labels={"jumlah_item": "Jumlah perjalanan", "kategori": "Kategori"},
            )
            st.plotly_chart(layout(bar), use_container_width=True)

    st.markdown("#### Distribusi nilai perjalanan")
    sample = run_query("query_sampel_acak", where, params, 20000)
    if sample.is_empty():
        st.info("Tidak ada sampel untuk kombinasi filter ini.")
    else:
        sample_pd = sample.to_pandas()
        box_column = st.selectbox(
            "Variabel distribusi",
            ["nilai_metrik", "durasi_menit", "trip_distance"],
            format_func=lambda value: {
                "nilai_metrik": "Tarif (USD)",
                "durasi_menit": "Durasi (menit)",
                "trip_distance": "Jarak (mil)",
            }[value],
        )
        st.caption(
            "Box plot menggunakan sampel acak hingga 20.000 perjalanan "
            f"dari hasil filter aktif (jumlah sampel: {len(sample_pd):,})."
        )
        box = px.box(
            sample_pd,
            x="kategori",
            y=box_column,
            color="kategori",
            points=False,
            title="Box plot berdasarkan kategori pembayaran",
        )
        box.update_layout(showlegend=False)
        st.plotly_chart(layout(box, 420), use_container_width=True)

    st.markdown("#### Deteksi anomali volume harian")
    st.caption("Metode IQR: Q1 − 1,5×IQR hingga Q3 + 1,5×IQR pada volume harian.")
    daily = run_query("query_agregasi_temporal", where, params, "day", "nilai_metrik")
    if daily.height >= 4:
        anomaly = q.deteksi_anomali_iqr_polars(daily, "volume").to_pandas()
        anomaly["periode_waktu"] = pd.to_datetime(anomaly["periode_waktu"])
        anomaly_fig = px.scatter(
            anomaly,
            x="periode_waktu",
            y="volume",
            color="is_outlier",
            color_discrete_map={True: "#D92D20", False: ACCENT},
            title="Volume harian — titik merah menandai anomali IQR",
            labels={
                "periode_waktu": "Tanggal",
                "volume": "Perjalanan",
                "is_outlier": "Anomali",
            },
        )
        st.plotly_chart(layout(anomaly_fig, 350), use_container_width=True)
    else:
        st.info("Pilih rentang tanggal lebih panjang untuk deteksi anomali.")

with t3:
    st.subheader("Aktivitas perjalanan berdasarkan wilayah penjemputan")
    st.caption(
        "Analisis menggunakan wilayah asal perjalanan (PULocationID). "
        "Grafik membandingkan jumlah perjalanan berdasarkan borough dan zona, "
        "sedangkan warna pada peta menunjukkan tingkat aktivitas penjemputan "
        "di setiap zona."
    )
    col_a, col_b = st.columns(2)
    borough_summary = run_query("query_ringkasan_wilayah", where, params, "borough", 20)
    top_zones = run_query("query_top_n", where, params, "wilayah", "nilai_metrik", 10)
    with col_a:
        if not borough_summary.is_empty():
            borough_pd = borough_summary.to_pandas().sort_values("total_transaksi")
            borough_fig = px.bar(
                borough_pd,
                x="total_transaksi",
                y="borough",
                orientation="h",
                title="Jumlah perjalanan per borough",
                labels={"total_transaksi": "Perjalanan", "borough": "Borough"},
            )
            st.plotly_chart(layout(borough_fig, 410), use_container_width=True)
        else:
            st.info("Tidak ada ringkasan borough untuk filter ini.")
    with col_b:
        if not top_zones.is_empty():
            zones_pd = top_zones.to_pandas().sort_values("total_frekuensi")
            zones_fig = px.bar(
                zones_pd,
                x="total_frekuensi",
                y="wilayah",
                orientation="h",
                title="10 zona dengan perjalanan terbanyak",
                labels={"total_frekuensi": "Perjalanan", "wilayah": "Zona"},
            )
            st.plotly_chart(layout(zones_fig, 410), use_container_width=True)
        else:
            st.info("Tidak ada zona untuk filter ini.")

    st.markdown("#### Peta zona penjemputan NYC")
    zone_data = run_query("query_per_id_zona", where, params)
    if zone_data.is_empty():
        st.info("Tidak ada data zona untuk ditampilkan pada peta.")
    else:
        try:
            zone_geojson = load_zone_geojson()
            zone_pd = zone_data.to_pandas()
            zone_pd["PULocationID"] = pd.to_numeric(
                zone_pd["PULocationID"], errors="coerce"
            )
            zone_pd = zone_pd.dropna(subset=["PULocationID"])
            zone_pd["PULocationID"] = zone_pd["PULocationID"].astype(int)
            map_fig = px.choropleth_map(
                zone_pd,
                geojson=zone_geojson,
                locations="PULocationID",
                featureidkey="properties.LocationID",
                color="total_transaksi",
                hover_name="wilayah",
                hover_data={
                    "borough": True,
                    "total_transaksi": ":,",
                    "rata_rata_metrik": ":.2f",
                },
                color_continuous_scale="Blues",
                map_style="carto-positron",
                zoom=9,
                center={"lat": 40.73, "lon": -73.94},
                opacity=0.72,
                labels={"total_transaksi": "Jumlah perjalanan"},
            )
            map_fig.update_layout(height=580, margin=dict(l=0, r=0, t=20, b=0))
            st.plotly_chart(map_fig, use_container_width=True)
        except Exception as exc:
            st.warning(f"Peta belum dapat ditampilkan: {exc}")
            st.info(
                "Grafik borough dan zona tetap tersedia. Peta memerlukan GeoPandas, "
                "Pyogrio/GDAL, dan akses untuk mengunduh shapefile TLC."
            )

with t4:
    st.subheader("Cuplikan data perjalanan")
    st.caption(
        "Tabel menampilkan maksimal 1.000 perjalanan dengan total tagihan tertinggi "
        "setelah filter diterapkan. Gunakan tombol unduh untuk menyimpan cuplikan "
        "hasil filter dalam format CSV. Data yang ditampilkan bukan seluruh "
        "hasil filter."
    )
    detail = run_query("query_sampel", where, params, 1000)
    detail_pd = detail.to_pandas()
    if detail_pd.empty:
        st.warning("Tidak ada data yang cocok dengan kombinasi filter terpilih.")
    else:
        st.dataframe(detail_pd, hide_index=True, use_container_width=True)
        st.download_button(
            "Unduh cuplikan data (CSV)",
            data=detail_pd.to_csv(index=False).encode("utf-8-sig"),
            file_name="nyc_yellow_taxi_filtered_sample.csv",
            mime="text/csv",
            use_container_width=True,
        )

    st.markdown("#### Congestion Relief Zone (CBD)")
    cbd = run_query("query_cbd_harian", where, params)
    if cbd.is_empty():
        st.info("Tidak ada data CBD untuk filter ini.")
    else:
        cbd_pd = cbd.to_pandas()
        cbd_pd["tanggal"] = pd.to_datetime(cbd_pd["tanggal"])
        cbd_fig = go.Figure()
        cbd_fig.add_scatter(
            x=cbd_pd["tanggal"],
            y=cbd_pd["persen_kena_cbd"],
            mode="lines+markers",
            name="Perjalanan dikenai CBD",
            line=dict(color=ACCENT, width=2.5),
        )
        cbd_fig.update_layout(
            title="Persentase perjalanan yang dikenai congestion pricing",
            xaxis_title="Tanggal",
            yaxis_title="Perjalanan dikenai CBD (%)",
        )
        st.plotly_chart(layout(cbd_fig, 350), use_container_width=True)
