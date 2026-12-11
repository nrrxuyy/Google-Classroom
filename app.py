import streamlit as st
import pymysql
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import random
import string

# ==================== KONFIGURASI HALAMAN ====================
st.set_page_config(
    page_title="Classroom – Prototype db_classroom Kelompok 4",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==================== KONFIGURASI DATABASE MYSQL ====================
DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "",
    "database": "db_classroom",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
    "autocommit": True,
}

# ==================== CUSTOM CSS (PASTEL + DOT GRID + TOMBOL KELUAR) ====================
st.markdown("""
<style>
.stApp {
    background-color: #f3f6fb;
    background-image:
        radial-gradient(at 8% 12%, rgba(26,115,232,.11) 0px, transparent 42%),
        radial-gradient(at 92% 18%, rgba(24,128,56,.10) 0px, transparent 40%),
        radial-gradient(at 82% 88%, rgba(251,188,4,.10) 0px, transparent 44%),
        radial-gradient(at 15% 85%, rgba(147,52,230,.07) 0px, transparent 40%),
        radial-gradient(rgba(60,64,67,.085) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 100% 100%, 100% 100%, 24px 24px;
    background-attachment: fixed;
}
.cls-card {
    background: rgba(255,255,255,0.96);
    border: 1px solid #dadce0;
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 2px 8px rgba(60,64,67,0.08);
    margin-bottom: 14px;
}
.cls-banner {
    padding: 18px 20px;
    color: #fff;
}
.cls-banner h3 {
    margin: 0 0 4px 0;
    color: #fff !important;
    font-size: 20px;
}
.cls-banner p {
    margin: 0;
    color: rgba(255,255,255,0.92);
    font-size: 13px;
}
.cls-body {
    padding: 14px 20px;
    color: #5f6368;
    font-size: 13px;
}
.login-box {
    background: rgba(255,255,255,0.95);
    border: 1px solid #dadce0;
    border-top: 5px solid #1a73e8;
    border-radius: 14px;
    padding: 26px 24px;
    box-shadow: 0 12px 32px rgba(26,115,232,0.10);
}
div[data-testid="stMetric"] {
    background: rgba(255,255,255,0.96);
    border: 1px solid #dadce0;
    border-radius: 10px;
    padding: 12px 16px;
    box-shadow: 0 2px 6px rgba(60,64,67,0.05);
}
/* Variasi Tombol Keluar di Sidebar */
section[data-testid="stSidebar"] button[kind="secondary"] {
    border-radius: 999px !important;
    border: 1px solid #f6c2be !important;
    background: linear-gradient(135deg, #fff5f5 0%, #fde8e8 100%) !important;
    color: #c5221f !important;
    font-weight: 600 !important;
}
section[data-testid="stSidebar"] button[kind="secondary"]:hover {
    background: linear-gradient(135deg, #d93025 0%, #b31412 100%) !important;
    color: #ffffff !important;
    border-color: #b31412 !important;
}
</style>
""", unsafe_allow_html=True)

THEMES = [
    ("linear-gradient(135deg,#1967d2 0%,#1a73e8 60%,#4285f4 100%)", "#1967d2"),
    ("linear-gradient(135deg,#137333 0%,#1e8e3e 60%,#34a853 100%)", "#137333"),
    ("linear-gradient(135deg,#007b83 0%,#0097a7 60%,#26c6da 100%)", "#007b83"),
    ("linear-gradient(135deg,#b06000 0%,#d96b00 60%,#f29900 100%)", "#b06000"),
    ("linear-gradient(135deg,#7627bb 0%,#9334e6 60%,#af5cf7 100%)", "#7627bb"),
]

PERIODE_LIST = [
    ("Agustus 2026", 8),
    ("September 2026", 9),
    ("Oktober 2026", 10),
    ("November 2026", 11),
    ("Desember 2026", 12),
]

# ==================== FUNGSI DATABASE ====================
def get_conn():
    return pymysql.connect(**DB_CONFIG)

def load_all_data():
    tables = [
        "pengguna", "guru", "pelajar", "wali_pelajar",
        "hubungan_wali_pelajar", "kelas", "keanggotaan_kelas",
        "materi", "tugas", "pengumpulan", "penilaian",
        "diskusi", "komentar", "laporan_perkembangan"
    ]
    data = {}
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            for t in tables:
                cur.execute(f"SELECT * FROM `{t}`")
                data[t] = cur.fetchall()
    finally:
        conn.close()
    return data

def exec_sql(query, params=()):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.lastrowid
    finally:
        conn.close()

# ==================== HELPER DATA ====================
def theme_of(kid):
    return THEMES[(max(1, int(kid)) - 1) % len(THEMES)]

