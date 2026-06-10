import streamlit as st
import pandas as pd
import numpy as np

# ==========================================
# 1. KONFIGURASI HALAMAN & STYLE (FRONT-END)
# ==========================================
st.set_page_config(
    page_title="Dashboard Udara Bersih India",
    page_icon="🍃",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS untuk mempercantik UI (Professional & Clean Look)
st.markdown("""
    <style>
        html, body, [class*="css"] {
            font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
        }

        .kpi-card {
            background-color: #f8f9fa;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.05);
            text-align: center;
            margin-bottom: 15px;
        }

        .kpi-title {
            font-size: 14px;
            color: #6c757d;
            text-transform: uppercase;
            font-weight: bold;
        }

        .kpi-value {
            font-size: 28px;
            font-weight: bold;
            margin: 5px 0;
        }

        .alert-banner {
            padding: 15px;
            border-radius: 8px;
            color: white;
            font-weight: bold;
            text-align: center;
            font-size: 20px;
            margin-bottom: 25px;
        }
    </style>
""", unsafe_allow_html=True)

# ==========================================
# 2. MEMUAT & MENYIAPKAN DATA
# ==========================================
@st.cache_data
def load_data():
    df = pd.read_csv("cleaned_air_quality_india.csv")
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    df['year'] = df['date'].dt.year
    df['month_name'] = df['date'].dt.strftime('%B')
    
    df['no2'] = pd.to_numeric(df['no2'], errors='coerce')
    df['so2'] = pd.to_numeric(df['so2'], errors='coerce')
    if 'rspm' in df.columns:
        df['rspm'] = pd.to_numeric(df['rspm'], errors='coerce')
        
    if 'type' in df.columns:
        df['type'] = df['type'].replace({'Riruo': 'Residential, Rural And Other Areas'})
    return df

try:
    df_clean = load_data()
except FileNotFoundError:
    st.error("File 'cleaned_air_quality_india.csv' tidak ditemukan. Pastikan file berada di direktori yang sama.")
    st.stop()

# ==========================================
# 3. SIDEBAR / FILTER DENGAN FITUR RESET
# ==========================================
st.sidebar.header("🔍 Filter Wilayah & Waktu")

# Inisialisasi session state untuk tombol reset jika belum ada
if 'reset_active' not in st.session_state:
    st.session_state.reset_active = False

# Tombol Reset Data
if st.sidebar.button("🔄 Reset Filter (Semua Kota & Tahun)", use_container_width=True):
    st.session_state.reset_active = True
    st.rerun()

# Filter Negara Bagian (State) - Tetap wajib dipilih sebagai jangkar data wilayah
available_states = sorted(df_clean['state'].dropna().unique())
selected_state = st.sidebar.selectbox("Pilih Negara Bagian (State):", available_states)
filtered_by_state = df_clean[df_clean['state'] == selected_state]

# Logika Filter Kota dan Tahun berdasarkan status tombol reset
if st.session_state.reset_active:
    st.sidebar.caption("💡 *Mode Reset Aktif: Menampilkan seluruh kota & tahun.*")
    # Jika tombol filter lain diubah di sidebar, matikan mode reset otomatis
    if st.sidebar.checkbox("Aktifkan kembali filter spesifik"):
        st.session_state.reset_active = False
        st.rerun()
        
    # Menyiapkan data agregat gabungan
    df_display = filtered_by_state
    location_label = "Seluruh Kota"
    year_label = "Seluruh Tahun Pengamatan"
else:
    available_locations = sorted(filtered_by_state['location'].dropna().unique())
    selected_location = st.sidebar.selectbox("Pilih Kota/Lokasi (Location):", available_locations)

    available_years = sorted(df_clean['year'].dropna().unique().astype(int))
    selected_year = st.sidebar.selectbox("Pilih Tahun Analisis:", available_years)

    # Pemotongan data berdasarkan filter spesifik pengguna
    df_display = filtered_by_state[
        (filtered_by_state['location'] == selected_location) & 
        (filtered_by_state['year'] == selected_year)
    ]
    location_label = selected_location
    year_label = f"Tahun {selected_year}"

# ==========================================
# 4. LOGIKA INDEKS KUALITAS UDARA (AQI)
# ==========================================
avg_no2 = df_display['no2'].mean()
avg_so2 = df_display['so2'].mean()
avg_rspm = df_display['rspm'].mean() if 'rspm' in df_display.columns else np.nan

status = "BAIK"
color_hex = "#28a745"
rekomendasi = "Udara segar! Sangat aman untuk beraktivitas di luar ruangan dan berolahraga."

max_severity = 0
for val, limit_sedang, limit_buruk in [(avg_no2, 40, 80), (avg_rspm, 60, 100)]:
    if not np.isnan(val):
        if val > limit_buruk:
            max_severity = max(max_severity, 2)
        elif val > limit_sedang:
            max_severity = max(max_severity, 1)

if max_severity == 2:
    status = "BURUK / BERBAHAYA"
    color_hex = "#dc3545"
    rekomendasi = "🚨 PERINGATAN: Kualitas udara rata-rata tidak sehat. Gunakan masker jika keluar rumah, dan kurangi aktivitas fisik berat."
elif max_severity == 1:
    status = "SEDANG / SIAGA"
    color_hex = "#ffc107"
    rekomendasi = "⚠️ CUKUP AMAN: Udara lapis sedang secara umum. Kelompok sensitif sebaiknya membatasi aktivitas luar ruangan yang terlalu lama."

# ==========================================
# 5. HEADER DASHBOARD
# ==========================================
st.title("🍃 Apakah Udara di Sekitarmu Aman?")
st.subheader(f"Analisis Kualitas Udara di {selected_state} ({location_label} — {year_label})")
st.write("Dashboard interaktif untuk memantau kebersihan udara masyarakat India.")

st.markdown(f"""
    <div class="alert-banner" style="background-color: {color_hex}; color: {'#000000' if status=='SEDANG / SIAGA' else '#ffffff'};">
        STATUS UDARA RATA-RATA: {status}
    </div>
""", unsafe_allow_html=True)
st.info(rekomendasi)

# ==========================================
# 6. LAYOUT UTAMA: KPI CARDS
# ==========================================
col1, col2, col3 = st.columns(3)

with col1:
    val_text = f"{avg_no2:.1f} µg/m³" if not np.isnan(avg_no2) else "Tidak Ada Data"
    st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">Kadar Gas NO₂ (Polusi Kendaraan)</div>
            <div class="kpi-value" style="color: {'#dc3545' if avg_no2 > 80 else '#ffc107' if avg_no2 > 40 else '#28a745'}">{val_text}</div>
            <p style="font-size: 12px; color: #6c757d;">Ambang Aman: &lt; 40 µg/m³</p>
        </div>
    """, unsafe_allow_html=True)

with col2:
    val_text = f"{avg_so2:.1f} µg/m³" if not np.isnan(avg_so2) else "Tidak Ada Data"
    st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">Kadar Gas SO₂ (Polusi Industri)</div>
            <div class="kpi-value" style="color: {'#dc3545' if avg_so2 > 80 else '#ffc107' if avg_so2 > 40 else '#28a745'}">{val_text}</div>
            <p style="font-size: 12px; color: #6c757d;">Ambang Aman: &lt; 40 µg/m³</p>
        </div>
    """, unsafe_allow_html=True)

