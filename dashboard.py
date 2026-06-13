# ==========================================================
# DASHBOARD KUALITAS UDARA DKI JAKARTA
# Dinas Lingkungan Hidup Provinsi DKI Jakarta
# ==========================================================

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from streamlit_option_menu import option_menu

# ==========================================================
# PAGE CONFIG
# ==========================================================
st.set_page_config(
    page_title="Dashboard Kualitas Udara Jakarta",
    page_icon="🌿",
    layout="wide"
)

# ==========================================================
# CUSTOM CSS (Premium Dark Theme & Responsive Layout)
# ==========================================================
st.markdown("""
<style>
/* Background Utama Gelap */
.main {
    background-color: #121214;
    color: #E2E8F0;
}
.block-container {
    padding-top: 3rem;
    padding-bottom: 1.5rem;
    background-color: #121214;
}

/* Kustomisasi Dropdown & Multiselect agar Selaras dengan Tema Gelap */
div[data-baseweb="select"] {
    background-color: #1E222B !important;
    border-radius: 8px !important;
}

/* Kotak KPI Minimalis & Estetik */
.kpi-card {
    background: #1E222B;
    padding: 15px;
    border-radius: 12px;
    border-left: 5px solid #E74C3C; 
    box-shadow: 0px 4px 15px rgba(0,0,0,0.2);
    text-align: center;
    margin-bottom: 12px;
    border-top: 1px solid #2D3139;
    border-right: 1px solid #2D3139;
    border-bottom: 1px solid #2D3139;
}
.kpi-card h4 {
    color: #A0AEC0;
    font-size: 12px !important;
    margin: 0 0 6px 0 !important;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    font-weight: 600;
}
.kpi-card h2 {
    color: #64B5F6; 
    font-size: 22px !important;
    font-weight: 700;
    margin: 0 !important;
}

/* Kotak Catatan / Insight */
.insight-box {
    background: #1E222B;
    border-left: 6px solid #2E7D32; 
    padding: 18px;
    border-radius: 10px;
    margin-top: 20px;
    color: #E2E8F0;
    font-size: 14px;
    line-height: 1.6;
}

/* Judul Utama */
.big-title {
    color: #99D98C; 
    font-weight: 800;
    font-size: 28px;
    margin-bottom: 5px;
}
.sub-title {
    color: #64B5F6; 
    font-size: 14px;
    font-weight: 500;
    margin-bottom: 20px;
}

.stTable {
    color: #E2E8F0 !important;
}
</style>
""", unsafe_allow_html=True)

# ==========================================================
# LOAD DATA & METEOROLOGY INTEGRATION
# ==========================================================
@st.cache_data
def load_data():
    df = pd.read_csv("ISPU_Jakarta_Clean_Final.csv")
    df["tangal"] = pd.to_datetime(df["tanggal"]) 
    df["tahun"] = df["tangal"].dt.year
    df["bulan"] = df["tangal"].dt.month
    df["nama_bulan"] = df["tangal"].dt.strftime("%b")
    df["tipe_hari"] = np.where(df["tangal"].dt.dayofweek >= 5, "Weekend", "Weekday")
    
    # Injeksi Data Curah Hujan & Suhu BMKG secara otomatis berdasarkan nomor bulan
    weather_data = {
        "bulan": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
        "curah_hujan": [389.7, 304.5, 203.1, 142.5, 110.8, 96.2, 60.5, 53.2, 72.1, 121.4, 185.9, 215.3],
        "suhu_udara": [26.8, 26.9, 27.4, 27.9, 28.2, 27.9, 27.6, 27.8, 28.3, 28.4, 27.9, 27.2]
    }
    df_weather = pd.DataFrame(weather_data)
    
    # Gabungkan data utama dengan data meteorologi harian
    df = pd.merge(df, df_weather, on="bulan", how="left")
    return df

df = load_data()