def fmt_dt(val):
    if not val:
        return "-"
    return str(val)[:16]

def get_user(D, uid):
    return next((u for u in D["pengguna"] if u["id_pengguna"] == uid), {"nama": "-", "email": "-", "peran": ""})

def guru_user(D, gid):
    g = next((x for x in D["guru"] if x["id_guru"] == gid), None)
    return get_user(D, g["id_pengguna"]) if g else {"nama": "-", "email": "-"}

def pelajar_user(D, pid):
    p = next((x for x in D["pelajar"] if x["id_pelajar"] == pid), None)
    return get_user(D, p["id_pengguna"]) if p else {"nama": "-", "email": "-"}

def wali_user(D, wid):
    w = next((x for x in D["wali_pelajar"] if x["id_wali_pelajar"] == wid), None)
    return get_user(D, w["id_pengguna"]) if w else {"nama": "-", "email": "-"}

def members_of(D, kid, include_all=False):
    return [m for m in D["keanggotaan_kelas"] if m["id_kelas"] == kid and (include_all or m["status"] == "aktif")]

def get_pg(D, tid, pid):
    return next((x for x in D["pengumpulan"] if x["id_tugas"] == tid and x["id_pelajar"] == pid), None)

def get_pn(D, pg):
    if not pg:
        return None
    return next((x for x in D["penilaian"] if x["id_pengumpulan"] == pg["id_pengumpulan"]), None)

def is_late(pg, t):
    if not pg or not pg.get("waktu_kumpul") or not t.get("tenggat"):
        return False
    return str(pg["waktu_kumpul"]) > str(t["tenggat"])

def status_text(D, t, pid):
    pg = get_pg(D, t["id_tugas"], pid)
    pn = get_pn(D, pg)
    if not pg or pg["status"] != "Submitted":
        return "Belum dikerjakan"
    lbl = "Terlambat · " if is_late(pg, t) else ""
    return lbl + (f"Nilai {pn['nilai']}" if pn else "Menunggu nilai")

def my_classes(D, role, uid):
    if role == "guru":
        return [k for k in D["kelas"] if k["id_guru"] == uid]
    if role == "pelajar":
        kids = {m["id_kelas"] for m in D["keanggotaan_kelas"] if m["id_pelajar"] == uid and m["status"] == "aktif"}
        return [k for k in D["kelas"] if k["id_kelas"] in kids]
    return []

# ==================== SESSION STATE ====================
if "auth" not in st.session_state:
    st.session_state.auth = False
    st.session_state.role = "guru"
    st.session_state.uid = None
    st.session_state.page = "home"
    st.session_state.kid = None

# ==================== LOAD DATA ====================
try:
    D = load_all_data()
except Exception as e:
    st.error("Tidak dapat terhubung ke Database MySQL (`db_classroom`).")
    st.info(
        "Pastikan **MySQL** di XAMPP Control Panel sedang berjalan (hijau) "
        "dan database `db_classroom` sudah ada di phpMyAdmin."
    )
    st.code(str(e))
    if st.button("Coba Hubungkan Ulang"):
        st.rerun()
    st.stop()

# ==================== HALAMAN LOGIN ====================
if not st.session_state.auth:
    _, col, _ = st.columns([1, 1.3, 1])
    with col:
        st.markdown('<div class="login-box">', unsafe_allow_html=True)
        st.markdown("<h2 style='text-align:center;margin-top:0'>🎓 Masuk ke Classroom</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align:center;color:#5f6368'>Pilih peran dan akun Anda untuk melanjutkan</p>", unsafe_allow_html=True)

        role_map = {"Guru": "guru", "Pelajar": "pelajar", "Wali": "wali"}
        chosen_label = st.radio("Peran", list(role_map.keys()), horizontal=True, label_visibility="collapsed")
        chosen_role = role_map[chosen_label]

        if chosen_role == "guru":
            opts = [(g["id_guru"], guru_user(D, g["id_guru"])) for g in D["guru"]]
        elif chosen_role == "pelajar":
            opts = [(p["id_pelajar"], pelajar_user(D, p["id_pelajar"])) for p in D["pelajar"]]
        else:
            opts = [(w["id_wali_pelajar"], wali_user(D, w["id_wali_pelajar"])) for w in D["wali_pelajar"]]

        for oid, uinfo in opts:
            if st.button(f"{uinfo['nama']}  ({uinfo['email']})", key=f"login_{chosen_role}_{oid}", use_container_width=True):
                st.session_state.auth = True
                st.session_state.role = chosen_role
                st.session_state.uid = oid
                st.session_state.page = "home"
                st.session_state.kid = None
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)
    st.stop()

