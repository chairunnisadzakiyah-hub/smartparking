
import streamlit as st
import pandas as pd
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

WIB = ZoneInfo("Asia/Jakarta")

from database import (
    initialize_database,
    get_slots,
    set_slot_status,
    add_history,
    get_history,
    reset_demo_data
)

from recommendation import recommend_slots


# =====================================================
# 1. KONFIGURASI
# =====================================================

st.set_page_config(
    page_title="Smart Parking",
    page_icon="🅿️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Akun demo admin
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


st.markdown("""

<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

/* ==============================
   THEME ADAPTIVE
============================== */

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: var(--background-color);
    color: var(--text-color);
}

.block-container {
    max-width: 1250px;
    padding-top: 2rem;
    padding-bottom: 2rem;
}

/* ==============================
   SIDEBAR
============================== */

section[data-testid="stSidebar"] {
    background: #11213b;
}

section[data-testid="stSidebar"] * {
    color: white;
}

/* ==============================
   METRIC CARDS
============================== */

div[data-testid="stMetric"] {
    background: var(--secondary-background-color);
    color: var(--text-color);
    border: 1px solid var(--border-color);
    padding: 17px;
    border-radius: 14px;
}

/* ==============================
   BUTTON
============================== */

div.stButton > button {
    border-radius: 10px;
    font-weight: 600;
    min-height: 42px;
}

/* ==============================
   INPUT
============================== */

.stTextInput input,
.stNumberInput input,
.stTextArea textarea {
    background: var(--secondary-background-color);
    color: var(--text-color);
}

/* ==============================
   HERO
============================== */

.hero-box {
    background: linear-gradient(120deg, #10213f, #245c9c);
    padding: 35px;
    border-radius: 20px;
    color: white;
    margin-bottom: 22px;
}

.hero-box h1 {
    color: white !important;
    font-size: 35px;
    font-weight: 800;
}

.hero-box p {
    color: #dceaff !important;
    font-size: 15px;
}

/* ==============================
   TICKET
============================== */

.ticket-heading {
    background: #142c4e;
    padding: 25px;
    border-radius: 16px;
    color: white;
    text-align: center;
}

/* ==============================
   PARKING SLOT
============================== */

.slot-free {
    background: #e8f8ef;
    border: 1px solid #9bd8b0;
    border-radius: 12px;
    padding: 12px;
    text-align: center;
    color: #166534 !important;
}

.slot-busy {
    background: #fff0f0;
    border: 1px solid #efb2b2;
    border-radius: 12px;
    padding: 12px;
    text-align: center;
    color: #991b1b !important;
}

/* ==============================
   TABLE
============================== */

div[data-testid="stDataFrame"] {
    width: 100%;
}

/* ==============================
   MOBILE RESPONSIVE
============================== */

@media screen and (max-width: 768px) {

    .block-container {
        padding: 1rem 0.7rem 2rem 0.7rem;
    }

    .hero-box {
        padding: 22px 17px;
        border-radius: 15px;
    }

    .hero-box h1 {
        font-size: 23px !important;
        line-height: 1.3;
    }

    .hero-box p {
        font-size: 13px;
    }

    h1 {
        font-size: 1.6rem !important;
    }

    h2 {
        font-size: 1.35rem !important;
    }

    h3 {
        font-size: 1.1rem !important;
    }

    div[data-testid="stMetric"] {
        padding: 10px;
        border-radius: 10px;
    }

    div[data-testid="stHorizontalBlock"] {
        flex-wrap: wrap;
        gap: 0.5rem;
    }

    div[data-testid="column"] {
        min-width: 145px;
        flex: 1 1 145px;
    }

    div.stButton > button {
        min-height: 44px;
        font-size: 13px;
    }

    section[data-testid="stSidebar"] {
        min-width: 250px;
    }
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# 2. DATABASE DAN SESSION
# =====================================================

initialize_database()

defaults = {
    "ticket": None,
    "recommendations": None,
    "selected_slot": None,
    "manual_slot": None,
    "page": "🏠 Beranda",
    "admin_logged_in": False
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =====================================================
# 3. HELPER
# =====================================================

def load_slots():
    return pd.DataFrame(get_slots())


def available(value):
    if isinstance(value, str):
        return value.strip().lower() in [
            "1", "true", "yes", "tersedia", "available"
        ]
    return bool(value)


def vehicle_name(value):
    value = str(value).lower()

    if "motor" in value or "bike" in value:
        return "🏍️ Motor"

    if "mobil" in value or "car" in value:
        return "🚗 Mobil"

    return "🚘 " + str(value)


def area_name(value):
    if str(value).lower() in ["1", "true", "yes", "beratap"]:
        return "Beratap"
    return "Terbuka"


def score_value(row):
    for key in [
        "recommendation_score",
        "score",
        "confidence",
        "probability"
    ]:
        if key in row.index:
            try:
                return float(row[key])
            except (ValueError, TypeError):
                pass
    return 0.0


def hero(title, description):
    st.markdown(
        f"""
        <div class="hero-box">
            <h1>{title}</h1>
            <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def go_to(page):
    st.session_state.page = page
    st.rerun()


def create_ticket(row, method, score=0.0):
    slot_id = row["slot_id"]
    vehicle = row["vehicle_type"]

    current_slots = load_slots()

    current = current_slots[
        current_slots["slot_id"].astype(str) == str(slot_id)
    ]

    if current.empty or not available(
        current.iloc[0]["is_available"]
    ):
        st.error("Slot sudah tidak tersedia. Silakan pilih slot lain.")
        return

    try:
        set_slot_status(slot_id, 0)

        add_history(
            slot_id,
            vehicle,
            float(score)
        )

        st.session_state.ticket = {
            "ticket_id": "SP-" + uuid.uuid4().hex[:8].upper(),
            "slot_id": str(slot_id),
            "vehicle": vehicle_name(vehicle),
            "floor": str(row["floor"]),
            "distance": row["distance_m"],
            "area": area_name(row["covered"]),
            "score": float(score),
            "method": method,
            "time": datetime.now(WIB).strftime("%d-%m-%Y %H:%M:%S")
        }

        st.session_state.recommendations = None
        st.session_state.selected_slot = None
        st.session_state.manual_slot = None

        st.session_state.page = "🎫 Tiket Saya"
        st.rerun()

    except Exception as error:
        st.error(f"Gagal membuat pemesanan: {error}")


# =====================================================
# 4. LOAD DATA PARKIR
# =====================================================

slots = load_slots()

required = [
    "slot_id",
    "vehicle_type",
    "floor",
    "distance_m",
    "covered",
    "is_available"
]

if slots.empty:
    st.error("Data slot parkir tidak ditemukan.")
    st.stop()

missing = [x for x in required if x not in slots.columns]

if missing:
    st.error("Kolom database belum lengkap: " + ", ".join(missing))
    st.stop()

slots["_free"] = slots["is_available"].apply(available)

total = len(slots)
free = int(slots["_free"].sum())
busy = total - free
percentage = busy / total * 100 if total else 0


# =====================================================
# 5. SISTEM NAVIGASI DAN HAK AKSES
# =====================================================

customer_pages = [
    "🏠 Beranda",
    "🤖 Rekomendasi AI",
    "🅿️ Pilih Sendiri",
    "🗺️ Denah Parkir",
    "🎫 Tiket Saya"
]

admin_pages = [
    "⚙️ Panel Admin",
    "📋 Riwayat"
]

if st.session_state.admin_logged_in:
    pages = customer_pages + admin_pages
else:
    pages = customer_pages + ["🔐 Login Admin"]

# Mencegah akses halaman admin tanpa login
if (
    st.session_state.page in admin_pages
    and not st.session_state.admin_logged_in
):
    st.session_state.page = "🏠 Beranda"

if (
    st.session_state.page == "🔐 Login Admin"
    and st.session_state.admin_logged_in
):
    st.session_state.page = "⚙️ Panel Admin"


with st.sidebar:

    st.markdown("# 🅿️ SMART PARKING")
    st.caption("Campus Parking Reservation")

    st.divider()

    if st.session_state.admin_logged_in:

        st.success("ADMIN LOGIN")

    else:

        st.info("MODE PELANGGAN")

    current_index = (
        pages.index(st.session_state.page)
        if st.session_state.page in pages else 0
    )

    selected_page = st.radio(
        "MENU NAVIGASI",
        pages,
        index=current_index
    )

    if selected_page != st.session_state.page:
        st.session_state.page = selected_page
        st.rerun()

    st.divider()

    if st.session_state.admin_logged_in:

        st.markdown("""
        <style>
        section[data-testid="stSidebar"] div.stButton > button {
            background-color: #dc3545 !important;
            color: white !important;
            border: none !important;
            border-radius: 10px !important;
            font-weight: 700 !important;
        }

        section[data-testid="stSidebar"] div.stButton > button:hover {
            background-color: #b91c1c !important;
            color: white !important;
        }
        </style>
        """, unsafe_allow_html=True)

        if st.button(
            "🚪 Logout Admin",
            use_container_width=True,
            key="admin_logout"
        ):
            st.session_state.admin_logged_in = False
            st.session_state.page = "🏠 Beranda"
            st.rerun()

    else:
        st.caption("Akses Pelanggan")

    st.divider()
    st.caption("SMART PARKING SYSTEM")
    st.caption("Powered by Python & KNN")


page = st.session_state.page

page = st.session_state.page


# =====================================================
# 6. BERANDA
# =====================================================

if page == "🏠 Beranda":

    hero(
        "Parkir Lebih Mudah, Cepat, dan Cerdas.",
        "Temukan tempat parkir kampus tanpa harus berkeliling mencari slot kosong."
    )

    st.subheader("Selamat Datang di Smart Parking")

    st.write(
        "Pilih cara yang paling nyaman untuk mendapatkan tempat parkir."
    )

    col1, col2 = st.columns(2)

    with col1:
        with st.container(border=True):
            st.markdown("## 🤖")
            st.markdown("### Rekomendasi AI")
            st.write(
                "Biarkan algoritma KNN mencarikan slot parkir "
                "yang sesuai dengan kebutuhan kendaraanmu."
            )

            if st.button(
                "Gunakan Rekomendasi AI",
                key="home_ai",
                use_container_width=True
            ):
                st.session_state.recommendations = None
                go_to("🤖 Rekomendasi AI")

    with col2:
        with st.container(border=True):
            st.markdown("## 🅿️")
            st.markdown("### Pilih Tempat Sendiri")
            st.write(
                "Lihat daftar slot parkir yang tersedia dan "
                "tentukan sendiri lokasi yang kamu inginkan."
            )

            if st.button(
                "Pilih Tempat Parkir",
                key="home_manual",
                use_container_width=True
            ):
                st.session_state.manual_slot = None
                go_to("🅿️ Pilih Sendiri")

    st.divider()

    st.subheader("Kondisi Area Parkir Saat Ini")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Slot", total)
    c2.metric("Tersedia", free)
    c3.metric("Terisi", busy)
    c4.metric("Kapasitas Terpakai", f"{percentage:.1f}%")

    st.progress(percentage / 100)

    st.caption(
        f"{free} dari {total} slot masih dapat digunakan."
    )

    st.divider()

    st.subheader("Kenapa Menggunakan Smart Parking?")

    a, b, c = st.columns(3)

    a.markdown("### ⚡ Cepat")
    a.write("Tidak perlu berkeliling mencari slot kosong.")

    b.markdown("### 🤖 Cerdas")
    b.write("Dapatkan rekomendasi menggunakan algoritma KNN.")

    c.markdown("### 🎫 Praktis")
    c.write("Dapatkan tiket digital setelah pemesanan.")


# =====================================================
# 7. REKOMENDASI AI
# =====================================================

elif page == "🤖 Rekomendasi AI":

    hero(
        "Rekomendasi Parkir dengan AI",
        "Sistem KNN akan membantu menentukan tempat parkir terbaik."
    )

    vehicle_options = sorted(
        slots["vehicle_type"].dropna().unique().tolist(),
        key=str
    )

    floor_options = sorted(
        slots["floor"].dropna().unique().tolist(),
        key=str
    )

    with st.form("ai_form"):

        vehicle = st.selectbox(
            "Jenis Kendaraan",
            vehicle_options,
            format_func=vehicle_name
        )

        floor = st.selectbox(
            "Lantai Parkir",
            floor_options
        )

        distance = st.slider(
            "Jarak Maksimal dari Gedung",
            5, 100, 30, 5
        )

        area = st.selectbox(
            "Area Parkir",
            ["Bebas", "Beratap", "Tidak Beratap"]
        )

        search = st.form_submit_button(
            "🔎 Cari Slot Terbaik",
            use_container_width=True
        )

    if search:

        covered = (
            None if area == "Bebas"
            else 1 if area == "Beratap"
            else 0
        )

        try:
            results = recommend_slots(
                load_slots(),
                vehicle,
                floor,
                distance,
                covered,
                top_n=5
            )

            st.session_state.recommendations = pd.DataFrame(results)
            st.session_state.selected_slot = None

        except Exception as error:
            st.error(f"Rekomendasi gagal: {error}")

    results = st.session_state.recommendations

    if results is not None:

        st.divider()
        st.subheader("Hasil Rekomendasi")

        if results.empty:
            st.warning("Belum ada slot yang sesuai.")

        else:
            st.success(
                f"Ditemukan {len(results)} pilihan slot parkir."
            )

            for index, row in results.iterrows():

                slot_id = row["slot_id"]
                score = score_value(row)

                with st.container(border=True):

                    left, right = st.columns([3, 1])

                    with left:
                        st.markdown(f"### 🅿️ {slot_id}")
                        st.write(
                            f"**Kendaraan:** {vehicle_name(row['vehicle_type'])}"
                        )
                        st.write(f"**Lantai:** {row['floor']}")
                        st.write(f"**Jarak:** {row['distance_m']} meter")
                        st.write(f"**Area:** {area_name(row['covered'])}")

                    with right:
                        st.metric("Skor AI", f"{score:.2f}")

                        if st.button(
                            "Pilih Slot Ini",
                            key=f"ai_pick_{slot_id}",
                            use_container_width=True
                        ):
                            st.session_state.selected_slot = str(slot_id)

                if st.session_state.selected_slot == str(slot_id):

                    st.info(
                        f"Kamu memilih slot {slot_id}. "
                        "Tekan tombol di bawah untuk memesan."
                    )

                    if st.button(
                        "🎫 PESAN DAN TERBITKAN TIKET",
                        key=f"ai_book_{slot_id}",
                        use_container_width=True
                    ):
                        create_ticket(
                            row,
                            "Rekomendasi AI (KNN)",
                            score
                        )


# =====================================================
# 8. PILIH TEMPAT SENDIRI
# =====================================================

elif page == "🅿️ Pilih Sendiri":

    hero(
        "Pilih Tempat Parkirmu Sendiri",
        "Tentukan sendiri slot parkir yang kamu inginkan."
    )

    vehicle_options = sorted(
        slots["vehicle_type"].dropna().unique().tolist(),
        key=str
    )

    floor_options = sorted(
        slots["floor"].dropna().unique().tolist(),
        key=str
    )

    c1, c2 = st.columns(2)

    with c1:
        vehicle = st.selectbox(
            "Jenis Kendaraan",
            vehicle_options,
            format_func=vehicle_name,
            key="manual_vehicle"
        )

    with c2:
        floor = st.selectbox(
            "Lantai Parkir",
            floor_options,
            key="manual_floor"
        )

    manual_data = slots[
        (slots["vehicle_type"] == vehicle) &
        (slots["floor"] == floor) &
        (slots["_free"])
    ].copy()

    st.divider()

    st.subheader("Denah Slot Parkir")

    st.success("🟢 Tersedia")
    st.error("🔴 Terisi")

    floor_data = slots[
        (slots["vehicle_type"] == vehicle) &
        (slots["floor"] == floor)
    ]

    if floor_data.empty:
        st.warning("Tidak ada data slot pada lantai ini.")

    else:

        grid = st.columns(5)

        for index, (_, row) in enumerate(floor_data.iterrows()):

            slot_id = str(row["slot_id"])
            is_free = available(row["is_available"])

            with grid[index % 5]:

                if is_free:

                    if st.button(
                        f"🟢 {slot_id}",
                        key=f"manual_{slot_id}",
                        use_container_width=True
                    ):
                        st.session_state.manual_slot = slot_id

                else:
                    st.button(
                        f"🔴 {slot_id}",
                        key=f"busy_{slot_id}",
                        disabled=True,
                        use_container_width=True
                    )

    chosen = st.session_state.manual_slot

    if chosen is not None:

        selected = manual_data[
            manual_data["slot_id"].astype(str) == chosen
        ]

        if selected.empty:

            st.warning(
                "Slot pilihan sudah tidak tersedia. "
                "Silakan pilih slot lain."
            )
            st.session_state.manual_slot = None

        else:

            row = selected.iloc[0]

            st.divider()
            st.subheader("Detail Slot Pilihan")

            a, b, c = st.columns(3)

            a.metric("Nomor Slot", chosen)
            b.metric("Jarak", f"{row['distance_m']} meter")
            c.metric("Area", area_name(row["covered"]))

            st.info(
                "Pastikan nomor slot sudah benar sebelum melakukan pemesanan."
            )

            if st.button(
                "🎫 KONFIRMASI DAN TERBITKAN TIKET",
                use_container_width=True
            ):
                create_ticket(
                    row,
                    "Pilihan Pelanggan",
                    0.0
                )


# =====================================================
# 9. DENAH PARKIR
# =====================================================


elif page == "🗺️ Denah Parkir":

    st.title("🗺️ Denah Area Parkir")
    st.caption("Visualisasi posisi dan ketersediaan slot parkir kampus.")

    slots = get_slots()

    if slots.empty:
        st.warning("Data slot parkir belum tersedia.")
    else:
        floors = sorted(slots["floor"].dropna().unique())
        selected_floor = st.selectbox(
            "Pilih Lantai Parkir",
            floors
        )

        floor_slots = slots[
            slots["floor"] == selected_floor
        ].sort_values("slot_id").reset_index(drop=True)

        available_count = int(
            (floor_slots["is_available"] == 1).sum()
        )
        occupied_count = len(floor_slots) - available_count

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Slot", len(floor_slots))
        col2.metric("Tersedia", available_count)
        col3.metric("Terisi", occupied_count)

        st.divider()

        st.markdown("### 🚗 Area Parkir")
        st.markdown(
            "<div style='background:#64748b;color:white;"
            "padding:10px;text-align:center;border-radius:8px;"
            "margin-bottom:15px;font-weight:bold;'>"
            "⬆️ JALUR KENDARAAN / AKSES MASUK"
            "</div>",
            unsafe_allow_html=True
        )

        for start in range(0, len(floor_slots), 10):
            row_slots = floor_slots.iloc[start:start + 10]
            columns = st.columns(10)

            for i, (_, slot) in enumerate(row_slots.iterrows()):
                is_available = int(slot["is_available"]) == 1

                color = "#16a34a" if is_available else "#dc2626"
                status = "KOSONG" if is_available else "TERISI"

                vehicle = str(slot["vehicle_type"])
                slot_name = str(slot["slot_id"])

                with columns[i]:
                    st.markdown(
                        f"""
                        <div style="
                            background:{color};
                            color:white;
                            padding:10px 2px;
                            border-radius:8px;
                            text-align:center;
                            margin-bottom:8px;
                            min-height:85px;
                            border:2px solid white;
                        ">
                            <div style="font-size:19px;">🅿️</div>
                            <b>{slot_name}</b>
                            <div style="font-size:11px;">{vehicle}</div>
                            <div style="font-size:10px;">{status}</div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

        st.markdown(
            "<div style='background:#64748b;color:white;"
            "padding:10px;text-align:center;border-radius:8px;"
            "margin-top:8px;font-weight:bold;'>"
            "⬇️ JALUR KELUAR"
            "</div>",
            unsafe_allow_html=True
        )

        st.divider()

        st.markdown("### Keterangan")
        legend1, legend2 = st.columns(2)

        with legend1:
            st.markdown(
                "<div style='background:#16a34a;color:white;"
                "padding:10px;border-radius:8px;text-align:center;'>"
                "🟩 Slot Tersedia</div>",
                unsafe_allow_html=True
            )

        with legend2:
            st.markdown(
                "<div style='background:#dc2626;color:white;"
                "padding:10px;border-radius:8px;text-align:center;'>"
                "🟥 Slot Terisi</div>",
                unsafe_allow_html=True
            )



# =====================================================
# 10. TIKET SAYA
# =====================================================

elif page == "🎫 Tiket Saya":

    hero(
        "Tiket Parkir Digital",
        "Berikut bukti pemesanan tempat parkir kamu."
    )

    ticket = st.session_state.ticket

    if ticket is None:

        st.info("Belum ada tiket parkir.")

        if st.button("Cari Tempat Parkir"):
            go_to("🏠 Beranda")

    else:

        st.success("Pemesanan berhasil dikonfirmasi.")

        st.markdown("## 🅿️ SMART PARKING")
        st.caption("CAMPUS PARKING E-TICKET")

        with st.container(border=True):

            st.markdown("### NOMOR TIKET")
            st.title(ticket["ticket_id"])

            st.divider()

            left, right = st.columns(2)

            with left:
                st.markdown("**Nomor Slot**")
                st.subheader(ticket["slot_id"])

                st.markdown("**Jenis Kendaraan**")
                st.write(ticket["vehicle"])

                st.markdown("**Lantai Parkir**")
                st.write(ticket["floor"])

            with right:
                st.markdown("**Jarak ke Gedung**")
                st.write(f"{ticket['distance']} meter")

                st.markdown("**Kondisi Area**")
                st.write(ticket["area"])

                st.markdown("**Metode Pemilihan**")
                st.write(ticket["method"])

            st.divider()

            st.markdown("**Waktu Pemesanan**")
            st.write(ticket["time"])

            st.success("STATUS: PEMESANAN BERHASIL")

            st.caption(
                "Tunjukkan detail tiket ini kepada petugas parkir."
            )

        ticket_text = f"""
SMART PARKING APP
CAMPUS PARKING E-TICKET

ID Tiket: {ticket['ticket_id']}
Nomor Slot: {ticket['slot_id']}
Kendaraan: {ticket['vehicle']}
Lantai: {ticket['floor']}
Jarak: {ticket['distance']} meter
Area: {ticket['area']}
Metode: {ticket['method']}
Waktu: {ticket['time']}

STATUS: BERHASIL
"""

        st.download_button(
            "⬇️ Download Tiket",
            data=ticket_text,
            file_name=f"Tiket_{ticket['ticket_id']}.txt",
            mime="text/plain",
            use_container_width=True
        )


# =====================================================
# 11. LOGIN ADMIN
# =====================================================

elif page == "🔐 Login Admin":

    hero(
        "Login Administrator",
        "Halaman khusus petugas pengelola Smart Parking."
    )

    left, center, right = st.columns([1, 1.5, 1])

    with center:

        with st.container(border=True):

            st.markdown("## 🔐 Admin Login")
            st.write("Masukkan akun administrator untuk melanjutkan.")

            with st.form("admin_login_form"):

                username = st.text_input(
                    "Username",
                    placeholder="Masukkan username"
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Masukkan password"
                )

                login = st.form_submit_button(
                    "LOGIN ADMIN",
                    use_container_width=True
                )

            if login:

                if (
                    username == ADMIN_USERNAME
                    and password == ADMIN_PASSWORD
                ):

                    st.session_state.admin_logged_in = True
                    st.session_state.page = "⚙️ Panel Admin"

                    st.success("Login berhasil.")
                    st.rerun()

                else:
                    st.error("Username atau password salah.")

            st.divider()

            st.caption(
                "Area ini hanya diperuntukkan bagi administrator."
            )


# =====================================================
# 12. DASHBOARD ADMIN
# =====================================================

elif page == "⚙️ Panel Admin":

    # Pemeriksaan hak akses tambahan
    if not st.session_state.admin_logged_in:
        st.error("Akses ditolak. Silakan login sebagai admin.")
        go_to("🏠 Beranda")

    hero(
        "Dashboard Administrator",
        "Kelola data dan ketersediaan seluruh slot parkir kampus."
    )

    st.success("Kamu sedang masuk sebagai Administrator.")

    st.subheader("Ringkasan Area Parkir")

    a, b, c, d = st.columns(4)

    a.metric("Jumlah Slot", total)
    b.metric("Slot Tersedia", free)
    c.metric("Slot Terisi", busy)
    d.metric("Kapasitas Terpakai", f"{percentage:.1f}%")

    st.progress(percentage / 100)

    st.divider()

    st.subheader("Daftar Slot Parkir")

    admin_data = slots.copy()

    admin_data = admin_data.rename(columns={
        "slot_id": "Nomor Slot",
        "vehicle_type": "Jenis Kendaraan",
        "floor": "Lantai",
        "distance_m": "Jarak ke Gedung (m)",
        "covered": "Area Beratap",
        "is_available": "Status Database"
    })

    admin_data["Jenis Kendaraan"] = admin_data[
        "Jenis Kendaraan"
    ].apply(vehicle_name)

    admin_data["Area Beratap"] = admin_data[
        "Area Beratap"
    ].apply(area_name)

    admin_data["Status"] = admin_data[
        "Status Database"
    ].apply(
        lambda x: "🟢 Tersedia"
        if available(x) else "🔴 Terisi"
    )

    admin_data = admin_data[[
        "Nomor Slot",
        "Jenis Kendaraan",
        "Lantai",
        "Jarak ke Gedung (m)",
        "Area Beratap",
        "Status"
    ]]

    st.dataframe(
        admin_data,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader("Ubah Ketersediaan Slot")

    slot_options = slots["slot_id"].tolist()

    selected = st.selectbox(
        "Pilih Nomor Slot",
        slot_options
    )

    new_status = st.selectbox(
        "Status Slot",
        ["🟢 Tersedia", "🔴 Terisi"]
    )

    if st.button(
        "Simpan Perubahan",
        use_container_width=True
    ):

        try:
            status_value = (
                1 if new_status == "🟢 Tersedia" else 0
            )

            set_slot_status(selected, status_value)

            st.success(
                f"Status slot {selected} berhasil diperbarui."
            )

            st.rerun()

        except Exception as error:
            st.error(f"Gagal memperbarui: {error}")

    st.divider()

    st.subheader("Reset Data Demo")

    st.warning(
        "Reset akan mengembalikan data demo ke kondisi awal."
    )

    if st.button("Reset Data Demo", type="secondary"):

        try:
            reset_demo_data()

            st.session_state.ticket = None
            st.session_state.recommendations = None
            st.session_state.selected_slot = None
            st.session_state.manual_slot = None

            st.success("Data demo berhasil direset.")
            st.rerun()

        except Exception as error:
            st.error(f"Reset gagal: {error}")


# =====================================================
# 13. RIWAYAT ADMIN
# =====================================================

elif page == "📋 Riwayat":

    if not st.session_state.admin_logged_in:
        st.error("Akses ditolak.")
        go_to("🏠 Beranda")

    hero(
        "Riwayat Aktivitas Parkir",
        "Pantau aktivitas pemesanan dan penggunaan slot parkir."
    )

    history = get_history()

    if history is None or len(history) == 0:

        st.info("Belum ada riwayat aktivitas.")

    else:

        history = pd.DataFrame(history).copy()

        rename = {
            "slot_id": "Nomor Slot",
            "vehicle_type": "Kendaraan",
            "recommendation_score": "Skor AI",
            "score": "Skor AI",
            "timestamp": "Waktu Aktivitas",
            "created_at": "Waktu Aktivitas"
        }

        history = history.rename(columns=rename)

        if "Kendaraan" in history.columns:
            history["Kendaraan"] = history["Kendaraan"].apply(
                vehicle_name
            )

        if "Skor AI" in history.columns:
            history["Skor AI"] = history["Skor AI"].apply(
                lambda x: f"{float(x):.2f}"
                if pd.notna(x) else "-"
            )

        st.subheader("Ringkasan")

        a, b = st.columns(2)

        a.metric("Total Aktivitas", len(history))

        if "Nomor Slot" in history.columns:
            b.metric(
                "Slot Berbeda",
                history["Nomor Slot"].nunique()
            )

        st.divider()

        st.subheader("Daftar Riwayat")

        if "Kendaraan" in history.columns:

            vehicle_filter = st.selectbox(
                "Filter Kendaraan",
                ["Semua"] + history["Kendaraan"].dropna().unique().tolist()
            )

            if vehicle_filter != "Semua":
                history = history[
                    history["Kendaraan"] == vehicle_filter
                ]

        st.dataframe(
            history,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "⬇️ Download Riwayat",
            data=history.to_csv(index=False),
            file_name="Riwayat_Parkir.csv",
            mime="text/csv",
            use_container_width=True
        )


# =====================================================
# 14. FOOTER
# =====================================================

st.divider()

st.markdown("**🅿️ SMART PARKING APP**")
st.caption(
    "AI-Based Campus Parking Recommendation System"
)
st.caption(
    "Developed using Python, Streamlit, Database, and KNN Algorithm"
)
st.caption("© 2026 Smart Parking Project")
