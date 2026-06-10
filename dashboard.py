import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# ==============================================================================
# 1. KONFIGURASI HALAMAN & TEMA (PROFESIONAL STYLE)
# ==============================================================================
st.set_page_config(
    page_title="India Air Quality Dashboard",
    page_icon="💨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS untuk mempercantik UI & kecocokan warna publik
st.markdown("""
<style>

.main-title{
    font-size:38px;
    font-weight:700;
    color:white;
    margin-bottom:5px;
}

.sub-title{
    font-size:18px;
    color:#CBD5E1;
    margin-bottom:25px;
}

.metric-box{
    background-color:#FFFFFF;
    padding:20px;
    border-radius:12px;
    border:1px solid #E2E8F0;
    text-align:center;
    box-shadow:0 2px 8px rgba(0,0,0,0.08);
}

.metric-val{
    font-size:28px;
    font-weight:bold;
    margin:8px 0;
}

</style>
""", unsafe_allow_html=True)

# ==============================================================================
# 2. LOAD DATA & CACHING (Agar Dashboard Cepat Saat Di-load Publik)
# ==============================================================================
@st.cache_data
def load_and_clean_data():
    # Load dataset
    df = pd.read_csv('cleaned_air_quality_india.csv', low_memory=False)
    
    # Parsing Tanggal dan Ekstraksi Waktu
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    df['year'] = df['date'].dt.year
    df['month'] = df['date'].dt.month
    
    # Menghapus baris yang tidak memiliki informasi tanggal krusial
    df = df.dropna(subset=['date', 'year', 'month'])
    
    # Memastikan stn_code dibaca sebagai string agar tidak corrupt di BI
    df['stn_code'] = df['stn_code'].astype(str)
    
    # Menghapus spasi bawaan teks pada kolom kategorikal
    df['state'] = df['state'].str.strip()
    df['location'] = df['location'].str.strip()
    
    return df

try:
    df_raw = load_and_clean_data()
except FileNotFoundError:
    st.error("❌ File 'cleaned_air_quality_india.csv' tidak ditemukan. Pastikan file berada di folder yang sama dengan skrip ini.")
    st.stop()


# ==============================================================================
# 3. SIDEBAR - FILTER & KONTROL (STRATEGI DEFAULT TO LATEST YEAR)
# ==============================================================================
st.sidebar.header("🔍 Filter Pencarian Data")

# Filter Tahun - Default di-set ke tahun terbaru yang tersedia (2015)
available_years = sorted(df_raw['year'].unique().astype(int), reverse=True)
default_year_index = available_years.index(2015) if 2015 in available_years else 0

selected_year = st.sidebar.selectbox(
    "1. Pilih Tahun Analisis",
    options=available_years,
    index=default_year_index
)

# Filter Data Berdasarkan Tahun Terpilih Terlebih Dahulu
df_year = df_raw[df_raw['year'] == selected_year]

# Filter Negara Bagian (State) - Default Semua (Nasional)
available_states = ["Semua India (Nasional)"] + sorted(df_year['state'].dropna().unique())
selected_state = st.sidebar.selectbox(
    "2. Pilih Negara Bagian (State)",
    options=available_states
)

# Filter Kota (Location) - Dinamis menyesuaikan State yang dipilih
if selected_state == "Semua India (Nasional)":
    df_filtered = df_year.copy()
    available_cities = ["Semua Kota"]
else:
    df_filtered = df_year[df_year['state'] == selected_state]
    available_cities = ["Semua Kota"] + sorted(df_filtered['location'].dropna().unique())

selected_city = st.sidebar.selectbox(
    "3. Pilih Kota/Lokasi",
    options=available_cities
)

if selected_city != "Semua Kota":
    df_filtered = df_filtered[df_filtered['location'] == selected_city]


# ==============================================================================
# 4. BAGIAN HEADER UTAMA DASHBOARD
# ==============================================================================
context_title = f"{selected_city} - {selected_state}" if selected_city != "Semua Kota" else selected_state
st.markdown(
    f"<div class='main-title'>💨 Pemantau Kualitas Udara India ({context_title})</div>",
    unsafe_allow_html=True
)



# ==============================================================================
# 5. RINGKASAN METRIK (EXECUTIVE SUMMARY CARD) & REKOMENDASI KESEHATAN
# ==============================================================================
# Menghitung rata-rata nasional/wilayah untuk polutan utama
avg_rspm = df_filtered['rspm'].mean()
avg_no2 = df_filtered['no2'].mean()
avg_so2 = df_filtered['so2'].mean()

# ==============================================================================
# RINGKASAN KUALITAS UDARA DINAMIS
# ==============================================================================

if pd.isna(avg_rspm):
    ringkasan = "Data kualitas udara tidak tersedia untuk filter yang dipilih."

elif avg_rspm <= 60:
    ringkasan = f"""
    Kualitas udara pada wilayah {context_title} tahun {selected_year}
    tergolong baik dengan rata-rata konsentrasi partikel (RSPM)
    sebesar {avg_rspm:.1f} µg/m³, masih berada di bawah batas aman
    nasional India sebesar 60 µg/m³.
    """

elif avg_rspm <= 100:
    ringkasan = f"""
    Kualitas udara pada wilayah {context_title} tahun {selected_year}
    tergolong sedang. Konsentrasi partikel (RSPM) mencapai
    {avg_rspm:.1f} µg/m³ sehingga kelompok sensitif seperti anak-anak,
    lansia, dan penderita gangguan pernapasan perlu membatasi aktivitas
    luar ruangan dalam durasi yang panjang.
    """

else:
    ringkasan = f"""
    Kualitas udara pada wilayah {context_title} tahun {selected_year}
    tergolong buruk dengan rata-rata konsentrasi partikel (RSPM)
    sebesar {avg_rspm:.1f} µg/m³ yang telah melampaui batas aman nasional.
    Kondisi ini berpotensi meningkatkan risiko gangguan kesehatan
    pernapasan dan kardiovaskular.
    """

# Logika Kategori Kualitas Udara Sederhana untuk Masyarakat Berdasarkan Batas Aman RSPM/PM10 (Standar CPCB: 60 ug/m3)
if pd.isna(avg_rspm):
    status_udara = "Data Tidak Tersedia"
    warna_status = "#64748B"
    rekomendasi = "Informasi polutan partikel untuk wilayah dan rentang waktu ini belum tercatat."
elif avg_rspm <= 60:
    status_udara = "BAIK / AMAN"
    warna_status = "#2ECC71" # Hijau
    rekomendasi = "🟢 Sangat baik untuk beraktivitas di luar ruangan. Jaga kesehatan paru-paru Anda!"
elif avg_rspm <= 100:
    status_udara = "SEDANG (MODERATE)"
    warna_status = "#F1C40F" # Kuning
    rekomendasi = "🟡 Kualitas udara cukup aman, namun bagi kelompok sensitif (anak-anak/lansia) sebaiknya batasi aktivitas fisik berat yang terlalu lama di luar ruangan."
else:
    status_udara = "BERPOLUSI / BURUK"
    warna_status = "#E74C3C" # Merah
    rekomendasi = "🔴 Kurangi aktivitas luar ruangan jika tidak mendesak. Gunakan masker standar (N95) untuk melindungi diri dari partikel debu halus."


# Box Informasi Rekomendasi Kesehatan
st.info(f"💡 **Panduan Aktivitas Masyarakat:** {rekomendasi}")
st.write("---")

# ==============================================================================
# EXECUTIVE KPI DASHBOARD
# ==============================================================================

st.subheader("📌 Ringkasan Eksekutif")

city_pollution = (
    df_raw.groupby('location')['rspm']
    .mean()
    .dropna()
)

year_pollution = (
    df_raw.groupby('year')['rspm']
    .mean()
    .dropna()
)

worst_city = city_pollution.idxmax()
worst_city_value = city_pollution.max()

cleanest_city = city_pollution.idxmin()
cleanest_city_value = city_pollution.min()

worst_year = int(year_pollution.idxmax())
worst_year_value = year_pollution.max()

kpi1, kpi2, kpi3 = st.columns(3)

with kpi1:
    st.metric(
        "🏭 Kota Paling Berpolusi",
        worst_city,
        f"{worst_city_value:.1f} µg/m³"
    )

with kpi2:
    st.metric(
        "🌿 Kota Paling Bersih",
        cleanest_city,
        f"{cleanest_city_value:.1f} µg/m³"
    )

with kpi3:
    st.metric(
        "🚨 Tahun Terburuk",
        str(worst_year),
        f"{worst_year_value:.1f} µg/m³"
    )

st.info(f"""
### 📋 Ringkasan Analisis

**{context_title}** pada tahun **{selected_year}** memiliki:

- Rata-rata RSPM : **{avg_rspm:.1f} µg/m³**
- Rata-rata NO₂ : **{avg_no2:.1f} µg/m³**
- Rata-rata SO₂ : **{avg_so2:.1f} µg/m³**


""")

st.write("---")


# ==============================================================================
# 6. ROW VISUALISASI UTAMA (LEADERBOARD & PROPORSIONAL ZAT)
# ==============================================================================
col_left, col_right = st.columns([1.2, 1])

with col_left:
    st.subheader("📊 Peringkat Wilayah Berdasarkan Tingkat Polusi")
    
    # Logika Leaderboard dinamis (Jika skala nasional -> urutkan State, jika skala state -> urutkan Kota)
    if selected_state == "Semua India (Nasional)":
        group_col = 'state'
        chart_title = f"Top 5 Negara Bagian (State) Paling Berpolusi Tahun {selected_year}"
        y_label = "State / Negara Bagian"
    else:
        group_col = 'location'
        chart_title = f"Peringkat Kota Paling Berpolusi di {selected_state} (Tahun {selected_year})"
        y_label = "Kota / Lokasi"
        
    top_data = df_filtered.groupby(group_col)['rspm'].mean().sort_values(ascending=False).head(5).reset_index()
    
    if not top_data.empty and top_data['rspm'].sum() > 0:
        fig_leaderboard = px.bar(
            top_data,
            x='rspm',
            y=group_col,
            orientation='h',
            labels={'rspm': 'Konsentrasi RSPM (µg/m³)', group_col: y_label},
            color='rspm',
            color_continuous_scale='Reds'
        )
        fig_leaderboard.update_layout(
            title=chart_title,
            yaxis={'categoryorder': 'total ascending'},
            coloraxis_showscale=False,
            height=400,
            margin=dict(l=20, r=20, t=85, b=20)
        )
        st.plotly_chart(fig_leaderboard, use_container_width=True)
    else:
        st.warning("Data geografi tidak mencukupi untuk membuat peringkat pada filter saat ini.")

with col_right:
    st.subheader("🧪 Proporsi Zat Penyusun Polusi Udara")

    # Menghitung total kontribusi zat kimia untuk pie chart edukasi
    pollutants_sum = df_filtered[['rspm', 'no2', 'so2']].mean()

    if pollutants_sum.sum() > 0 and not pollutants_sum.isna().all():

        df_prop = pd.DataFrame({
            'Polutan': [
                'RSPM (Partikel Debu)',
                'NO2 (Gas Kendaraan)',
                'SO2 (Gas Industri)'
            ],
            'Nilai': [
                pollutants_sum['rspm'],
                pollutants_sum['no2'],
                pollutants_sum['so2']
            ]
        }).dropna()

        # Donut Chart
        fig_pie = px.pie(
            df_prop,
            values='Nilai',
            names='Polutan',
            hole=0.35,
            color='Polutan',
            color_discrete_map={
                'RSPM (Partikel Debu)': '#E74C3C',
                'NO2 (Gas Kendaraan)': '#E67E22',
                'SO2 (Gas Industri)': '#F1C40F'
            }
        )

        fig_pie.update_layout(
            title="Kontribusi Komponen Polutan di Udara Terpilih",
            height=500,
            margin=dict(
                l=20,
                r=20,
                t=80,
                b=100
            ),
            legend=dict(
                orientation="h",
                yanchor="top",
                y=-0.15,
                xanchor="center",
                x=0.5
            )
        )

        fig_pie.update_traces(
            textposition='inside',
            textinfo='percent+label'
        )

        st.plotly_chart(
            fig_pie,
            use_container_width=True,
            config={"displayModeBar": False}
        )

    else:
        st.warning(
            "Data partikel zat kimia tidak lengkap pada filter ini."
        )
# ==============================================================================
# 7. ROW VISUALISASI TREN HISTORIS
# ==============================================================================

st.write("---")
st.subheader("🏭 Top 10 Kota Paling Berpolusi di India")

top_city = (
    df_raw.groupby('location')['rspm']
    .mean()
    .sort_values(ascending=False)
    .head(10)
    .reset_index()
)

fig_top_city = px.bar(
    top_city,
    x='rspm',
    y='location',
    orientation='h',
    color='rspm',
    color_continuous_scale='Reds',
    labels={
        'rspm':'RSPM (µg/m³)',
        'location':'Kota'
    }
)

fig_top_city.update_layout(
    height=500,
    yaxis={'categoryorder':'total ascending'},
    title='Top 10 Kota Dengan Tingkat Polusi Tertinggi'
)

st.plotly_chart(
    fig_top_city,
    use_container_width=True,
    config={'displayModeBar':False}
)

st.subheader("🌿 Top 10 Kota Dengan Udara Terbersih")

clean_city = (
    df_raw.groupby('location')['rspm']
    .mean()
    .sort_values(ascending=True)
    .head(10)
    .reset_index()
)

fig_clean = px.bar(
    clean_city,
    x='rspm',
    y='location',
    orientation='h',
    color='rspm',
    color_continuous_scale='Greens',
    labels={
        'rspm':'RSPM (µg/m³)',
        'location':'Kota'
    }
)

fig_clean.update_layout(
    height=500,
    yaxis={'categoryorder':'total descending'},
    title='Top 10 Kota Dengan Udara Terbersih'
)

st.plotly_chart(
    fig_clean,
    use_container_width=True,
    config={'displayModeBar':False}
)

st.write("---")
st.subheader("📈 Tren Polusi Udara India Per Tahun")

yearly_trend = (
    df_raw.groupby('year')['rspm']
    .mean()
    .reset_index()
)

fig_year = px.line(
    yearly_trend,
    x='year',
    y='rspm',
    markers=True,
    labels={
        'year':'Tahun',
        'rspm':'RSPM (µg/m³)'
    }
)

fig_year.update_layout(
    height=450,
    title='Perubahan Rata-rata Polusi Udara India dari Tahun ke Tahun'
)

st.plotly_chart(
    fig_year,
    use_container_width=True,
    config={'displayModeBar':False}
)

st.warning(
    f"🚨 Tahun dengan rata-rata polusi tertinggi adalah "
    f"{worst_year} dengan konsentrasi RSPM "
    f"{worst_year_value:.1f} µg/m³"
)

# ==============================================================================
# 8. ROW VISUALISASI TREN HISTORIS (TIME SERIES) & MUSIMAN
# ==============================================================================
st.write("---")
st.subheader("📆 Kapan Polusi Terparah Biasanya Terjadi? (Tren Bulanan)")

# Agregasi rata-rata bulanan
monthly_trend = df_filtered.groupby('month')[['rspm', 'no2', 'so2']].mean().reset_index()

# Map nomor bulan menjadi nama bulan lokal agar mudah dibaca masyarakat
month_names = {1:'Januari', 2:'Februari', 3:'Maret', 4:'April', 5:'Mei', 6:'Juni', 
               7:'Juli', 8:'Agustus', 9:'September', 10:'Oktober', 11:'November', 12:'Desember'}
monthly_trend['Nama Bulan'] = monthly_trend['month'].map(month_names)

if not monthly_trend.empty:
    fig_trend = go.Figure()
    
    # Tambahkan garis tren RSPM
    fig_trend.add_trace(go.Scatter(
        x=monthly_trend['Nama Bulan'], y=monthly_trend['rspm'],
        mode='lines+markers', name='RSPM (Partikel Debu Halus)',
        line=dict(color='#E74C3C', width=3)
    ))
    
    # Tambahkan garis tren NO2
    fig_trend.add_trace(go.Scatter(
        x=monthly_trend['Nama Bulan'], y=monthly_trend['no2'],
        mode='lines+markers', name='NO2 (Polusi Asap Kendaraan)',
        line=dict(color='#E67E22', width=2)
    ))
    
    # Tambahkan garis tren SO2
    fig_trend.add_trace(go.Scatter(
        x=monthly_trend['Nama Bulan'], y=monthly_trend['so2'],
        mode='lines+markers', name='SO2 (Asap Pabrik/Industri)',
        line=dict(color='#F1C40F', width=2)
    ))
    
    # Beri highlight berupa blok warna transparan pada musim polusi kritis (Oktober - Desember) di India
    fig_trend.add_vrect(
        x0="Oktober", x1="Desember", 
        fillcolor="red", opacity=0.08, line_width=0,
        annotation_text="⚠️ Periode Polusi Kritis (Musim Dingin)", 
        annotation_position="top left"
    )

    fig_trend.update_layout(
        title=f"Grafik Fluktuasi Polutan Udara Bulanan di Wilayah Terpilih (Tahun {selected_year})",
        xaxis_title="Bulan",
        yaxis_title="Konsentrasi Zat (µg/m³)",
        height=550,
        hovermode="x unified",
        margin=dict(l=60, r=40, t=70, b=120),
        legend=dict(orientation="h", yanchor="top", y=-0.18, xanchor="center", x=0.5)
    )
    
    
    st.plotly_chart(fig_trend, use_container_width=True)
else:
    st.warning("Data waktu tidak memadai untuk menghasilkan grafik tren bulanan.")

# Footer Dashboard Edukatif Publik
st.markdown("---")
st.markdown("<p style='text-align: center; color: #94A3B8; font-size: 12px;'>India Air Quality BI Dashboard | Dikembangkan untuk meningkatkan kesadaran publik terhadap bahaya pencemaran udara.</p>", unsafe_allow_html=True)