# ==================== SIDEBAR ====================
role = st.session_state.role
uid = st.session_state.uid
me = guru_user(D, uid) if role == "guru" else pelajar_user(D, uid) if role == "pelajar" else wali_user(D, uid)
ks = my_classes(D, role, uid)

with st.sidebar:
    st.markdown("### 🎓 Classroom")
    st.caption(f"**{me['nama']}** · {role.capitalize()}")
    st.divider()

    if st.button("🏠 Beranda Kelas" if role != "wali" else "🏠 Pemantauan Anak", use_container_width=True):
        st.session_state.page = "home"
        st.session_state.kid = None
        st.rerun()

    if role != "wali":
        lbl_todo = "📋 Perlu Dinilai" if role == "guru" else "📋 Daftar Tugas"
        if st.button(lbl_todo, use_container_width=True):
            st.session_state.page = "todo"
            st.session_state.kid = None
            st.rerun()

        st.divider()
        st.caption("MENGAJAR" if role == "guru" else "TERDAFTAR")
        for k in ks:
            if st.button(f"📘 {k['nama_kelas']}", key=f"nav_k_{k['id_kelas']}", use_container_width=True):
                st.session_state.page = "kelas"
                st.session_state.kid = k["id_kelas"]
                st.rerun()

    st.divider()
    if st.button("🚪 Keluar", type="secondary", use_container_width=True):
        st.session_state.auth = False
        st.session_state.uid = None
        st.session_state.kid = None
        st.rerun()

# ==================== HALAMAN WALI ====================
if role == "wali":
    st.title("Pemantauan Perkembangan Pelajar")
    w_row = next((x for x in D["wali_pelajar"] if x["id_wali_pelajar"] == uid), {"no_telepon": "-"})
    st.caption(f"{me['nama']} · {w_row['no_telepon']} · Akses hanya-lihat")

    anak_ids = [h["id_pelajar"] for h in D["hubungan_wali_pelajar"] if h["id_wali_pelajar"] == uid]
    for pid in anak_ids:
        pu = pelajar_user(D, pid)
        st.subheader(f"👤 {pu['nama']} ({pu['email']})")

        kelas_anak = [m["id_kelas"] for m in D["keanggotaan_kelas"] if m["id_pelajar"] == pid and m["status"] == "aktif"]
        tugas_anak = [t for t in D["tugas"] if t["id_kelas"] in kelas_anak]
        nilai_list = []
        belum = tunggu = dinilai = 0
        rows_tbl = []
        for t in tugas_anak:
            k_obj = next((k for k in D["kelas"] if k["id_kelas"] == t["id_kelas"]), None)
            pg = get_pg(D, t["id_tugas"], pid)
            pn = get_pn(D, pg)
            if not pg or pg["status"] != "Submitted":
                belum += 1
            elif pn:
                dinilai += 1
                nilai_list.append(float(pn["nilai"]))
            else:
                tunggu += 1
            rows_tbl.append({
                "Kelas": k_obj["nama_kelas"] if k_obj else "-",
                "Tugas": t["judul"],
                "Tenggat": fmt_dt(t["tenggat"]),
                "Status": status_text(D, t, pid),
                "Umpan Balik": pn["umpan_balik"] if pn else "-"
            })

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Tugas", len(tugas_anak))
        c2.metric("Rata-rata Nilai", f"{sum(nilai_list)/len(nilai_list):.1f}" if nilai_list else "-")
        c3.metric("Sudah Dinilai", dinilai)
        c4.metric("Belum Dikerjakan", belum)

        lp = [l for l in D["laporan_perkembangan"] if l["id_pelajar"] == pid]
        col1, col2 = st.columns(2)
        with col1:
            if lp:
                df_lp = pd.DataFrame(lp)
                fig = px.line(df_lp, x="periode", y="rekap_nilai", markers=True, title="Tren Nilai Bulanan")
                fig.update_yaxes(range=[0, 105])
                st.plotly_chart(fig, use_container_width=True)
        with col2:
            graded_rows = [{"Tugas": t["judul"], "Nilai": float(get_pn(D, get_pg(D, t["id_tugas"], pid))["nilai"])}
                           for t in tugas_anak if get_pn(D, get_pg(D, t["id_tugas"], pid))]
            if graded_rows:
                df_g = pd.DataFrame(graded_rows)
                fig2 = px.bar(df_g, x="Tugas", y="Nilai", title="Nilai per Tugas (KKM 75)", text="Nilai")
                fig2.add_hline(y=75, line_dash="dash", line_color="orange", annotation_text="KKM 75")
                fig2.update_yaxes(range=[0, 105])
                st.plotly_chart(fig2, use_container_width=True)

        st.dataframe(pd.DataFrame(rows_tbl), use_container_width=True, hide_index=True)
        st.divider()
    st.stop()