# ==========================================================
# SIDEBAR NAVIGATION & FILTERS
# ==========================================================
with st.sidebar:
    st.markdown("### 🌿 Menu Navigasi")
    
    selected = option_menu(
        menu_title=None,
        options=[
            "Overview ISPU Jakarta",
            "Tren Temporal ISPU",
            "Komparasi Stasiun",
            "Parameter Kritis",
            "Pola Musiman",
            "Tentang ISPU Jkt"
        ],
        icons=["house", "graph-up", "bar-chart", "cloud", "calendar", "info-circle"],
        default_index=0,
        styles={
            "container": {"padding": "0px", "background-color": "#1E222B"},
            "icon": {"color": "#A0AEC0", "font-size": "15px"},
            "nav-link": {
                "font-size": "13px", 
                "text-align": "left", 
                "margin": "3px 0px", 
                "color": "#A0AEC0", 
                "font-weight": "500"
            },
            "nav-link-selected": {
                "background-color": "#234E32", 
                "color": "#99D98C", 
                "font-weight": "600"
            }
        }
    )
    
    st.markdown("---")
    st.markdown("### ⚙️ Kontrol & Filter")
    
    tahun_options = ["Semua Tahun"] + sorted([str(t) for t in df["tahun"].unique()])
    selected_tahun = st.selectbox("Pilih Tahun Evaluasi:", options=tahun_options, index=0)

    stasiun_options = ["Semua Stasiun"] + sorted(list(df["stasiun"].unique()))
    selected_stasiun = st.selectbox("Pilih Lokasi Pemantauan (Stasiun):", options=stasiun_options, index=0)

# Proses Penyaringan Data Global Berdasarkan Opsi Dropdown
df_filter = df.copy()
if selected_tahun != "Semua Tahun":
    df_filter = df_filter[df_filter["tahun"] == int(selected_tahun)]
if selected_stasiun != "Semua Stasiun":
    df_filter = df_filter[df_filter["stasiun"] == selected_stasiun]

# ==========================================================
# UTILITY FUNCTIONS & KOORDINAT MAPS
# ==========================================================
def kategori_ispu(nilai):
    if nilai <= 50: return "BAIK"
    elif nilai <= 100: return "SEDANG"
    elif nilai <= 199: return "TIDAK SEHAT"
    elif nilai <= 299: return "SANGAT TIDAK SEHAT"
    else: return "BERBAHAYA"

coords = {
    "DKI1 Bunderan HI": [-6.195, 106.823],
    "DKI2 Kelapa Gading": [-6.159, 106.905],
    "DKI3 Jagakarsa": [-6.334, 106.822],
    "DKI4 Lubang Buaya": [-6.290, 106.900],
    "DKI5 Kebon Jeruk": [-6.194, 106.764]
}

