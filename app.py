import json
import os
from datetime import datetime
import pandas as pd
import streamlit as st

# ==========================================
# KONFIGURASI HALAMAN & DATA AWAL
# ==========================================
st.set_page_config(
    page_title="EcoPoin St. John | Bank Sampah Sekolah",
    page_icon="♻️",
    layout="wide",
)

FILE_DATA = "data.json"

TARIF_SAMPAH = {
    "Botol Plastik (PET)": {"poin_per_kg": 500, "co2_faktor": 1.5},
    "Kertas & Kardus": {"poin_per_kg": 300, "co2_faktor": 0.9},
    "Kaleng Aluminium": {"poin_per_kg": 800, "co2_faktor": 2.5},
    "Elektronik Kecil (E-Waste)": {"poin_per_kg": 1200, "co2_faktor": 3.2},
}

KATALOG_REWARD = {
    "Voucher Kantin Rp 5.000": 1500,
    "Tumbler Eksklusif St. John": 3500,
    "Totebag Kanvas Eco-School": 2500,
    "Poin Keaktifan Ekskul (+5)": 2000,
}

DATA_AWAL_DEFAULT = [
    {"id": 101, "tanggal": "2026-11-28", "nama": "Aurelia Tan", "kelas": "XI-A", "jenis": "Botol Plastik (PET)", "berat_kg": 3.5, "poin": 2187, "co2_kg": 5.25, "bonus": True},
    {"id": 102, "tanggal": "2026-11-28", "nama": "Rafael Pratama", "kelas": "X-B", "jenis": "Kertas & Kardus", "berat_kg": 4.0, "poin": 1500, "co2_kg": 3.6, "bonus": True},
    {"id": 103, "tanggal": "2026-11-29", "nama": "Clarissa Wijaya", "kelas": "XII-IPA1", "jenis": "Kaleng Aluminium", "berat_kg": 2.0, "poin": 1600, "co2_kg": 5.0, "bonus": False},
    {"id": 104, "tanggal": "2026-11-29", "nama": "Nathaniel Lim", "kelas": "XI-B", "jenis": "Elektronik Kecil (E-Waste)", "berat_kg": 1.5, "poin": 1800, "co2_kg": 4.8, "bonus": False},
    {"id": 105, "tanggal": "2026-11-30", "nama": "Aurelia Tan", "kelas": "XI-A", "jenis": "Kertas & Kardus", "berat_kg": 2.5, "poin": 750, "co2_kg": 2.25, "bonus": False},
    {"id": 106, "tanggal": "2026-12-01", "nama": "Darren Setiawan", "kelas": "X-A", "jenis": "Botol Plastik (PET)", "berat_kg": 1.8, "poin": 900, "co2_kg": 2.7, "bonus": False},
    {"id": 107, "tanggal": "2026-12-01", "nama": "Felicia Gunawan", "kelas": "XII-IPS1", "jenis": "Kaleng Aluminium", "berat_kg": 3.2, "poin": 3200, "co2_kg": 8.0, "bonus": True},
    {"id": 108, "tanggal": "2026-12-02", "nama": "Bryan Kusuma", "kelas": "XI-A", "jenis": "Botol Plastik (PET)", "berat_kg": 5.0, "poin": 3125, "co2_kg": 7.5, "bonus": True},
    {"id": 109, "tanggal": "2026-12-02", "nama": "Jessica Halim", "kelas": "X-C", "jenis": "Kertas & Kardus", "berat_kg": 6.0, "poin": 2250, "co2_kg": 5.4, "bonus": True},
    {"id": 110, "tanggal": "2026-12-03", "nama": "Rafael Pratama", "kelas": "X-B", "jenis": "Kaleng Aluminium", "berat_kg": 1.2, "poin": 960, "co2_kg": 3.0, "bonus": False},
]