# ==================== HALAMAN BERANDA (GURU / PELAJAR) ====================
if st.session_state.page == "home":
    col_h1, col_h2 = st.columns([3, 1])
    with col_h1:
        st.title("Kelas yang Anda Ampu" if role == "guru" else "Kelas Anda")
        st.caption("Ringkasan kelas dan grafik perkembangan semester ganjil 2026")
    with col_h2:
        if role == "guru":
            with st.popover("+ Buat Kelas", use_container_width=True):
                nk = st.text_input("Nama kelas", placeholder="contoh: X-C Biologi")
                mp = st.text_input("Mata pelajaran", placeholder="contoh: Biologi")
                dk = st.text_input("Deskripsi")
                if st.button("Simpan Kelas", type="primary", use_container_width=True):
                    if nk.strip() and mp.strip():
                        kode = "".join(random.choices(string.ascii_uppercase + string.digits, k=7))
                        exec_sql(
                            "INSERT INTO kelas (id_guru, nama_kelas, mata_pelajaran, deskripsi, kode_kelas) VALUES (%s,%s,%s,%s,%s)",
                            (uid, nk.strip(), mp.strip(), dk.strip(), kode)
                        )
                        st.success(f"Kelas berhasil dibuat! Kode: {kode}")
                        st.rerun()
                    else:
                        st.warning("Nama kelas & mata pelajaran wajib diisi.")
        else:
            with st.popover("+ Gabung Kelas", use_container_width=True):
                kode_in = st.text_input("Masukkan kode kelas", placeholder="contoh: INF10B3")
                if st.button("Gabung", type="primary", use_container_width=True):
                    k_found = next((k for k in D["kelas"] if k["kode_kelas"].upper() == kode_in.strip().upper()), None)
                    if not k_found:
                        st.error("Kode kelas tidak ditemukan.")
                    else:
                        exist = next((m for m in D["keanggotaan_kelas"] if m["id_kelas"] == k_found["id_kelas"] and m["id_pelajar"] == uid), None)
                        if exist:
                            exec_sql("UPDATE keanggotaan_kelas SET status='aktif' WHERE id_kelas=%s AND id_pelajar=%s", (k_found["id_kelas"], uid))
                        else:
                            exec_sql("INSERT INTO keanggotaan_kelas (id_kelas, id_pelajar, tanggal_bergabung, status) VALUES (%s,%s,%s,'aktif')",
                                     (k_found["id_kelas"], uid, datetime.now().strftime("%Y-%m-%d")))
                        st.success(f"Berhasil bergabung ke {k_found['nama_kelas']}")
                        st.rerun()

    # Metrics & Charts
    if role == "guru":
        tot_siswa = len({m["id_pelajar"] for m in D["keanggotaan_kelas"] if m["id_kelas"] in {k["id_kelas"] for k in ks} and m["status"] == "aktif"})
        tot_tugas = len([t for t in D["tugas"] if t["id_kelas"] in {k["id_kelas"] for k in ks}])
        belum = tunggu = dinilai = 0
        bar_rows = []
        for k in ks:
            tids = [t["id_tugas"] for t in D["tugas"] if t["id_kelas"] == k["id_kelas"]]
            ns = []
            for tid in tids:
                for m in members_of(D, k["id_kelas"]):
                    pg = get_pg(D, tid, m["id_pelajar"])
                    pn = get_pn(D, pg)
                    if not pg or pg["status"] != "Submitted":
                        belum += 1
                    elif pn:
                        dinilai += 1
                        ns.append(float(pn["nilai"]))
                    else:
                        tunggu += 1
            bar_rows.append({"Mata Pelajaran": k["mata_pelajaran"], "Rata-rata": round(sum(ns)/len(ns), 1) if ns else 0})

        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Kelas Diampu", len(ks))
        c2.metric("Pelajar Aktif", tot_siswa)
        c3.metric("Total Tugas", tot_tugas)
        c4.metric("Perlu Dinilai", tunggu)
        c5.metric("Belum Dikerjakan", belum)

        ch1, ch2 = st.columns(2)
        with ch1:
            if bar_rows:
                fig = px.bar(pd.DataFrame(bar_rows), x="Mata Pelajaran", y="Rata-rata", text="Rata-rata", title="Rata-rata Nilai per Kelas")
                fig.add_hline(y=75, line_dash="dash", line_color="orange", annotation_text="KKM 75")
                fig.update_yaxes(range=[0, 105])
                st.plotly_chart(fig, use_container_width=True)
        with ch2:
            df_d = pd.DataFrame([
                {"Status": "Sudah dinilai", "Jumlah": dinilai},
                {"Status": "Menunggu penilaian", "Jumlah": tunggu},
                {"Status": "Belum dikerjakan", "Jumlah": belum},
            ])
            fig2 = px.pie(df_d, names="Status", values="Jumlah", hole=0.55, title="Status Pengumpulan Tugas",
                          color_discrete_sequence=["#1e8e3e", "#1a73e8", "#e37400"])
            st.plotly_chart(fig2, use_container_width=True)
    else:
        t_all = [t for t in D["tugas"] if t["id_kelas"] in {k["id_kelas"] for k in ks}]
        belum = tunggu = dinilai = 0
        ns = []
        for t in t_all:
            pg = get_pg(D, t["id_tugas"], uid)
            pn = get_pn(D, pg)
            if not pg or pg["status"] != "Submitted":
                belum += 1
            elif pn:
                dinilai += 1
                ns.append(float(pn["nilai"]))
            else:
                tunggu += 1
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Kelas Aktif", len(ks))
        c2.metric("Total Tugas", len(t_all))
        c3.metric("Rata-rata Nilai", f"{sum(ns)/len(ns):.1f}" if ns else "-")
        c4.metric("Belum Dikerjakan", belum)

        lp = [l for l in D["laporan_perkembangan"] if l["id_pelajar"] == uid]
        ch1, ch2 = st.columns(2)
        with ch1:
            if lp:
                fig = px.line(pd.DataFrame(lp), x="periode", y="rekap_nilai", markers=True, title="Tren Nilai Saya")
                fig.update_yaxes(range=[0, 105])
                st.plotly_chart(fig, use_container_width=True)
        with ch2:
            df_d = pd.DataFrame([
                {"Status": "Sudah dinilai", "Jumlah": dinilai},
                {"Status": "Menunggu nilai", "Jumlah": tunggu},
                {"Status": "Belum dikerjakan", "Jumlah": belum},
            ])
            fig2 = px.pie(df_d, names="Status", values="Jumlah", hole=0.55, title="Ringkasan Progres Tugas",
                          color_discrete_sequence=["#1e8e3e", "#1a73e8", "#e37400"])
            st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Daftar Kelas")
    if not ks:
        st.info("Belum ada kelas.")
    else:
        cols = st.columns(3)
        for idx, k in enumerate(ks):
            bg, _ = theme_of(k["id_kelas"])
            gname = guru_user(D, k["id_guru"])["nama"]
            n_siswa = len(members_of(D, k["id_kelas"]))
            n_tugas = len([t for t in D["tugas"] if t["id_kelas"] == k["id_kelas"]])
            with cols[idx % 3]:
                st.markdown(f"""
                <div class="cls-card">
                    <div class="cls-banner" style="background:{bg}">
                        <h3>{k['nama_kelas']}</h3>
                        <p>{k['mata_pelajaran']} · {gname}</p>
                    </div>
                    <div class="cls-body">
                        {n_siswa} pelajar · {n_tugas} tugas<br>
                        {'Kode: <b>' + k['kode_kelas'] + '</b>' if role == 'guru' else 'Status: Aktif'}
                    </div>
                </div>
                """, unsafe_allow_html=True)
                if st.button("Buka Kelas →", key=f"open_k_{k['id_kelas']}", use_container_width=True):
                    st.session_state.page = "kelas"
                    st.session_state.kid = k["id_kelas"]
                    st.rerun()