# ==========================================================
# MENU 1: OVERVIEW KUALITAS UDARA JAKARTA
# ==========================================================
if selected == "Overview ISPU Jakarta":
    st.markdown("<div class='big-title'>🌿 Overview ISPU Jakarta</div>", unsafe_allow_html=True)
    st.markdown("<div class='sub-title'>Status Komprehensif Higiene Atmosfer Lingkungan Hidup</div>", unsafe_allow_html=True)

    if df_filter.empty:
        st.warning("⚠️ Data kosong untuk kombinasi filter ini.")
    else:
        mean_ispu = round(df_filter["max"].mean(), 1)
        median_ispu = round(df_filter["max"].median(), 1)
        unhealthy_pct = round((df_filter["categori"].isin(["TIDAK SEHAT", "SANGAT TIDAK SEHAT", "BERBAHAYA"]).mean()) * 100, 1)
        dominant_pollutant = df_filter["critical"].mode()[0] if not df_filter["critical"].dropna().empty else "N/A"
        worst_station = df_filter.groupby("stasiun")["max"].mean().idxmax()
        df_unhealthy = df_filter[df_filter["categori"].isin(["TIDAK SEHAT", "SANGAT TIDAK SEHAT", "BERBAHAYA"])]
        unhealthy_station = df_unhealthy.groupby("stasiun").size().idxmax() if not df_unhealthy.empty else "N/A"

        row1_col1, row1_col2, row1_col3 = st.columns(3)
        with row1_col1: st.markdown(f'<div class="kpi-card"><h4>Rata-rata ISPU</h4><h2>{mean_ispu}</h2></div>', unsafe_allow_html=True)
        with row1_col2: st.markdown(f'<div class="kpi-card"><h4>Median ISPU</h4><h2>{median_ispu}</h2></div>', unsafe_allow_html=True)
        with row1_col3: st.markdown(f'<div class="kpi-card"><h4>Hari Tidak Sehat+</h4><h2>{unhealthy_pct}%</h2></div>', unsafe_allow_html=True)

        row2_col1, row2_col2, row2_col3 = st.columns(3)
        with row2_col1: st.markdown(f'<div class="kpi-card"><h4>Polutan Dominan</h4><h2>{dominant_pollutant}</h2></div>', unsafe_allow_html=True)
        with row2_col2: st.markdown(f'<div class="kpi-card"><h4>Stasiun Terburuk</h4><h2>{worst_station}</h2></div>', unsafe_allow_html=True)
        with row2_col3: st.markdown(f'<div class="kpi-card"><h4>Hari Polusi Terbanyak</h4><h2>{unhealthy_station}</h2></div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        spatial = df_filter.groupby("stasiun").agg(
            mean_ispu=("max", "mean"), max_ispu=("max", "max"),
            dominant=("critical", lambda x: x.mode()[0] if not x.dropna().empty else "N/A")
        ).reset_index()
        spatial["kategori"] = spatial["mean_ispu"].apply(kategori_ispu)
        spatial["lat"] = spatial["stasiun"].map(lambda x: coords.get(x, [-6.2088, 106.8456])[0])
        spatial["lon"] = spatial["stasiun"].map(lambda x: coords.get(x, [-6.2088, 106.8456])[1])

        st.markdown("##### 🗺️ Peta Distribusi Geografis Indeks ISPU")
        fig_map = px.scatter_mapbox(
            spatial, lat="lat", lon="lon", text="stasiun", color="mean_ispu", size="mean_ispu",
            color_continuous_scale=["#2ECC71", "#F1C40F", "#E67E22", "#E74C3C"], size_max=22, zoom=11,
            mapbox_style="carto-positron", hover_name="stasiun",
            hover_data={"kategori": True, "mean_ispu": ":.1f", "dominant": True, "lat": False, "lon": False}
        )
        fig_map.update_layout(margin={"r":0,"t":0,"l":0,"b":0}, height=450, template="plotly_dark")
        st.plotly_chart(fig_map, use_container_width=True)
        
        # --------------------------------------------------
        # TAMBAHAN: VISUALISASI PROPORSI KATEGORI (Tanpa Heatmap)
        # --------------------------------------------------
        st.markdown("---")
        st.markdown("##### 🍩 Proporsi Tingkat Kategori Keamanan")

        # Layout kolom: Menggunakan satu kolom penuh atau sesuai kebutuhan estetika dashboard Anda
        cat_counts = df_filter["categori"].value_counts().reset_index()
        cat_counts.columns = ["Kategori", "Count"]
        
        # Membuat Pie Chart (Donut Chart)
        fig_pie = px.pie(
            cat_counts, 
            values="Count", 
            names="Kategori", 
            hole=0.4,
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        
        # Update layout agar pas dengan tema dark
        fig_pie.update_layout(
            template="plotly_dark", 
            height=400, 
            showlegend=True, 
            margin=dict(l=20, r=20, t=30, b=20)
        )
        
        # Menampilkan chart
        st.plotly_chart(fig_pie, use_container_width=True)
        
      



# ==========================================================
# MENU 2: TREN TEMPORAL ISPU
# ==========================================================
elif selected == "Tren Temporal ISPU":
    st.markdown("<div class='big-title'>📈 Tren Temporal ISPU</div>", unsafe_allow_html=True)

    if df_filter.empty:
        st.warning("⚠️ Data Kosong.")
    else:
        granularity = st.selectbox("Granularitas Analisis:", ["Harian", "Bulanan", "Tahunan"])
        temp_df = df_filter.copy()
        if granularity == "Harian":
            trend = temp_df.groupby("tangal")["max"].mean().reset_index(); x_col = "tangal"
        elif granularity == "Bulanan":
            trend = temp_df.groupby(["tahun", "bulan", "nama_bulan"])["max"].mean().reset_index().sort_values(["tahun", "bulan"])
            trend["periode"] = trend["tahun"].astype(str) + "-" + trend["nama_bulan"]; x_col = "periode"
        else:
            trend = temp_df.groupby("tahun")["max"].mean().reset_index(); x_col = "tahun"

        fig_trend = go.Figure()
        fig_trend.add_trace(go.Scatter(x=trend[x_col], y=trend["max"], mode="lines", name="Rata-rata ISPU", line=dict(color='#64B5F6')))
        fig_trend.update_layout(title="Grafik Tren Perubahan ISPU", template="plotly_dark", height=320, plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_trend, use_container_width=True)

        st.markdown("---")
        st.markdown("### 📅 Analisis Strategis Weekday vs Weekend")
        temp_df["unhealthy"] = np.where(temp_df["categori"].isin(["TIDAK SEHAT", "SANGAT TIDAK SEHAT", "BERBAHAYA"]), 1, 0)
        summary = temp_df.groupby("tipe_hari").agg(mean_ispu=("max","mean"), median_ispu=("max","median"), unhealthy_pct=("unhealthy","mean")).reset_index()
        summary["unhealthy_pct"] *= 100

        col_m1, col_m2 = st.columns(2)
       
        with col_m1: st.metric("% Tidak Sehat Weekday", f"{summary.loc[summary['tipe_hari']=='Weekday','unhealthy_pct'].iloc[0]:.1f}%")
        with col_m2: st.metric("% Tidak Sehat Weekend", f"{summary.loc[summary['tipe_hari']=='Weekend','unhealthy_pct'].iloc[0]:.1f}%")

        risk_df = temp_df.groupby("tipe_hari")["unhealthy"].mean().reset_index()
        risk_df["unhealthy"] *= 100
        fig_risk = px.bar(risk_df, x="tipe_hari", y="unhealthy", color="tipe_hari", color_discrete_sequence=["#2E7D32", "#81C784"], text_auto=".1f")
        fig_risk.update_layout(height=380, title="Proporsi Hari Tidak Sehat (%)", template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_risk, use_container_width=True)

# ==========================================================
# MENU 3: KOMPARASI STASIUN
# ==========================================================
elif selected == "Komparasi Stasiun":
    st.markdown("<div class='big-title'>📊 Komparasi Antar Stasiun</div>", unsafe_allow_html=True)
    
    kategori_pilihan = ["BAIK", "SEDANG", "TIDAK SEHAT", "SANGAT TIDAK SEHAT", "BERBAHAYA"]
    selected_kategori = st.multiselect("Filter Kategori Kualitas Udara yang Dievaluasi:", options=kategori_pilihan, default=kategori_pilihan)
    
    df_comp = df_filter[df_filter["categori"].isin(selected_kategori)]
    
    if df_comp.empty:
        st.warning("⚠️ Data Kosong untuk kategori yang dipilih.")
    else:
        col_box, col_stack = st.columns(2)
        with col_box:
            st.markdown("##### 📦 Rentang Distribusi & Deteksi Nilai Ekstrem (Boxplot)")
            fig_box = px.box(df_comp, x="stasiun", y="max", color="stasiun")
            fig_box.update_layout(height=450, template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)", showlegend=False)
            st.plotly_chart(fig_box, use_container_width=True)
            
        with col_stack:
            st.markdown("##### 📊 Akumulasi Proporsi Kategori Udara (Stacked Bar)")
            stack_data = df_comp.groupby(["stasiun", "categori"]).size().reset_index(name="jumlah_hari")
            fig_stack = px.bar(
                stack_data, x="stasiun", y="jumlah_hari", color="categori",
                color_discrete_map={"BAIK": "#2ECC71", "SEDANG": "#3498DB", "TIDAK SEHAT": "#F1C40F", "SANGAT TIDAK SEHAT": "#E67E22", "BERBAHAYA": "#E74C3C"},
                labels={"jumlah_hari": "Jumlah Hari Pemantauan"}
            )
            fig_stack.update_layout(height=450, template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)", barmode="stack")
            st.plotly_chart(fig_stack, use_container_width=True)

# ==========================================================
# MENU 4: PARAMETER KRITIS
# ==========================================================
elif selected == "Parameter Kritis":
    st.markdown("<div class='big-title'>☁️ Parameter Kritis & Profil Kimia Pencemar</div>", unsafe_allow_html=True)
    
    if df_filter.empty:
        st.warning("⚠️ Data Kosong.")
    else:
        col_pie, col_heat = st.columns(2)
        with col_pie:
            st.markdown("##### 📊 Dominasi Unsur Kimia Polutan")
            critical_counts = df_filter["critical"].value_counts().reset_index(name="Hari")
            fig_pie = px.pie(critical_counts, values="Hari", names="critical", color_discrete_sequence=px.colors.qualitative.Safe)
            fig_pie.update_layout(height=350, template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_pie, use_container_width=True)
            
        with col_heat:
            st.markdown("##### 🔗 Matriks Korelasi Antar Parameter Zat")
            pollutants_list = ['pm10', 'pm25', 'so2', 'co', 'o3', 'no2']
            valid_pollutants = [p for p in pollutants_list if p in df_filter.columns]
            if len(valid_pollutants) > 1:
                corr_matrix = df_filter[valid_pollutants].corr().round(2)
                fig_heat = px.imshow(corr_matrix, text_auto=True, color_continuous_scale="Viridis")
                fig_heat.update_layout(height=350, template="plotly_dark")
                st.plotly_chart(fig_heat, use_container_width=True)

        st.markdown("---")
        col_siklus, col_radar = st.columns(2)
        with col_siklus:
            st.markdown("##### 📈 Siklus Fluktuasi Polutan Kritis per Bulan")
            siklus_data = df_filter.groupby(["bulan", "nama_bulan", "critical"]).size().reset_index(name="jumlah_hari")
            month_order = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
            siklus_data['nama_bulan'] = pd.Categorical(siklus_data['nama_bulan'], categories=month_order, ordered=True)
            siklus_data = siklus_data.sort_values("bulan")
            fig_siklus = px.line(siklus_data, x="nama_bulan", y="jumlah_hari", color="critical", markers=True)
            fig_siklus.update_layout(height=420, template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_siklus, use_container_width=True)
            
        with col_radar:
            st.markdown("##### 🕸️ Profil Karakteristik Spesifik Kandungan Polutan Lintasan Radar per Stasiun")
            if len(valid_pollutants) > 0:
                radar_df = df_filter.groupby("stasiun")[valid_pollutants].mean().reset_index()
                fig_radar = go.Figure()
                for idx, row in radar_df.iterrows():
                    r_values = [row[p] for p in valid_pollutants] + [row[valid_pollutants[0]]]
                    theta_labels = [p.upper() for p in valid_pollutants] + [valid_pollutants[0].upper()]
                    fig_radar.add_trace(go.Scatterpolar(r=r_values, theta=theta_labels, fill='toself', name=row["stasiun"]))
                fig_radar.update_layout(polar=dict(radialaxis=dict(visible=True, gridcolor="#4A4A4A"), angularaxis=dict(gridcolor="#4A4A4A")), height=420, template="plotly_dark")
                st.plotly_chart(fig_radar, use_container_width=True)

# ==========================================================
# MENU 5: POLA MUSIMAN (HEATMAP & COMPARISON ONLY)
# ==========================================================
elif selected == "Pola Musiman":
    st.markdown("<div class='big-title'>📅 Pola Musiman & Dampak Meteorologi Kota</div>", unsafe_allow_html=True)
    st.markdown("<div class='sub-title'>Analisis intensitas polusi bulanan historis dan hubungannya dengan curah hujan jangka panjang</div>", unsafe_allow_html=True)
    
    # Mempertahankan filter stasiun agar analisis spesifik lokasi tetap akurat
    df_seasonal = df.copy()
    if selected_stasiun != "Semua Stasiun":
        df_seasonal = df_seasonal[df_seasonal["stasiun"] == selected_stasiun]
        
    if df_seasonal.empty:
        st.warning("⚠️ Data Kosong untuk kombinasi filter ini.")
    else:
        # Menampilkan catatan metodologi jangka panjang demi validitas data cuaca
        if selected_tahun != "Semua Tahun":
            st.info(f"ℹ️ **Catatan Metodologi:** Untuk menu ini, data dikunci menggunakan agregasi jangka panjang (2010–2023) agar sebanding dengan data **Normal Klimatologi BMKG** dan memperlihatkan pola musiman yang valid.")

        # --- 1. HEATMAP INTENSITAS POLUSI UDARA (DI ATAS) ---
        st.markdown("##### 🌡️ Matriks Intensitas Polusi: Rata-Rata ISPU per Bulan dan Tahun (2010-2023)")
        
        # Membuat urutan bulan yang benar (Januari - Desember)
        month_order = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        
        # Agregasi data untuk heatmap
        heatmap_data = df_seasonal.groupby(["tahun", "nama_bulan"])["max"].mean().reset_index()
        heatmap_pivot = heatmap_data.pivot(index="tahun", columns="nama_bulan", values="max")
        heatmap_pivot = heatmap_pivot.reindex(columns=month_order)
        
        # Visualisasi Heatmap
        fig_heat = px.imshow(
            heatmap_pivot,
            labels=dict(x="Bulan", y="Tahun", color="Rata-Rata ISPU"),
            x=month_order,
            y=heatmap_pivot.index,
            color_continuous_scale="YlOrRd", 
            text_auto=".0f"
        )
        fig_heat.update_layout(
            height=480,
            template="plotly_dark",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(title="Bulan Sektoral"),
            yaxis=dict(title="Tahun Pemantauan", dtick=1)
        )
        st.plotly_chart(fig_heat, use_container_width=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("---")
        
        # --- 2. PERBANDINGAN CURAH HUJAN DENGAN ISPU (DI BAWAH) ---
        st.markdown("##### 🌦️ Efek Pembilasan Atmosfer: Tren Distribusi ISPU vs Volume Curah Hujan Bulanan")
        
        # Agregasi bulanan makro kumulatif
        monthly_agg = df_seasonal.groupby(["bulan", "nama_bulan"]).agg(
            mean_ispu=("max", "mean"),
            rain_mm=("curah_hujan", "first")
        ).reset_index().sort_values("bulan")
        
        fig_dual = make_subplots(specs=[[{"secondary_y": True}]])
        
        # Bar chart untuk Curah Hujan (Sumbu Y Kiri)
        fig_dual.add_trace(
            go.Bar(
                x=monthly_agg["nama_bulan"], y=monthly_agg["rain_mm"],
                name="Rata-Rata Curah Hujan BMKG (mm)", marker_color="rgba(79, 162, 227, 0.4)",
                hovertemplate="%{y:.1f} mm"
            ),
            secondary_y=False
        )
        # Line chart untuk Rata-rata ISPU Kumulatif (Sumbu Y Kanan)
        fig_dual.add_trace(
            go.Scatter(
                x=monthly_agg["nama_bulan"], y=monthly_agg["mean_ispu"],
                name="Rata-Rata ISPU Jangka Panjang", mode="lines+markers",
                line=dict(color="#E74C3C", width=3), marker=dict(size=8),
                hovertemplate="ISPU: %{y:.1f}"
            ),
            secondary_y=True
        )
        
        fig_dual.update_layout(
            height=400, template="plotly_dark", plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            xaxis=dict(title="Siklus Bulan (Januari - Desember)")
        )
        fig_dual.update_yaxes(title_text="Volume Curah Hujan Normal (mm)", secondary_y=False, gridcolor="#2D3139")
        fig_dual.update_yaxes(title_text="Baseline Indeks Standar Pencemar Udara (ISPU)", secondary_y=True)
        st.plotly_chart(fig_dual, use_container_width=True)
        
        # --- TAMBAHAN DISCLAIMER KETERBATASAN DATA ---
        st.markdown("""
        <div style="background-color: #1E222B; padding: 12px; border-radius: 6px; border: 1px solid #2D3139; margin-top: -10px;">
            <p style="color: #A0AEC0; font-size: 13px; margin: 0; font-style: italic;">
                ⚠️ <b>Disclaimer Keterbatasan Data:</b> Visualisasi komparasi hubungan meteorologi di atas disajikan dengan keterbatasan bahwa nilai yang ditampilkan hanya didasarkan pada perhitungan <b>rata-rata tahunan</b> dan <b>rata-rata kumulatif ISPU dari rentang waktu tahun 2010 sampai dengan 2023</b>. Grafik ini ditujukan sebagai analisis tren makro jangka panjang dan tidak mencerminkan fluktuasi anomali cuaca ekstrem secara real-time dari hari ke hari.
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        # --- KOTAK INSIGHT YANG DISESUAIKAN ---
        st.markdown("""
        <div class="insight-box">
        <b>💡 Narasi Analisis Pola Musiman & Kepadatan Polusi:</b><br><br>
        1. <b>Konsistensi Siklus Tahunan (Heatmap Atas):</b> Visualisasi matriks intensitas (heatmap) memperlihatkan secara jelas bahwa dari tahun ke tahun (2010–2023), penumpukan polusi udara ekstrem di Jakarta selalu terulang pada pola bulan yang sama, yakni menebal pada bulan <b>Juni hingga September</b> (ditandai dengan blok warna oranye tua hingga merah pekat).<br>
        2. <b>Sebab-Akibat Faktor Meteorologi (Grafik Bawah):</b> Pola konsisten pada heatmap tersebut terjawab melalui grafik komparasi di bawahnya. Penurunan drastis polusi pada bulan Desember–Februari terjadi bersamaan dengan puncak tingginya curah hujan kota (<i>Rain-Washing Effect</i>). Sebaliknya, ketiadaan hujan di pertengahan tahun memicu polutan terperangkap di atmosfer dan menaikkan angka ISPU ke level tertinggi.
        </div>
        """, unsafe_allow_html=True)

# ==========================================================
# MENU 6: TENTANG ISPU JKT (EDUKASI PARADIGMA POLUTAN)
# ==========================================================
elif selected == "Tentang ISPU Jkt":
    st.markdown("<div class='big-title'>ℹ️ Tentang Kategori & Parameter ISPU</div>", unsafe_allow_html=True)
    st.markdown("<div class='sub-title'>Informasi Edukasi Acuan Regulasi Peraturan MenLHK No. 14 Tahun 2020</div>", unsafe_allow_html=True)
    
    st.markdown("""
    ### 📊 Batasan Nilai Kategori Indeks Standar Pencemar Udara (ISPU)
    Berikut adalah klasifikasi resmi nilai parameter ISPU beserta dampaknya terhadap kesehatan lingkungan:
    
    * **0 - 50 (Baik):** Kualitas udara yang tidak memberikan efek negatif terhadap kesehatan manusia, hewan, atau vegetasi tanaman.
    * **51 - 100 (Sedang):** Kualitas udara yang tidak berpengaruh langsung pada kesehatan manusia, namun mulai berdampak pada tumbuhan yang sensitif terhadap polusi.
    * **101 - 199 (Tidak Sehat):** Kualitas udara yang merugikan bagi kelompok populasi sensitif (penderita asma, anak-anak, lansia) serta berpotensi memicu gangguan sistem pernapasan umum.
    * **200 - 299 (Sangat Tidak Sehat):** Kualitas udara dengan tingkat risiko tinggi yang memicu penurunan performa fisik serta kerentanan kesehatan masif pada sebagian besar populasi.
    * **300+ (Berbahaya):** Tingkat polusi kritis ekstrem yang membahayakan kesehatan populasi secara global dan membutuhkan penanganan/evakuasi darurat.
    
    ---
    
    ### ☁️ Mengenal Parameter Zat Kimia Pencemar Utama
    1.  **PM10 & PM2.5 (Particulate Matter):** Partikel padat halus berukuran mikro. PM2.5 merupakan zat paling kritis karena mampu menembus jaringan terdalam paru-paru hingga ke pembuluh darah darah.
    2.  **O3 (Ozon Permukaan):** Terbentuk sekunder akibat reaksi fotokimia gas hidrokarbon dan radiasi sinar matahari. Dominan meningkat tajam pada iklim panas kering.
    3.  **CO (Karbon Monoksida):** Gas tidak berbau sisa pembakaran mesin kendaraan bermotor yang tidak sempurna.
    4.  **SO2 & NO2 (Sulfur & Nitrogen Dioksida):** Indikator polutan sekunder yang bersumber kuat dari aktivitas cerobong industri kilang minyak, pabrik, dan emisi transportasi massal.
    """)