with col3:
    val_text = f"{avg_rspm:.1f} µg/m³" if not np.isnan(avg_rspm) else "Tidak Ada Data"
    st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">Kadar Debu / RSPM (PM10)</div>
            <div class="kpi-value" style="color: {'#dc3545' if avg_rspm > 100 else '#ffc107' if avg_rspm > 60 else '#28a745'}">{val_text}</div>
            <p style="font-size: 12px; color: #6c757d;">Ambang Aman: &lt; 60 µg/m³</p>
        </div>
    """, unsafe_allow_html=True)

# ==========================================
# 7. LAYOUT GRAFIK: TREN BULANAN & TREN TAHUNAN
# ==========================================
st.write("---")
col_trend1, col_trend2 = st.columns(2)

with col_trend1:
    st.subheader("📈 Tren Kualitas Udara Bulanan")
    if not df_display.empty:
        monthly_trend = df_display.groupby('month_name')[['no2', 'so2']].mean()
        month_order = ['January', 'February', 'March', 'April', 'May', 'June', 
                       'July', 'August', 'September', 'October', 'November', 'December']
        existing_months = [m for m in month_order if m in monthly_trend.index]
        monthly_trend = monthly_trend.reindex(existing_months).dropna(how='all')
        
        if not monthly_trend.empty:
            st.line_chart(monthly_trend)
            st.caption(f"Grafik fluktuasi siklus bulanan rata-rata di wilayah terpilih.")
        else:
            st.info("Data bulanan tidak mencukupi.")
    else:
        st.warning("Tidak ada data bulanan yang tersedia.")

with col_trend2:
    st.subheader("📅 Tren Perkembangan Kualitas Udara Tahunan")
    # Jika mode reset aktif, langsung ambil tren tahunan seluruh negara bagian, jika tidak, batasi per kota
    df_history_source = filtered_by_state if st.session_state.reset_active else df_clean[df_clean['location'] == selected_location]
    
    if not df_history_source.empty:
        yearly_trend = df_history_source.groupby('year')[['no2', 'so2']].mean().dropna(how='all')
        if not yearly_trend.empty:
            st.line_chart(yearly_trend)
            st.caption("Perkembangan histori emisi polutan jangka panjang tahunan.")
        else:
            st.info("Data histori tahunan tidak mencukupi.")
    else:
        st.warning("Histori tahunan tidak tersedia.")

# ==========================================
# 8. PERBANDINGAN ANTAR KOTA & TIPE WILAYAH
# ==========================================
st.write("---")
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("🏙️ Perbandingan Kualitas Udara Antar Kota")
    
    # Menyesuaikan filter pembanding berdasarkan mode reset
    df_compare_source = filtered_by_state if st.session_state.reset_active else filtered_by_state[filtered_by_state['year'] == selected_year]
    
    if not df_compare_source.empty:
        city_comparison = df_compare_source.groupby('location')[['no2', 'so2']].mean().dropna(how='all')
        if not city_comparison.empty:
            st.bar_chart(city_comparison)
            st.caption(f"Grafik komparatif polusi kumulatif antar kota di {selected_state}.")
        else:
            st.write("Data polusi antar kota tidak tersedia.")
    else:
        st.write("Tidak ada data pembanding kota yang ditemukan.")

with col_right:
    st.subheader("🏢 Tingkat Polusi Berdasarkan Tipe Wilayah")
    state_clean_type = filtered_by_state.dropna(subset=['type'])
    type_comparison = state_clean_type.groupby('type')[['no2', 'so2']].mean().dropna(how='all')
    
    if not type_comparison.empty:
        st.bar_chart(type_comparison)
        st.caption("Daerah Industri cenderung memiliki kadar polusi lebih tinggi daripada perumahan.")
    else:
        st.write("Data tipe wilayah tidak tersedia.")

# Footer Branding
st.write("---")
st.markdown("<p style='text-align: center; color: #6c757d; font-size: 12px;'>Dibuat untuk Edukasi Kesadaran Polusi Udara Umum © 2026</p>", unsafe_allow_html=True)