# ==================== HALAMAN DAFTAR TUGAS / PERLU DINILAI ====================
elif st.session_state.page == "todo":
    st.title("Untuk Dinilai" if role == "guru" else "Daftar Tugas Saya")
    rows = []
    for k in ks:
        for t in [x for x in D["tugas"] if x["id_kelas"] == k["id_kelas"]]:
            if role == "guru":
                ms = members_of(D, k["id_kelas"])
                sub = [get_pg(D, t["id_tugas"], m["id_pelajar"]) for m in ms]
                sub = [g for g in sub if g and g["status"] == "Submitted"]
                ungraded = len([g for g in sub if not get_pn(D, g)])
                rows.append({"Kelas": k["nama_kelas"], "Tugas": t["judul"], "Tenggat": fmt_dt(t["tenggat"]),
                             "Diserahkan": f"{len(sub)}/{len(ms)}", "Perlu Dinilai": ungraded})
            else:
                rows.append({"Kelas": k["nama_kelas"], "Tugas": t["judul"], "Tenggat": fmt_dt(t["tenggat"]),
                             "Status": status_text(D, t, uid)})
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("Belum ada tugas.")

# ==================== HALAMAN DETAIL KELAS ====================
elif st.session_state.page == "kelas":
    k = next((x for x in D["kelas"] if x["id_kelas"] == st.session_state.kid), None)
    if not k:
        st.warning("Kelas tidak ditemukan.")
        st.stop()

    bg, _ = theme_of(k["id_kelas"])
    st.markdown(f"""
    <div class="cls-card">
        <div class="cls-banner" style="background:{bg};padding:24px 26px">
            <h2 style="margin:0;color:#fff">{k['nama_kelas']}</h2>
            <p style="font-size:15px">{k['mata_pelajaran']} · {guru_user(D, k['id_guru'])['nama']}</p>
            <p style="margin-top:6px">{k['deskripsi'] or ''}</p>
            {'<p style="margin-top:8px"><b>Kode Kelas: ' + k['kode_kelas'] + '</b></p>' if role == 'guru' else ''}
        </div>
    </div>
    """, unsafe_allow_html=True)

    t_forum, t_tugas, t_materi, t_diskusi, t_anggota, t_nilai, t_laporan = st.tabs(
        ["Forum", "Tugas Kelas", "Materi", "Diskusi", "Anggota", "Nilai", "Laporan & Grafik"]
    )

    # --- TAB FORUM ---
    with t_forum:
        items = []
        for m in D["materi"]:
            if m["id_kelas"] == k["id_kelas"]:
                items.append((str(m["tanggal_unggah"]), f"📄 **Materi baru:** {m['judul']}"))
        for t in D["tugas"]:
            if t["id_kelas"] == k["id_kelas"]:
                items.append((str(t["tenggat"]), f"📝 **Tugas:** {t['judul']} (Tenggat {fmt_dt(t['tenggat'])})"))
        for d in D["diskusi"]:
            if d["id_kelas"] == k["id_kelas"]:
                items.append((str(d["tanggal_dibuat"]), f"💬 **Diskusi:** {d['topik']}"))
        items.sort(key=lambda x: x[0], reverse=True)
        for dt, txt in items:
            st.info(f"{txt}  \n*{fmt_dt(dt)}*")
        if not items:
            st.caption("Belum ada aktivitas di forum.")

    # --- TAB TUGAS KELAS ---
    with t_tugas:
        if role == "guru":
            with st.expander("+ Buat Tugas Baru"):
                j = st.text_input("Judul tugas", key="tj")
                ins = st.text_area("Instruksi", key="ti")
                tgl = st.text_input("Tenggat (YYYY-MM-DD HH:MM:SS)", value="2026-12-20 23:59:00", key="tt")
                if st.button("Publikasikan Tugas", type="primary"):
                    if j.strip():
                        exec_sql("INSERT INTO tugas (id_kelas, judul, instruksi, tenggat, nilai_maksimal) VALUES (%s,%s,%s,%s,100)",
                                 (k["id_kelas"], j.strip(), ins.strip(), tgl.strip()))
                        st.success("Tugas dipublikasikan.")
                        st.rerun()

        ts = [t for t in D["tugas"] if t["id_kelas"] == k["id_kelas"]]
        for t in ts:
            with st.expander(f"📝 {t['judul']}  —  Tenggat {fmt_dt(t['tenggat'])}"):
                st.write(t["instruksi"] or "-")
                if role == "guru":
                    if st.button("🗑 Hapus Tugas", key=f"delt_{t['id_tugas']}"):
                        exec_sql("DELETE FROM tugas WHERE id_tugas=%s", (t["id_tugas"],))
                        st.rerun()
                    st.markdown("**Pengumpulan & Penilaian:**")
                    for m in members_of(D, k["id_kelas"]):
                        pu = pelajar_user(D, m["id_pelajar"])
                        pg = get_pg(D, t["id_tugas"], m["id_pelajar"])
                        pn = get_pn(D, pg)
                        c1, c2, c3, c4 = st.columns([2.2, 1.3, 2.2, 1])
                        c1.write(f"**{pu['nama']}**  \n{status_text(D, t, m['id_pelajar'])}")
                        if pg and pg["status"] == "Submitted":
                            nv = c2.number_input("Nilai", 0, 100, int(pn["nilai"]) if pn else 80, key=f"nv_{t['id_tugas']}_{m['id_pelajar']}")
                            ub = c3.text_input("Umpan balik", value=pn["umpan_balik"] if pn else "", key=f"ub_{t['id_tugas']}_{m['id_pelajar']}")
                            if c4.button("Simpan", key=f"sv_{t['id_tugas']}_{m['id_pelajar']}"):
                                if pn:
                                    exec_sql("UPDATE penilaian SET nilai=%s, umpan_balik=%s, id_guru=%s WHERE id_penilaian=%s",
                                             (nv, ub, uid, pn["id_penilaian"]))
                                else:
                                    exec_sql("INSERT INTO penilaian (id_pengumpulan, id_guru, nilai, umpan_balik) VALUES (%s,%s,%s,%s)",
                                             (pg["id_pengumpulan"], uid, nv, ub))
                                st.success("Penilaian tersimpan.")
                                st.rerun()
                        else:
                            c2.caption("Belum mengumpulkan")
                else:
                    pg = get_pg(D, t["id_tugas"], uid)
                    pn = get_pn(D, pg)
                    st.caption(f"Status Anda: **{status_text(D, t, uid)}**")
                    if pn:
                        st.success(f"Nilai: **{pn['nilai']} / {t['nilai_maksimal']}** — Umpan balik: {pn['umpan_balik']}")
                    else:
                        bk = st.text_input("Nama berkas jawaban", placeholder="contoh: jawaban.pdf", key=f"bk_{t['id_tugas']}")
                        if st.button("Serahkan Tugas", key=f"sub_{t['id_tugas']}", type="primary"):
                            if bk.strip():
                                now_s = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                                if pg:
                                    exec_sql("UPDATE pengumpulan SET berkas=%s, waktu_kumpul=%s, status='Submitted' WHERE id_pengumpulan=%s",
                                             (bk.strip(), now_s, pg["id_pengumpulan"]))
                                else:
                                    exec_sql("INSERT INTO pengumpulan (id_tugas, id_pelajar, berkas, waktu_kumpul, status) VALUES (%s,%s,%s,%s,'Submitted')",
                                             (t["id_tugas"], uid, bk.strip(), now_s))
                                st.success("Tugas berhasil diserahkan.")
                                st.rerun()

    # --- TAB MATERI ---
    with t_materi:
        if role == "guru":
            with st.expander("+ Unggah Materi Baru"):
                mj = st.text_input("Judul materi", key="mj")
                md = st.text_input("Deskripsi", key="md")
                mb = st.text_input("Nama berkas", placeholder="contoh: bab3.pdf", key="mb")
                if st.button("Unggah Materi", type="primary"):
                    if mj.strip() and mb.strip():
                        exec_sql("INSERT INTO materi (id_kelas, judul, deskripsi, berkas, tanggal_unggah) VALUES (%s,%s,%s,%s,%s)",
                                 (k["id_kelas"], mj.strip(), md.strip(), mb.strip(), datetime.now().strftime("%Y-%m-%d")))
                        st.success("Materi berhasil diunggah.")
                        st.rerun()
        for m in [x for x in D["materi"] if x["id_kelas"] == k["id_kelas"]]:
            c1, c2 = st.columns([5, 1])
            c1.markdown(f"**📄 {m['judul']}**  \n{m['deskripsi']}  \n`📎 {m['berkas']}` · *{fmt_dt(m['tanggal_unggah'])}*")
            if role == "guru" and c2.button("Hapus", key=f"delm_{m['id_materi']}"):
                exec_sql("DELETE FROM materi WHERE id_materi=%s", (m["id_materi"],))
                st.rerun()
            st.divider()

    # --- TAB DISKUSI ---
    with t_diskusi:
        with st.expander("+ Topik Diskusi Baru"):
            tp = st.text_input("Topik diskusi", key="dtp")
            if st.button("Buat Topik", type="primary"):
                if tp.strip():
                    exec_sql("INSERT INTO diskusi (id_kelas, topik, tanggal_dibuat) VALUES (%s,%s,%s)",
                             (k["id_kelas"], tp.strip(), datetime.now().strftime("%Y-%m-%d")))
                    st.rerun()
        for d in [x for x in D["diskusi"] if x["id_kelas"] == k["id_kelas"]]:
            with st.expander(f"💬 {d['topik']} ({fmt_dt(d['tanggal_dibuat'])})"):
                koms = [c for c in D["komentar"] if c["id_diskusi"] == d["id_diskusi"]]
                for c in koms:
                    u = get_user(D, c["id_pengguna"])
                    st.markdown(f"**{u['nama']}** *{fmt_dt(c['waktu_kirim'])}*  \n{c['isi']}")
                ki = st.text_input("Tulis komentar...", key=f"ki_{d['id_diskusi']}")
                if st.button("Kirim", key=f"kbtn_{d['id_diskusi']}"):
                    if ki.strip():
                        exec_sql("INSERT INTO komentar (id_diskusi, id_pengguna, isi, waktu_kirim) VALUES (%s,%s,%s,%s)",
                                 (d["id_diskusi"], me["id_pengguna"], ki.strip(), datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                        st.rerun()

    # --- TAB ANGGOTA ---
    with t_anggota:
        st.markdown(f"**Pengajar:** {guru_user(D, k['id_guru'])['nama']} ({guru_user(D, k['id_guru'])['email']})")
        q_s = st.text_input("🔍 Cari siswa...", key="q_siswa")
        ms = members_of(D, k["id_kelas"], include_all=True)
        rows_m = []
        for m in ms:
            pu = pelajar_user(D, m["id_pelajar"])
            if not q_s or q_s.lower() in pu["nama"].lower() or q_s.lower() in pu["email"].lower():
                rows_m.append({"Nama": pu["nama"], "Email": pu["email"], "Bergabung": fmt_dt(m["tanggal_bergabung"]), "Status": m["status"]})
        st.dataframe(pd.DataFrame(rows_m), use_container_width=True, hide_index=True)
        if role == "pelajar":
            if st.button("🚪 Keluar dari Kelas"):
                exec_sql("UPDATE keanggotaan_kelas SET status='keluar' WHERE id_kelas=%s AND id_pelajar=%s", (k["id_kelas"], uid))
                st.session_state.page = "home"
                st.session_state.kid = None
                st.rerun()

    # --- TAB NILAI ---
    with t_nilai:
        ts = [t for t in D["tugas"] if t["id_kelas"] == k["id_kelas"]]
        if role == "guru":
            ps = [m["id_pelajar"] for m in members_of(D, k["id_kelas"])]
            table_n = []
            bar_p = []
            for pid in ps:
                row = {"Pelajar": pelajar_user(D, pid)["nama"]}
                vals = []
                for t in ts:
                    pn = get_pn(D, get_pg(D, t["id_tugas"], pid))
                    row[t["judul"]] = pn["nilai"] if pn else "-"
                    if pn:
                        vals.append(float(pn["nilai"]))
                avg = round(sum(vals)/len(vals), 1) if vals else 0
                row["Rata-rata"] = avg if vals else "-"
                table_n.append(row)
                bar_p.append({"Pelajar": row["Pelajar"].split()[0], "Rata-rata": avg})
            if bar_p:
                fig = px.bar(pd.DataFrame(bar_p), x="Pelajar", y="Rata-rata", text="Rata-rata", title="Rata-rata Nilai per Pelajar (KKM 75)")
                fig.add_hline(y=75, line_dash="dash", line_color="orange", annotation_text="KKM 75")
                fig.update_yaxes(range=[0, 105])
                st.plotly_chart(fig, use_container_width=True)
            st.dataframe(pd.DataFrame(table_n), use_container_width=True, hide_index=True)
        else:
            rows_n = []
            for t in ts:
                pn = get_pn(D, get_pg(D, t["id_tugas"], uid))
                rows_n.append({"Tugas": t["judul"], "Nilai": float(pn["nilai"]) if pn else 0, "Umpan Balik": pn["umpan_balik"] if pn else "-"})
            if rows_n:
                fig = px.bar(pd.DataFrame(rows_n), x="Tugas", y="Nilai", text="Nilai", title="Grafik Nilai Tugas Saya (KKM 75)")
                fig.add_hline(y=75, line_dash="dash", line_color="orange", annotation_text="KKM 75")
                fig.update_yaxes(range=[0, 105])
                st.plotly_chart(fig, use_container_width=True)
                st.dataframe(pd.DataFrame(rows_n), use_container_width=True, hide_index=True)

    # --- TAB LAPORAN & GRAFIK ---
    with t_laporan:
        ps_ids = [m["id_pelajar"] for m in members_of(D, k["id_kelas"], include_all=True)] if role == "guru" else [uid]
        ls = [l for l in D["laporan_perkembangan"] if l["id_pelajar"] in ps_ids]
        if ls:
            df_l = pd.DataFrame(ls)
            df_l["Pelajar"] = df_l["id_pelajar"].apply(lambda x: pelajar_user(D, x)["nama"])
            trend = df_l.groupby("periode", as_index=False)["rekap_nilai"].mean()
            fig = px.line(trend, x="periode", y="rekap_nilai", markers=True, title="Tren Rata-rata Nilai per Periode")
            fig.update_yaxes(range=[0, 105])
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(df_l[["Pelajar", "periode", "rekap_nilai", "rekap_aktivitas", "tanggal_dibuat"]],
                         use_container_width=True, hide_index=True)
        else:
            st.info("Belum ada laporan perkembangan.")