# ==========================================
# FUNGSI LOGIKA PROGRAM (CRUD, VALIDASI, DLL)
# ==========================================
def muat_data():
    """Membaca data dari data.json, atau menggunakan 10 data awal default."""
    if os.path.exists(FILE_DATA):
        try:
            with open(FILE_DATA, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return [dict(item) for item in DATA_AWAL_DEFAULT]


def simpan_data(data):
    """Menyimpan list transaksi secara permanen ke data.json."""
    try:
        with open(FILE_DATA, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
    except Exception:
        pass


def validasi_setoran(nama_siswa, kelas, berat_kg):
    """Memvalidasi input form agar tidak kosong atau bernilai negatif/nol."""
    if not nama_siswa or not nama_siswa.strip():
        return False, "Nama siswa tidak boleh kosong!"
    if not kelas or not kelas.strip():
        return False, "Kelas harus diisi (contoh: XI-A)!"
    if berat_kg <= 0:
        return False, "Berat sampah harus lebih dari 0 kg!"
    if berat_kg > 100:
        return False, "Berat maksimal per transaksi adalah 100 kg!"
    return True, "Valid"


def hitung_poin_dan_co2(jenis_sampah, berat_kg):
    """
    Logika Utama 1:
    - Menghitung poin dasar berdasarkan jenis sampah.
    - Bonus Multiplier: Setoran >= 3 kg mendapat bonus poin +25% (1.25x).
    - Menghitung estimasi emisi karbon (CO2) yang berhasil dicegah.
    """
    info = TARIF_SAMPAH.get(jenis_sampah, {"poin_per_kg": 200, "co2_faktor": 1.0})
    poin_dasar = info["poin_per_kg"] * berat_kg
    bonus_aktif = berat_kg >= 3.0
    total_poin = int(poin_dasar * 1.25) if bonus_aktif else int(poin_dasar)
    co2_hemat = round(info["co2_faktor"] * berat_kg, 2)
    return total_poin, co2_hemat, bonus_aktif


def tambah_transaksi(data, nama_siswa, kelas, jenis_sampah, berat_kg):
    """Menambahkan record setoran baru ke dalam list data."""
    poin, co2, bonus = hitung_poin_dan_co2(jenis_sampah, berat_kg)
    id_baru = max([item["id"] for item in data], default=100) + 1
    transaksi_baru = {
        "id": id_baru,
        "tanggal": datetime.now().strftime("%Y-%m-%d"),
        "nama": nama_siswa.strip().title(),
        "kelas": kelas.strip().upper(),
        "jenis": jenis_sampah,
        "berat_kg": round(float(berat_kg), 2),
        "poin": poin,
        "co2_kg": co2,
        "bonus": bonus,
    }
    data.append(transaksi_baru)
    simpan_data(data)
    return transaksi_baru


def filter_dan_urutkan_data(data, kata_kunci="", filter_jenis="Semua", urutkan="Terbaru"):
    """Mencari (case-insensitive), memfilter kategori, dan mengurutkan data."""
    hasil = data

    if kata_kunci.strip():
        kw = kata_kunci.strip().lower()
        hasil = [
            d for d in hasil
            if kw in d["nama"].lower() or kw in d["kelas"].lower()
        ]

    if filter_jenis != "Semua":
        hasil = [d for d in hasil if d["jenis"] == filter_jenis]

    if urutkan == "Poin Tertinggi":
        hasil = sorted(hasil, key=lambda x: x["poin"], reverse=True)
    elif urutkan == "Berat Terbesar":
        hasil = sorted(hasil, key=lambda x: x["berat_kg"], reverse=True)
    else:
        hasil = sorted(hasil, key=lambda x: x["id"], reverse=True)

    return hasil


def update_transaksi(data, id_transaksi, nama_baru, kelas_baru, jenis_baru, berat_baru):
    """Mengubah data transaksi berdasarkan ID dan menghitung ulang poinnya."""
    for item in data:
        if item["id"] == id_transaksi:
            poin, co2, bonus = hitung_poin_dan_co2(jenis_baru, berat_baru)
            item["nama"] = nama_baru.strip().title()
            item["kelas"] = kelas_baru.strip().upper()
            item["jenis"] = jenis_baru
            item["berat_kg"] = round(float(berat_baru), 2)
            item["poin"] = poin
            item["co2_kg"] = co2
            item["bonus"] = bonus
            simpan_data(data)
            return True
    return False


def hapus_transaksi(data, id_transaksi):
    """Menghapus data transaksi berdasarkan ID."""
    data_baru = [item for item in data if item["id"] != id_transaksi]
    if len(data_baru) < len(data):
        simpan_data(data_baru)
        return data_baru, True
    return data, False


def simulasi_redeem_siswa(data, nama_siswa):
    """
    Logika Utama 2:
    Menghitung total poin terkumpul milik seorang siswa dan mengecek
    reward apa saja yang bisa ditukarkan.
    """
    total_poin = sum(
        d["poin"] for d in data if d["nama"].lower() == nama_siswa.strip().lower()
    )
    daftar_status = []
    for nama_reward, harga_poin in KATALOG_REWARD.items():
        cukup = total_poin >= harga_poin
        kurang = max(0, harga_poin - total_poin)
        daftar_status.append({
            "Reward": nama_reward,
            "Poin Dibutuhkan": harga_poin,
            "Status": "✅ Bisa Ditukar" if cukup else f"❌ Kurang {kurang} poin",
        })
    return total_poin, daftar_status


# ==========================================
# ANTARMUKA PENGGUNA (STREAMLIT UI)
# ==========================================
if "transaksi" not in st.session_state:
    st.session_state["transaksi"] = muat_data()

st.title("♻️ EcoPoin St. John — Bank Sampah Digital Sekolah")
st.info(
    "**Rumusan Masalah:** Aplikasi ini dibuat untuk **pengurus OSIS & siswa SMAS St. John** "
    "yang mengalami masalah **pencatatan setoran sampah daur ulang manual dan perhitungan poin "
    "reward yang kurang transparan**."
)

tab1, tab2, tab3 = st.tabs([
    "📥 Input Setoran & Tukar Reward",
    "📋 Kelola Data Setoran (CRUD)",
    "📊 Dashboard Dampak & Grafik",
])

# TAB 1: INPUT SETORAN & SIMULASI REWARD
with tab1:
    col_form, col_redeem = st.columns([1.1, 1])

    with col_form:
        st.subheader("Catat Setoran Sampah Baru")
        st.caption("💡 Tip: Setor minimal **3.0 kg** dalam 1x transaksi untuk dapat **Bonus Poin +25%**!")

        with st.form("form_setoran", clear_on_submit=True):
            nama_input = st.text_input("Nama Lengkap Siswa", placeholder="Contoh: Kevin Wijaya")
            kelas_input = st.text_input("Kelas", placeholder="Contoh: XI-A")
            jenis_input = st.selectbox("Jenis Sampah Daur Ulang", list(TARIF_SAMPAH.keys()))
            berat_input = st.number_input("Berat Sampah (kg)", min_value=0.0, step=0.1, format="%.2f")

            submit_btn = st.form_submit_button("Simpan Setoran", type="primary")

            if submit_btn:
                valid, pesan = validasi_setoran(nama_input, kelas_input, berat_input)
                if not valid:
                    st.error(pesan)
                else:
                    hasil = tambah_transaksi(
                        st.session_state["transaksi"],
                        nama_input,
                        kelas_input,
                        jenis_input,
                        berat_input,
                    )
                    pesan_bonus = " 🎉 (Termasuk Bonus +25%!)" if hasil["bonus"] else ""
                    st.success(
                        f"Berhasil mencatat setoran **{hasil['nama']}** (+{hasil['poin']} Poin | "
                        f"Hemat {hasil['co2_kg']} kg CO₂){pesan_bonus}"
                    )

    with col_redeem:
        st.subheader("🎁 Simulasi Cek Poin & Tukar Reward")
        daftar_nama = sorted(list({d["nama"] for d in st.session_state["transaksi"]}))

        if daftar_nama:
            pilih_siswa = st.selectbox("Pilih Nama Siswa", daftar_nama)
            saldo_poin, status_reward = simulasi_redeem_siswa(
                st.session_state["transaksi"], pilih_siswa
            )
            st.metric(label=f"Total EcoPoin Milik {pilih_siswa}", value=f"{saldo_poin:,} Poin")
            st.dataframe(pd.DataFrame(status_reward), use_container_width=True, hide_index=True)
        else:
            st.warning("Belum ada data siswa yang menyetor sampah.")

# TAB 2: KELOLA DATA (CRUD + CARI/FILTER)
with tab2:
    st.subheader("Daftar Riwayat Setoran Sampah")

    c1, c2, c3 = st.columns([2, 1.5, 1.5])
    with c1:
        keyword = st.text_input("🔍 Cari Nama Siswa atau Kelas", placeholder="Ketik nama atau kelas...")
    with c2:
        kategori_filter = st.selectbox(
            "Filter Jenis Sampah", ["Semua"] + list(TARIF_SAMPAH.keys())
        )
    with c3:
        urutan = st.selectbox("Urutkan Berdasarkan", ["Terbaru", "Poin Tertinggi", "Berat Terbesar"])

    data_terfilter = filter_dan_urutkan_data(
        st.session_state["transaksi"], keyword, kategori_filter, urutan
    )

    if not data_terfilter:
        st.warning("Data tidak ditemukan dengan kata kunci/filter tersebut.")
    else:
        df_tampil = pd.DataFrame(data_terfilter)
        st.dataframe(df_tampil, use_container_width=True, hide_index=True)

        csv_data = df_tampil.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Unduh Laporan Setoran (.CSV)",
            data=csv_data,
            file_name="laporan_ecopoin_stjohn.csv",
            mime="text/csv",
        )

    st.divider()

    col_edit, col_hapus = st.columns(2)

    with col_edit:
        st.subheader("✏️ Edit Data Transaksi")
        if st.session_state["transaksi"]:
            opsi_id = {
                f"ID #{d['id']} - {d['nama']} ({d['jenis']}, {d['berat_kg']} kg)": d
                for d in st.session_state["transaksi"]
            }
            pilihan_edit = st.selectbox("Pilih Transaksi untuk Diedit", list(opsi_id.keys()))
            item_terpilih = opsi_id[pilihan_edit]

            with st.form("form_edit"):
                edit_nama = st.text_input("Nama Siswa", value=item_terpilih["nama"])
                edit_kelas = st.text_input("Kelas", value=item_terpilih["kelas"])
                daftar_jenis = list(TARIF_SAMPAH.keys())
                idx_jenis = daftar_jenis.index(item_terpilih["jenis"])
                edit_jenis = st.selectbox("Jenis Sampah", daftar_jenis, index=idx_jenis)
                edit_berat = st.number_input(
                    "Berat (kg)", min_value=0.0, value=float(item_terpilih["berat_kg"]), step=0.1
                )

                if st.form_submit_button("Simpan Perubahan"):
                    valid, pesan = validasi_setoran(edit_nama, edit_kelas, edit_berat)
                    if not valid:
                        st.error(pesan)
                    else:
                        update_transaksi(
                            st.session_state["transaksi"],
                            item_terpilih["id"],
                            edit_nama,
                            edit_kelas,
                            edit_jenis,
                            edit_berat,
                        )
                        st.success("Data berhasil diperbarui!")
                        st.rerun()

    with col_hapus:
        st.subheader("🗑️ Hapus Data Transaksi")
        if st.session_state["transaksi"]:
            opsi_hapus = {
                f"ID #{d['id']} - {d['nama']} ({d['poin']} Poin)": d["id"]
                for d in st.session_state["transaksi"]
            }
            pilihan_hapus = st.selectbox("Pilih Transaksi untuk Dihapus", list(opsi_hapus.keys()))
            if st.button("Hapus Transaksi Ini", type="secondary"):
                id_hapus = opsi_hapus[pilihan_hapus]
                data_baru, sukses = hapus_transaksi(st.session_state["transaksi"], id_hapus)
                if sukses:
                    st.session_state["transaksi"] = data_baru
                    st.success(f"Transaksi ID #{id_hapus} berhasil dihapus.")
                    st.rerun()

# TAB 3: DASHBOARD VISUALISASI & GRAFIK
with tab3:
    st.subheader("📈 Ringkasan Dampak Lingkungan SMAS St. John")

    data_semua = st.session_state["transaksi"]
    if not data_semua:
        st.warning("Belum ada data untuk ditampilkan di dashboard.")
    else:
        df_all = pd.DataFrame(data_semua)

        m1, m2, m3 = st.columns(3)
        m1.metric("Total Sampah Terkumpul", f"{df_all['berat_kg'].sum():.2f} kg")
        m2.metric("Total Emisi CO₂ Dicegah", f"{df_all['co2_kg'].sum():.2f} kg CO₂")
        m3.metric("Total EcoPoin Beredar", f"{df_all['poin'].sum():,} Poin")

        st.divider()

        g1, g2 = st.columns(2)
        with g1:
            st.markdown("**1. Total Berat Sampah per Kategori (kg)**")
            grafik_kategori = df_all.groupby("jenis")["berat_kg"].sum()
            st.bar_chart(grafik_kategori, color="#2E8B57")

        with g2:
            st.markdown("**2. Top Kelas Penyumbang EcoPoin Terbanyak**")
            grafik_kelas = df_all.groupby("kelas")["poin"].sum()
            st.bar_chart(grafik_kelas, color="#1E90FF")
