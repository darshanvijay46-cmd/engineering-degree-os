import os
from datetime import datetime, date
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from supabase import create_client
from google import genai
from google.genai import types

# ==========================================
# APP CONFIG & PATH SETUP
# ==========================================
st.set_page_state = "wide"
st.set_page_config(
    page_title="My Engineering Degree OS",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(DATA_DIR, exist_ok=True)


def load_local_env_file():
    """Load simple KEY=VALUE entries without requiring an extra dependency."""
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if not os.path.isfile(env_path):
        return
    try:
        with open(env_path, encoding="utf-8") as env_file:
            for line in env_file:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("export "):
                    line = line[7:].lstrip()
                name, separator, value = line.partition("=")
                if separator and name.strip():
                    value = value.strip()
                    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                        value = value[1:-1]
                    os.environ.setdefault(name.strip(), value)
    except OSError:
        pass


load_local_env_file()


def get_supabase_client():
    """Return a cached Supabase client when server-side credentials are set."""
    try:
        url = str(st.secrets.get("SUPABASE_URL", "") or os.getenv("SUPABASE_URL", "")).strip()
        key = str(st.secrets.get("SUPABASE_SERVICE_ROLE_KEY", "") or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")).strip()
    except Exception:
        url = os.getenv("SUPABASE_URL", "").strip()
        key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not url or not key:
        return None
    return _cached_supabase_client(url, key)


@st.cache_resource(show_spinner=False)
def _cached_supabase_client(url: str, key: str):
    return create_client(url, key)


def normalize_dataset(filename: str, df: pd.DataFrame) -> pd.DataFrame:
    aliases = {
        "courses.csv": {"course_name": "course_title", "syllabus": "syllabus_topics"},
        "assessments.csv": {"date": "due_date"},
        "scores.csv": {"score": "score_obtained", "max_marks": "max_score"},
    }
    rename = {
        old: new
        for old, new in aliases.get(filename, {}).items()
        if old in df.columns and new not in df.columns
    }
    return df.rename(columns=rename)


def get_gemini_api_key() -> str:
    try:
        return str(st.secrets.get("GEMINI_API_KEY", "") or os.getenv("GEMINI_API_KEY", "")).strip()
    except Exception:
        return os.getenv("GEMINI_API_KEY", "").strip()


def generate_gemini_answer(question: str, api_key: str, context: str, instruction: str) -> str:
    client = genai.Client(api_key=api_key)
    available = {
        model.name.rsplit("/", 1)[-1]
        for model in client.models.list()
        if getattr(model, "name", None)
    }
    last_error = None
    for model_name in ("gemini-3.1-flash-lite", "gemini-2.5-flash-lite"):
        if model_name not in available:
            continue
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=f"{context}\n\nStudent question: {question}\nAnswer concisely and student-friendly.",
                config=types.GenerateContentConfig(
                    system_instruction=instruction,
                    temperature=0.2,
                    max_output_tokens=350,
                ),
            )
            return response.text or "I cannot verify that from the current Degree OS data."
        except Exception as error:
            last_error = error
            if "404" not in str(error):
                raise
    if last_error:
        raise last_error
    raise RuntimeError("No Flash-Lite Gemini model is available to this API key.")


def degree_ai_context() -> str:
    sources = [
        ("Semesters", "semesters.csv"),
        ("Courses", "courses.csv"),
        ("Academic calendar", "calendar.csv"),
        ("Assessments", "assessments.csv"),
        ("Scores", "scores.csv"),
        ("Plan and checklist", "plan_checklist.csv"),
        ("University syllabus", "university_syllabus.csv"),
    ]
    parts = []
    for label, filename in sources:
        frame = load_csv(filename)
        if not frame.empty:
            dataset = frame.fillna("").to_json(orient="records", force_ascii=False)
            parts.append(f"{label}: {dataset[:7000]}")
    return "\n\n".join(parts) or "No degree data is available yet."

# Purple-night academic dashboard theme
st.markdown(
    """
    <style>
    :root { color-scheme: dark; --ink:#f5f2ff; --muted:#aaa5bf; --panel:rgba(27,24,39,.86); --line:rgba(203,179,255,.16); --violet:#a879ff; }
    html,body,[data-testid="stAppViewContainer"],[data-testid="stMain"] { background-color:#100e17; color:var(--ink); }
    .stApp {
        color:var(--ink);
        background:radial-gradient(ellipse at 15% 2%,rgba(119,55,193,.26),transparent 42%),radial-gradient(ellipse at 90% 18%,rgba(93,48,158,.19),transparent 38%),linear-gradient(145deg,#100e17 0%,#171321 54%,#100f18 100%);
    }
    [data-testid="stHeader"] { background:rgba(16,14,23,.72); }
    [data-testid="stSidebar"] { background:linear-gradient(180deg,#15111f 0%,#100e17 100%); border-right:1px solid var(--line); }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3 { color:#f7efff; letter-spacing:.02em; }
    [data-testid="stSidebar"] [role="radiogroup"] label { border-radius:12px; padding:.2rem .5rem; transition:background .2s ease,transform .2s ease; }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover { background:rgba(168,121,255,.12); transform:translateX(3px); }
    .block-container { padding-top:2.4rem; padding-bottom:6rem; max-width:1480px; }
    .main-header {
        font-size:clamp(2rem,4vw,3rem);
        font-weight: 700;
        letter-spacing:-.045em;
        color:#fbf8ff;
        margin-bottom:.35rem;
        text-shadow:0 0 34px rgba(168,121,255,.18);
    }
    .sub-header {
        font-size: 1rem;
        color:var(--muted);
        margin-bottom:1.7rem;
    }
    .metric-card {
        position:relative; overflow:hidden;
        background:linear-gradient(145deg,rgba(38,32,54,.96),rgba(24,22,35,.96));
        border:1px solid var(--line); border-radius:20px; padding:1.25rem 1.35rem;
        box-shadow:0 18px 45px rgba(0,0,0,.2),inset 0 1px rgba(255,255,255,.035);
        transition:transform .25s ease,border-color .25s ease,box-shadow .25s ease;
        animation:card-rise .55s both;
    }
    .metric-card:hover { transform:translateY(-4px); border-color:rgba(190,151,255,.48); box-shadow:0 20px 48px rgba(9,6,17,.45),0 0 24px rgba(140,82,220,.12); }
    .metric-card::after { content:""; position:absolute; top:-46px; right:-35px; width:115px; height:115px; background:radial-gradient(circle,rgba(168,121,255,.2),transparent 70%); pointer-events:none; }
    .metric-card h4 {
        margin: 0;
        font-size: 0.85rem;
        color:#bbb2d1;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .metric-card p {
        margin: 0.35rem 0 0 0;
        font-size:clamp(1.25rem,2vw,1.75rem);
        font-weight: 700;
        color:#fcfaff;
    }
    .metric-card h3 { color:#f6efff !important; }
    h1,h2,h3,h4,h5,h6,p,label { color:inherit; }
    h2,h3 { letter-spacing:-.025em; }
    [data-testid="stMetric"] { background:var(--panel); border:1px solid var(--line); padding:1rem 1.1rem; border-radius:17px; }
    [data-testid="stMetricLabel"] { color:#b9b0ce; }
    [data-testid="stMetricValue"] { color:#faf7ff; }
    [data-testid="stDataFrame"],[data-testid="stTable"] { border:1px solid var(--line); border-radius:16px; overflow:hidden; }
    [data-testid="stAlert"] { border-radius:16px; border:1px solid var(--line); background:rgba(41,33,57,.78); }
    [data-testid="stProgressBar"] > div > div { background:linear-gradient(90deg,#8955ec,#e18bdf); box-shadow:0 0 18px rgba(168,121,255,.4); }
    [data-testid="stTextInput"] input,[data-testid="stDateInput"] input,[data-testid="stNumberInput"] input,[data-testid="stTextArea"] textarea,[data-testid="stSelectbox"] [data-baseweb="select"] > div { background:rgba(25,22,36,.92); color:#f5f2ff; border-color:var(--line); border-radius:12px; }
    [data-testid="stTextInput"] input:focus,[data-testid="stTextArea"] textarea:focus { border-color:#ae82ff; box-shadow:0 0 0 1px #ae82ff; }
    .stButton > button,[data-testid="stFormSubmitButton"] button { border:1px solid rgba(194,162,255,.36); border-radius:13px; background:linear-gradient(135deg,#8152db,#a35fce); color:white; font-weight:650; box-shadow:0 8px 22px rgba(103,58,168,.22); transition:transform .18s ease,filter .18s ease,box-shadow .18s ease; }
    .stButton > button:hover,[data-testid="stFormSubmitButton"] button:hover { transform:translateY(-2px); filter:brightness(1.12); box-shadow:0 12px 28px rgba(145,89,223,.32); color:white; }
    .stButton > button:active { transform:scale(.96); }
    hr { border-color:var(--line); }
    code { color:#d9b7ff; background:rgba(168,121,255,.1); }
    .tag-completed {
        background-color:rgba(76,211,159,.16);
        color:#82f0c2;
        padding: 3px 8px;
        border-radius:999px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .tag-progress {
        background-color:rgba(255,204,105,.15);
        color:#ffd382;
        padding: 3px 8px;
        border-radius:999px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .tag-notstarted {
        background-color:rgba(174,164,201,.14);
        color:#c6bfd8;
        padding: 3px 8px;
        border-radius:999px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .st-key-floating_cat { position:fixed; right:max(22px,env(safe-area-inset-right)); bottom:max(22px,env(safe-area-inset-bottom)); z-index:9999; width:auto; }
    .st-key-floating_cat [data-testid="stPopover"] > button { width:72px; height:72px; padding:0; border-radius:50%; border:1px solid rgba(223,193,255,.75); background:radial-gradient(circle at 35% 25%,#bd8dff,#7044a9 62%,#37204d); color:#fff; font-size:2rem; box-shadow:0 0 0 7px rgba(157,98,225,.10),0 0 34px rgba(172,113,255,.48),0 16px 38px rgba(0,0,0,.45); animation:cat-float 3.6s ease-in-out infinite; }
    .st-key-floating_cat [data-testid="stPopover"] > button:hover { transform:translateY(-4px) scale(1.04); }
    .st-key-floating_cat [data-testid="stPopoverBody"] { width:min(360px,calc(100vw - 34px)); background:#1b1726; border:1px solid rgba(192,158,255,.3); border-radius:20px; box-shadow:0 24px 70px rgba(0,0,0,.6); }
    .cat-title { color:#f5eaff; font-size:1.1rem; font-weight:750; }
    .cat-subtitle { color:#bdb1d2; font-size:.86rem; }
    @keyframes card-rise { from { opacity:0; transform:translateY(9px); } to { opacity:1; transform:translateY(0); } }
    @keyframes cat-float { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-7px); } }
    @media (max-width:700px) { .block-container { padding-left:1rem; padding-right:1rem; } .st-key-floating_cat [data-testid="stPopover"] > button { width:62px; height:62px; } }
    @media (prefers-reduced-motion:reduce) { *,*::before,*::after { animation-duration:.01ms !important; transition-duration:.01ms !important; } }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# DATA HANDLERS & DEFAULTS
# ==========================================
DEFAULT_SCHEMAS = {
    "semesters.csv": [
        "semester",
        "academic_year",
        "year_of_study",
        "status",
        "total_credits",
        "remarks",
    ],
    "courses.csv": [
        "semester",
        "course_code",
        "course_title",
        "credits",
        "syllabus_topics",
        "status",
    ],
    "calendar.csv": [
        "event_id",
        "title",
        "event_type",
        "start_date",
        "end_date",
        "semester",
        "academic_year",
        "notes",
    ],
    "assessments.csv": [
        "assessment_id",
        "semester",
        "course_code",
        "assessment_type",
        "due_date",
        "max_marks",
        "weightage_percent",
        "status",
    ],
    "scores.csv": [
        "semester",
        "course_code",
        "course_title",
        "credits",
        "score_obtained",
        "max_score",
        "grade",
    ],
    "plan_checklist.csv": [
        "item_id",
        "category",
        "task",
        "target_date",
        "status",
        "notes",
    ],
    "university_syllabus.csv": [
        "programme_name",
        "regulation",
        "degree",
        "department",
        "total_credits_required",
        "syllabus_source_url",
        "overview",
    ],
}


def load_csv(filename: str) -> pd.DataFrame:
    client = get_supabase_client()
    if client:
        dataset = filename.removesuffix(".csv")
        try:
            response = (
                client.table("degree_os_data")
                .select("rows")
                .eq("dataset", dataset)
                .limit(1)
                .execute()
            )
            if response.data:
                return normalize_dataset(
                    filename, pd.DataFrame(response.data[0].get("rows") or [])
                )
            # Keep local CSVs available as the initial data source until imported.
        except Exception as e:
            st.error(f"Supabase read failed for `{dataset}`: {e}")
            return pd.DataFrame(columns=DEFAULT_SCHEMAS.get(filename, []))

    file_path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(file_path):
        return pd.DataFrame(columns=DEFAULT_SCHEMAS.get(filename, []))
    try:
        df = pd.read_csv(file_path)
        return normalize_dataset(filename, df)
    except Exception as e:
        st.warning(f"Unable to parse `{filename}`: {e}")
        return pd.DataFrame(columns=DEFAULT_SCHEMAS.get(filename, []))


def save_csv(filename: str, df: pd.DataFrame) -> bool:
    client = get_supabase_client()
    if client:
        dataset = filename.removesuffix(".csv")
        # Convert pandas NaN/NaT and date values into JSON-safe values.
        records = df.astype(object).where(pd.notna(df), None).to_dict(orient="records")
        records = [
            {key: value.isoformat() if hasattr(value, "isoformat") else value for key, value in row.items()}
            for row in records
        ]
        try:
            client.table("degree_os_data").upsert(
                {"dataset": dataset, "rows": records}, on_conflict="dataset"
            ).execute()
            return True
        except Exception as e:
            st.error(f"Supabase save failed for `{dataset}`: {e}")
            return False

    file_path = os.path.join(DATA_DIR, filename)
    try:
        df.to_csv(file_path, index=False)
        return True
    except Exception as e:
        st.error(f"Error saving `{filename}`: {e}")
        return False


# ==========================================
# SIDEBAR NAVIGATION
# ==========================================
st.sidebar.markdown("### 🎓 Degree OS")
st.sidebar.caption("Engineering Degree Workspace")

menu_selection = st.sidebar.radio(
    "Go to",
    [
        "1. Dashboard",
        "2. Semesters 1-8",
        "3. Courses & Syllabus",
        "4. University Syllabus",
        "5. Academic / Leave Calendar",
        "6. Internal Assessments",
        "7. Status Tracker",
        "8. Scorecard",
        "9. Plan & Checklist",
        "10. Ask Degree AI",
        "11. Data Admin",
    ],
    index=0,
)

st.sidebar.divider()
st.sidebar.caption("System: Python + Streamlit + Supabase / CSV")
st.sidebar.caption(f"Data Folder: `{DATA_DIR}`")


# ==========================================
# 1. DASHBOARD
# ==========================================
if menu_selection == "1. Dashboard":
    st.markdown(
        "<div class='main-header'>Student Academic Dashboard</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div class='sub-header'>Executive overview of degree completion, milestones, and upcoming academic events.</div>",
        unsafe_allow_html=True,
    )

    sem_df = load_csv("semesters.csv")
    courses_df = load_csv("courses.csv")
    calendar_df = load_csv("calendar.csv")
    assessments_df = load_csv("assessments.csv")
    scores_df = load_csv("scores.csv")
    univ_df = load_csv("university_syllabus.csv")

    if (
        sem_df.empty
        or courses_df.empty
        or calendar_df.empty
        or assessments_df.empty
    ):
        st.warning(
            "Some data files are currently empty or missing. Visit **Data Admin** to verify CSV files."
        )

    # Determine current semester
    current_sem = "Semester 1"
    if not sem_df.empty and "status" in sem_df.columns:
        in_prog = sem_df[sem_df["status"].str.strip().str.lower() == "in progress"]
        if not in_prog.empty:
            current_sem = in_prog.iloc[0]["semester"]
        else:
            not_done = sem_df[
                sem_df["status"].str.strip().str.lower() != "completed"
            ]
            if not not_done.empty:
                current_sem = not_done.iloc[0]["semester"]
            elif len(sem_df) > 0:
                current_sem = sem_df.iloc[-1]["semester"]

    # Credits & completion
    total_req_credits = 160
    if not univ_df.empty and "total_credits_required" in univ_df.columns:
        try:
            total_req_credits = int(univ_df.iloc[0]["total_credits_required"])
        except (ValueError, TypeError):
            total_req_credits = 160

    completed_credits = 0
    if not courses_df.empty and "credits" in courses_df.columns:
        completed_courses = courses_df[
            courses_df["status"].str.strip().str.lower() == "completed"
        ]
        completed_credits = pd.to_numeric(
            completed_courses["credits"], errors="coerce"
        ).sum()

    deg_pct = (
        min(100.0, (completed_credits / total_req_credits) * 100)
        if total_req_credits > 0
        else 0.0
    )

    # Next Assessment
    next_asm_str = "None scheduled"
    if not assessments_df.empty and "due_date" in assessments_df.columns:
        today_str = date.today().strftime("%Y-%m-%d")
        upcoming_asm = assessments_df[
            (assessments_df["due_date"] >= today_str)
            & (assessments_df["status"].str.lower() != "completed")
        ].sort_values("due_date")
        if not upcoming_asm.empty:
            top_asm = upcoming_asm.iloc[0]
            next_asm_str = f"{top_asm['course_code']} ({top_asm['assessment_type']}) on {top_asm['due_date']}"

    # Next Holiday/Leave
    next_holiday_str = "None scheduled"
    if not calendar_df.empty and "start_date" in calendar_df.columns:
        today_str = date.today().strftime("%Y-%m-%d")
        upcoming_leaves = calendar_df[
            (
                calendar_df["event_type"].str.contains(
                    "Leave|Holiday", case=False, na=False
                )
            )
            & (calendar_df["start_date"] >= today_str)
        ].sort_values("start_date")
        if not upcoming_leaves.empty:
            top_h = upcoming_leaves.iloc[0]
            next_holiday_str = f"{top_h['title']} ({top_h['start_date']})"

    # Score summary
    score_summary_str = "N/A"
    if (
        not scores_df.empty
        and "score_obtained" in scores_df.columns
        and "max_score" in scores_df.columns
    ):
        obt = pd.to_numeric(scores_df["score_obtained"], errors="coerce").sum()
        mx = pd.to_numeric(scores_df["max_score"], errors="coerce").sum()
        if mx > 0:
            score_summary_str = f"{(obt / mx) * 100:.1f}% Avg"

    # Metrics Layout
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(
            f"""<div class='metric-card'>
            <h4>Active Semester</h4>
            <p>{current_sem}</p>
        </div>""",
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f"""<div class='metric-card'>
            <h4>Degree Progress</h4>
            <p>{deg_pct:.1f}%</p>
        </div>""",
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f"""<div class='metric-card'>
            <h4>Earned Credits</h4>
            <p>{int(completed_credits)} / {total_req_credits}</p>
        </div>""",
            unsafe_allow_html=True,
        )
    with col4:
        st.markdown(
            f"""<div class='metric-card'>
            <h4>Prototype Score</h4>
            <p>{score_summary_str}</p>
        </div>""",
            unsafe_allow_html=True,
        )

    st.write("")
    st.progress(deg_pct / 100.0)

    # Next items row
    c_left, c_right = st.columns(2)
    with c_left:
        st.info(f"📌 **Next Upcoming Assessment:** {next_asm_str}")
    with c_right:
        st.success(f"🌴 **Next Upcoming Holiday / Leave:** {next_holiday_str}")

    st.divider()

    # Active Semester Course Snapshot
    st.subheader(f"Current Semester Snapshot: {current_sem}")
    active_courses = courses_df[courses_df["semester"] == current_sem]
    if not active_courses.empty:
        st.dataframe(
            active_courses[
                ["course_code", "course_title", "credits", "status"]
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.caption(f"No courses mapped for {current_sem} yet.")


# ==========================================
# 2. SEMESTERS 1-8
# ==========================================
elif menu_selection == "2. Semesters 1-8":
    st.markdown(
        "<div class='main-header'>Semester Progression (Sem 1 to 8)</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div class='sub-header'>Eight-semester curriculum roadmap and structural overview.</div>",
        unsafe_allow_html=True,
    )

    sem_df = load_csv("semesters.csv")
    courses_df = load_csv("courses.csv")

    if sem_df.empty:
        st.warning("No semester data located in `data/semesters.csv`.")
    else:
        # Semester cards grid (2 rows of 4)
        for row_idx in range(2):
            cols = st.columns(4)
            for col_idx in range(4):
                sem_index = row_idx * 4 + col_idx
                if sem_index < len(sem_df):
                    row = sem_df.iloc[sem_index]
                    s_name = row.get("semester", f"Semester {sem_index+1}")
                    s_status = row.get("status", "Not Started")
                    s_year = row.get("year_of_study", "")
                    s_credits = row.get("total_credits", 20)

                    # Count courses in this semester
                    c_count = 0
                    if not courses_df.empty:
                        c_count = len(courses_df[courses_df["semester"] == s_name])

                    badge_class = (
                        "tag-completed"
                        if s_status == "Completed"
                        else "tag-progress"
                        if s_status == "In Progress"
                        else "tag-notstarted"
                    )

                    with cols[col_idx]:
                        st.markdown(
                            f"""
                            <div class='metric-card' style='margin-bottom: 1rem;'>
                                <h4>{s_year}</h4>
                                <h3 style='margin:0.2rem 0; font-size:1.15rem; color:#1E293B;'>{s_name}</h3>
                                <p style='font-size:0.85rem; color:#475569; margin: 0.2rem 0;'>Credits: {s_credits} | Courses: {c_count}</p>
                                <span class='{badge_class}'>{s_status}</span>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

        st.divider()
        st.subheader("Filter Semester Specifics")
        selected_sem = st.selectbox(
            "Select Semester to Inspect", sem_df["semester"].tolist()
        )

        filtered_sem_info = sem_df[sem_df["semester"] == selected_sem].iloc[0]
        col_a, col_b, col_c = st.columns(3)
        col_a.metric("Academic Year", filtered_sem_info.get("academic_year", "-"))
        col_b.metric("Year of Study", filtered_sem_info.get("year_of_study", "-"))
        col_c.metric("Semester Status", filtered_sem_info.get("status", "-"))

        st.write("#### Courses in " + selected_sem)
        if not courses_df.empty:
            sc = courses_df[courses_df["semester"] == selected_sem]
            if not sc.empty:
                st.dataframe(
                    sc[
                        [
                            "course_code",
                            "course_title",
                            "credits",
                            "syllabus_topics",
                            "status",
                        ]
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info(f"No courses assigned to {selected_sem}.")


# ==========================================
# 3. COURSES & SYLLABUS
# ==========================================
elif menu_selection == "3. Courses & Syllabus":
    st.markdown(
        "<div class='main-header'>Course Catalog & Syllabus Topics</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div class='sub-header'>Detailed course list, unit topics, credit distribution, and status.</div>",
        unsafe_allow_html=True,
    )

    courses_df = load_csv("courses.csv")
    st.caption(f"Reading courses from `{os.path.join(DATA_DIR, 'courses.csv')}`")
    if courses_df.empty:
        st.warning(
            f"File `{os.path.join(DATA_DIR, 'courses.csv')}` is missing or empty. Please check Data Admin."
        )
    else:
        # Filters
        sem_list = ["All"] + sorted(courses_df["semester"].dropna().unique().tolist())
        status_list = ["All"] + sorted(
            courses_df["status"].dropna().unique().tolist()
        )

        f_col1, f_col2, f_col3 = st.columns([1, 1, 2])
        with f_col1:
            filter_sem = st.selectbox("Semester", sem_list)
        with f_col2:
            filter_status = st.selectbox("Status", status_list)
        with f_col3:
            search_query = st.text_input(
                "Search Course Code / Title / Syllabus", ""
            )

        view_df = courses_df.copy()
        if filter_sem != "All":
            view_df = view_df[view_df["semester"] == filter_sem]
        if filter_status != "All":
            view_df = view_df[view_df["status"] == filter_status]
        if search_query.strip():
            q = search_query.lower()
            view_df = view_df[
                view_df["course_code"].astype(str).str.lower().str.contains(q)
                | view_df["course_title"]
                .astype(str)
                .str.lower()
                .str.contains(q)
                | view_df["syllabus_topics"]
                .astype(str)
                .str.lower()
                .str.contains(q)
            ]

        st.caption(f"Showing {len(view_df)} of {len(courses_df)} courses")
        st.dataframe(view_df, use_container_width=True, hide_index=True)


# ==========================================
# 4. UNIVERSITY SYLLABUS
# ==========================================
elif menu_selection == "4. University Syllabus":
    st.markdown(
        "<div class='main-header'>University Programme Syllabus</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div class='sub-header'>Programme level regulation overview, department information, and source repository.</div>",
        unsafe_allow_html=True,
    )

    univ_df = load_csv("university_syllabus.csv")
    if univ_df.empty:
        st.warning("`data/university_syllabus.csv` is empty or not found.")
    else:
        info = univ_df.iloc[0]

        c1, c2, c3 = st.columns(3)
        c1.metric("Degree", info.get("degree", "B.Tech"))
        c2.metric("Department", info.get("department", "CSE"))
        c3.metric(
            "Regulation / System",
            info.get("regulation", "CBCS"),
        )

        st.write("")
        st.markdown("#### Programme Scope & Description")
        st.write(info.get("overview", "No overview provided."))

        st.write("")
        st.markdown("#### Official University Reference Source")
        url_link = info.get("syllabus_source_url", "")
        if url_link:
            st.code(url_link, language="text")
            st.markdown(
                f"🔗 [Open Official University Syllabus Document]({url_link})"
            )
        else:
            st.info("No external syllabus URL defined.")


# ==========================================
# 5. ACADEMIC / LEAVE CALENDAR
# ==========================================
elif menu_selection == "5. Academic / Leave Calendar":
    st.markdown(
        "<div class='main-header'>Academic & Leave Calendar</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div class='sub-header'>Institutional schedule, internal exam dates, festival leaves, and term breaks.</div>",
        unsafe_allow_html=True,
    )

    cal_df = load_csv("calendar.csv")
    if cal_df.empty:
        st.warning("`data/calendar.csv` not found or empty.")
    else:
        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1:
            ay_options = ["All"] + sorted(
                cal_df["academic_year"].dropna().unique().tolist()
            )
            sel_ay = st.selectbox("Academic Year", ay_options)
        with col_f2:
            sem_options = ["All"] + sorted(
                cal_df["semester"].dropna().unique().tolist()
            )
            sel_sem = st.selectbox("Semester", sem_options)
        with col_f3:
            type_options = ["All"] + sorted(
                cal_df["event_type"].dropna().unique().tolist()
            )
            sel_type = st.selectbox("Event Category", type_options)

        f_cal = cal_df.copy()
        if sel_ay != "All":
            f_cal = f_cal[f_cal["academic_year"] == sel_ay]
        if sel_sem != "All":
            f_cal = f_cal[f_cal["semester"] == sel_sem]
        if sel_type != "All":
            f_cal = f_cal[f_cal["event_type"] == sel_type]

        st.dataframe(f_cal, use_container_width=True, hide_index=True)


# ==========================================
# 6. INTERNAL ASSESSMENTS
# ==========================================
elif menu_selection == "6. Internal Assessments":
    st.markdown(
        "<div class='main-header'>Internal Assessments Tracker</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div class='sub-header'>IA1, IA2, assignments, laboratory evaluations, project reviews, and examinations.</div>",
        unsafe_allow_html=True,
    )

    asm_df = load_csv("assessments.csv")
    if asm_df.empty:
        st.warning("No assessment records found in `data/assessments.csv`.")
    else:
        a_col1, a_col2 = st.columns(2)
        with a_col1:
            sem_filter = st.selectbox(
                "Filter Semester",
                ["All"] + sorted(asm_df["semester"].dropna().unique().tolist()),
            )
        with a_col2:
            type_filter = st.selectbox(
                "Assessment Type",
                ["All"]
                + sorted(asm_df["assessment_type"].dropna().unique().tolist()),
            )

        f_asm = asm_df.copy()
        if sem_filter != "All":
            f_asm = f_asm[f_asm["semester"] == sem_filter]
        if type_filter != "All":
            f_asm = f_asm[f_asm["assessment_type"] == type_filter]

        st.dataframe(f_asm, use_container_width=True, hide_index=True)


# ==========================================
# 7. STATUS TRACKER
# ==========================================
elif menu_selection == "7. Status Tracker":
    st.markdown(
        "<div class='main-header'>Degree Execution Status Tracker</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div class='sub-header'>Not Started / In Progress / Completed states across the entire 8-semester scope.</div>",
        unsafe_allow_html=True,
    )

    courses_df = load_csv("courses.csv")
    checklist_df = load_csv("plan_checklist.csv")

    if courses_df.empty:
        st.warning("Course data unavailable.")
    else:
        # Standardize strings
        status_series = courses_df["status"].fillna("Not Started").str.strip()
        comp_count = (
            status_series.str.lower() == "completed"
        ).sum()
        inprog_count = (
            status_series.str.lower() == "in progress"
        ).sum()
        notstart_count = (
            status_series.str.lower() == "not started"
        ).sum()
        total_courses = len(courses_df)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Courses", total_courses)
        m2.metric("Completed", comp_count)
        m3.metric("In Progress", inprog_count)
        m4.metric("Not Started", notstart_count)

        st.write("")
        st.subheader("Courses by Workflow Status")
        status_choice = st.radio(
            "Select Status Bucket",
            ["All", "In Progress", "Not Started", "Completed"],
            horizontal=True,
        )

        filtered_c = courses_df.copy()
        if status_choice != "All":
            filtered_c = filtered_c[
                filtered_c["status"].str.strip().str.lower()
                == status_choice.lower()
            ]

        st.dataframe(
            filtered_c[
                [
                    "semester",
                    "course_code",
                    "course_title",
                    "credits",
                    "status",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )


# ==========================================
# 8. SCORECARD
# ==========================================
elif menu_selection == "8. Scorecard":
    st.markdown(
        "<div class='main-header'>Academic Scorecard</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div class='sub-header'>Course grades, raw score evaluations, and prototype average calculation.</div>",
        unsafe_allow_html=True,
    )

    scores_df = load_csv("scores.csv")
    st.caption(f"Reading scores from `{os.path.join(DATA_DIR, 'scores.csv')}`")
    if scores_df.empty:
        st.warning(
            f"No records found in `{os.path.join(DATA_DIR, 'scores.csv')}`."
        )
    else:
        # Disclaimer regarding CGPA
        st.info(
            "ℹ️ **Regulatory Notice on CGPA:** University CGPA formulas vary across institutions "
            "(e.g., relative standard deviation scales, 10-point weighted grade systems). "
            "The calculation shown here is explicitly a **Prototype Simple Average Percentage**."
        )

        sem_list = ["All"] + sorted(
            scores_df["semester"].dropna().unique().tolist()
        )
        selected_sem = st.selectbox("Filter Scorecard by Semester", sem_list)

        filtered_scores = scores_df.copy()
        if selected_sem != "All":
            filtered_scores = filtered_scores[
                filtered_scores["semester"] == selected_sem
            ]

        # Calculate metrics
        num_courses = len(filtered_scores)
        obt_total = pd.to_numeric(
            filtered_scores["score_obtained"], errors="coerce"
        ).sum()
        max_total = pd.to_numeric(
            filtered_scores["max_score"], errors="coerce"
        ).sum()
        pct = (obt_total / max_total * 100) if max_total > 0 else 0.0

        sc1, sc2, sc3 = st.columns(3)
        sc1.metric("Evaluated Courses", num_courses)
        sc2.metric("Total Marks Obtained", f"{obt_total:.0f} / {max_total:.0f}")
        sc3.metric("Prototype Simple Average Marks %", f"{pct:.2f}%")

        st.write("")
        st.dataframe(filtered_scores, use_container_width=True, hide_index=True)


# ==========================================
# 9. PLAN & CHECKLIST
# ==========================================
elif menu_selection == "9. Plan & Checklist":
    st.markdown(
        "<div class='main-header'>Plan & Checklist</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div class='sub-header'>Personal action items, deliverables, and semester milestones stored in <code>data/plan_checklist.csv</code>.</div>",
        unsafe_allow_html=True,
    )

    checklist_df = load_csv("plan_checklist.csv")

    st.write("#### Add New Checklist Item")
    with st.form("add_checklist_form", clear_on_submit=True):
        c1, c2, c3 = st.columns([1, 2, 1])
        with c1:
            new_cat = st.selectbox(
                "Category",
                ["Academic", "Project", "Internship", "Administrative", "Exam"],
            )
        with c2:
            new_task = st.text_input("Task / Milestone", "")
        with c3:
            new_date = st.date_input("Target Date", value=date.today())

        c4, c5 = st.columns([1, 3])
        with c4:
            new_status = st.selectbox(
                "Status", ["Not Started", "In Progress", "Completed"]
            )
        with c5:
            new_notes = st.text_input("Notes / Reference", "")

        submitted = st.form_submit_button("Add Task")
        if submitted:
            if not new_task.strip():
                st.error("Task description cannot be empty.")
            else:
                new_id = f"CHK-{len(checklist_df) + 1:02d}"
                new_row = pd.DataFrame(
                    [
                        {
                            "item_id": new_id,
                            "category": new_cat,
                            "task": new_task.strip(),
                            "target_date": new_date.strftime("%Y-%m-%d"),
                            "status": new_status,
                            "notes": new_notes.strip(),
                        }
                    ]
                )
                updated_df = pd.concat([checklist_df, new_row], ignore_index=True)
                if save_csv("plan_checklist.csv", updated_df):
                    st.success(f"Added task {new_id} successfully!")
                    st.rerun()

    st.divider()
    st.write("#### Manage Checklist Tasks")
    if not checklist_df.empty:
        edited_checklist = st.data_editor(
            checklist_df,
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            key="checklist_editor",
        )
        if st.button("Save Changes to Checklist", type="primary"):
            if save_csv("plan_checklist.csv", edited_checklist):
                st.success("Checklist saved to `data/plan_checklist.csv`!")
                st.rerun()
    else:
        st.info("Checklist is empty. Add your first task using the form above.")


# ==========================================
# 10. ASK DEGREE AI
# ==========================================
elif menu_selection == "10. Ask Degree AI":
    st.markdown(
        "<div class='main-header'>Ask Degree AI Assistant</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div class='sub-header'>Ask about your courses, calendar, assessments, scores, and plan.</div>",
        unsafe_allow_html=True,
    )
    system_instruction = (
        "You are Degree AI. Answer only from the supplied degree data. Do not invent university rules, dates, "
        "marks, formulas or syllabus content. If the requested information is missing, say: I cannot verify "
        "that from the current Degree OS data."
    )
    missing_answer = "I cannot verify that from the current Degree OS data."
    ai_data = {
        "Semesters": load_csv("semesters.csv"),
        "Courses": load_csv("courses.csv"),
        "Calendar": load_csv("academic_calendar.csv"),
        "Assessments": load_csv("assessments.csv"),
        "Scores": load_csv("scores.csv"),
        "Plan": load_csv("plan_checklist.csv"),
    }
    ai_sources = [
        ("Semesters", "semesters.csv"),
        ("Courses", "courses.csv"),
        ("Calendar", "academic_calendar.csv"),
        ("Assessments", "assessments.csv"),
        ("Scores", "scores.csv"),
        ("Plan", "plan_checklist.csv"),
    ]
    context_string = "\n\n".join(
        f"{area} ({filename}): {ai_data[area].fillna('').to_json(orient='records', force_ascii=False)}"
        for area, filename in ai_sources
    )

    def answer_locally(question):
        import re

        q = question.lower().strip()
        if "semester" in q and "status" in q:
            match = re.search(r"(?:semester|sem)\s*(\d+)", q)
            frame = ai_data["Semesters"]
            if match and not frame.empty and {"semester", "status"}.issubset(frame.columns):
                target = match.group(1)
                values = frame["semester"].astype(str).str.extract(r"(\d+)")[0]
                rows = frame[values == target]
                if not rows.empty:
                    return f"Semester {target} status: {rows.iloc[0]['status']}.", ["Semesters"]
            return missing_answer, ["Semesters"]

        if "incomplete course" in q or "incomplete courses" in q:
            frame = ai_data["Courses"]
            if not frame.empty and {"course_code", "status"}.issubset(frame.columns):
                rows = frame[frame["status"].fillna("").astype(str).str.lower() != "completed"]
                if not rows.empty:
                    labels = []
                    for _, row in rows.iterrows():
                        title = row.get("course_title", row.get("course_name", ""))
                        labels.append(f"{row['course_code']} {title} ({row['status']})".strip())
                    return "Incomplete courses: " + "; ".join(labels) + ".", ["Courses"]
            return missing_answer, ["Courses"]

        if "next assessment" in q:
            frame = ai_data["Assessments"]
            date_col = "due_date" if "due_date" in frame.columns else "date" if "date" in frame.columns else None
            if not frame.empty and date_col:
                dates = pd.to_datetime(frame[date_col], errors="coerce")
                mask = dates.notna() & (dates.dt.date >= date.today())
                rows = frame[mask].copy()
                rows["_sort_date"] = dates[mask]
                if "status" in rows.columns:
                    rows = rows[rows["status"].fillna("").astype(str).str.lower() != "completed"]
                rows = rows.sort_values("_sort_date")
                if not rows.empty:
                    row = rows.iloc[0]
                    return f"Your next assessment is {row.get('assessment_type', 'Assessment')} for {row.get('course_code', 'your course')} on {row[date_col]}.", ["Assessments"]
            return missing_answer, ["Assessments"]

        if "next holiday" in q:
            frame = ai_data["Calendar"]
            if not frame.empty and {"event_type", "start_date"}.issubset(frame.columns):
                dates = pd.to_datetime(frame["start_date"], errors="coerce")
                holidays = frame["event_type"].fillna("").astype(str).str.contains("holiday|leave|break", case=False)
                mask = holidays & dates.notna() & (dates.dt.date >= date.today())
                rows = frame[mask].copy()
                rows["_sort_date"] = dates[mask]
                rows = rows.sort_values("_sort_date")
                if not rows.empty:
                    row = rows.iloc[0]
                    return f"Your next holiday or leave is {row.get('title', 'listed event')} on {row['start_date']}.", ["Calendar"]
            return missing_answer, ["Calendar"]

        if "syllabus" in q or "topics" in q:
            frame = ai_data["Courses"]
            title_col = "course_title" if "course_title" in frame.columns else "course_name" if "course_name" in frame.columns else None
            topics_col = "syllabus_topics" if "syllabus_topics" in frame.columns else "syllabus" if "syllabus" in frame.columns else None
            if not frame.empty and topics_col:
                mask = pd.Series(False, index=frame.index)
                if "course_code" in frame.columns:
                    mask |= frame["course_code"].fillna("").astype(str).str.lower().map(lambda value: bool(value) and value in q)
                if title_col:
                    mask |= frame[title_col].fillna("").astype(str).str.lower().map(lambda value: bool(value) and value in q)
                rows = frame[mask]
                if not rows.empty and pd.notna(rows.iloc[0][topics_col]):
                    row = rows.iloc[0]
                    return f"Syllabus topics for {row.get('course_code', 'course')}: {row[topics_col]}.", ["Courses"]
            return missing_answer, ["Courses"]

        if "checklist" in q or "task status" in q:
            frame = ai_data["Plan"]
            if not frame.empty and "status" in frame.columns:
                if "task" in frame.columns:
                    mask = frame["task"].fillna("").astype(str).str.lower().map(lambda task: bool(task) and task in q)
                    rows = frame[mask]
                else:
                    rows = frame.iloc[0:0]
                if not rows.empty:
                    row = rows.iloc[0]
                    return f"Checklist status for {row.get('task', 'the task')}: {row['status']}.", ["Plan"]
                counts = frame["status"].fillna("Unknown").astype(str).value_counts()
                summary = ", ".join(f"{status}: {count}" for status, count in counts.items())
                return f"Checklist status: {summary}.", ["Plan"]
            return missing_answer, ["Plan"]

        return missing_answer, []

    api_key = get_gemini_api_key()

    user_query = st.text_input(
        "Ask a question about your degree data:",
        placeholder="Try: incomplete courses, next assessment, next holiday, syllabus topics for CS101, semester 3 status, or checklist status",
    )
    if st.button("Ask Degree AI", type="primary"):
        if not user_query.strip():
            st.warning("Please enter a question.")
        elif api_key:
            try:
                with st.spinner("Checking your Degree OS data..."):
                    answer = generate_gemini_answer(
                        user_query, api_key, context_string, system_instruction
                    )
                st.markdown(answer)
                areas = [area for area, _ in ai_sources if not ai_data[area].empty]
                st.caption("Data areas used: " + (", ".join(areas) if areas else "None"))
            except Exception as error:
                st.error(f"Degree AI request failed: {error}")
        else:
            answer, areas = answer_locally(user_query)
            st.markdown(answer)
            st.caption("Data areas used: " + (", ".join(areas) if areas else "None"))


# ==========================================
# 11. DATA ADMIN
# ==========================================
elif menu_selection == "11. Data Admin":
    st.markdown(
        "<div class='main-header'>Data Admin & Editor</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div class='sub-header'>Directly edit, audit, and save core degree CSV datasets back to <code>/data</code>.</div>",
        unsafe_allow_html=True,
    )

    available_files = [
        "courses.csv",
        "semesters.csv",
        "calendar.csv",
        "assessments.csv",
        "scores.csv",
        "plan_checklist.csv",
        "university_syllabus.csv",
    ]

    supabase_client = get_supabase_client()
    supabase_connected = False
    if supabase_client:
        try:
            supabase_client.table("degree_os_data").select("dataset").limit(1).execute()
            supabase_connected = True
            st.success("Connected to Supabase. Save Changes writes to Supabase. Local CSV files can seed datasets that are not imported yet.")
        except Exception as e:
            st.error(f"Supabase settings are present, but the database check failed: {e}. Check the project URL and server-side service role key, and make sure `supabase/schema.sql` has been run in this project.")
    if supabase_connected:
        if st.button("Import all local CSV data into Supabase"):
            imported = 0
            for filename in available_files:
                local_path = os.path.join(DATA_DIR, filename)
                if os.path.exists(local_path):
                    try:
                        local_df = normalize_dataset(filename, pd.read_csv(local_path))
                        if save_csv(filename, local_df):
                            imported += 1
                    except Exception as e:
                        st.error(f"Could not import `{filename}`: {e}")
            st.success(f"Imported {imported} CSV datasets into Supabase.")
            st.rerun()
    elif not supabase_client:
        st.info("Supabase is not configured. Add `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` to `.env`. The app is using local CSV files.")

    selected_file = st.selectbox(
        "Select CSV Dataset to Edit",
        available_files,
    )

    st.caption(f"Target File: `{os.path.join('data', selected_file)}`")
    current_data = load_csv(selected_file)

    if current_data.empty:
        st.warning(
            f"`{selected_file}` is currently empty or does not exist on disk."
        )
        if st.button(f"Initialize Empty Schema for {selected_file}"):
            cols = DEFAULT_SCHEMAS.get(selected_file, ["id", "name"])
            blank_df = pd.DataFrame(columns=cols)
            save_csv(selected_file, blank_df)
            st.success(f"Initialized `{selected_file}` with schema.")
            st.rerun()

    # Editable Table
    edited_df = st.data_editor(
        current_data,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        key=f"editor_{selected_file}",
    )

    col_btn1 = st.columns([1])[0]
    with col_btn1:
        if st.button("Save Changes", type="primary"):
            if save_csv(selected_file, edited_df):
                st.success(f"Successfully saved updates to `data/{selected_file}`!")
                st.rerun()


# ==========================================
# FLOATING MISO STUDY CAT
# ==========================================
components.html(
    """
    <script>
    (() => {
      try {
        const host = window.parent;
        const doc = host.document;
        if (host.__degreeOsMagicInstalled) return;
        host.__degreeOsMagicInstalled = true;

        const style = doc.createElement("style");
        style.textContent = `
          .degree-magic-spark { position:fixed; z-index:9998; pointer-events:none; color:#e6c6ff;
            font:14px/1 Georgia,serif; text-shadow:0 0 9px #c08aff,0 0 18px #9d5cff;
            animation:degree-spark-drift .78s ease-out forwards; }
          @keyframes degree-spark-drift { 0% { opacity:0; transform:translate(-50%,-35%) scale(.35) rotate(0deg); }
            20% { opacity:1; } 100% { opacity:0; transform:translate(-50%,-34px) scale(1.3) rotate(65deg); } }
        `;
        doc.head.appendChild(style);
        let lastSpark = 0;
        const reduceMotion = host.matchMedia && host.matchMedia("(prefers-reduced-motion: reduce)").matches;
        doc.addEventListener("pointermove", (event) => {
          if (reduceMotion || event.pointerType === "touch" || Date.now() - lastSpark < 32) return;
          lastSpark = Date.now();
          const spark = doc.createElement("span");
          spark.className = "degree-magic-spark";
          spark.textContent = Math.random() > .55 ? "✦" : "✧";
          spark.style.left = `${event.clientX}px`;
          spark.style.top = `${event.clientY}px`;
          doc.body.appendChild(spark);
          host.setTimeout(() => spark.remove(), 850);
        }, { passive: true });

        doc.addEventListener("click", (event) => {
          if (!event.target.closest(".st-key-floating_cat [data-testid='stPopover'] > button")) return;
          try {
            const AudioContext = host.AudioContext || host.webkitAudioContext;
            if (!AudioContext) return;
            const audio = new AudioContext();
            const tone = audio.createOscillator();
            const purrWave = audio.createOscillator();
            const volume = audio.createGain();
            const wobble = audio.createGain();
            tone.type = "triangle";
            tone.frequency.value = 58;
            purrWave.type = "sine";
            purrWave.frequency.value = 24;
            volume.gain.value = .012;
            wobble.gain.value = .005;
            purrWave.connect(wobble);
            wobble.connect(volume.gain);
            tone.connect(volume);
            volume.connect(audio.destination);
            tone.start();
            purrWave.start();
            volume.gain.setTargetAtTime(.0001, audio.currentTime + .55, .12);
            tone.stop(audio.currentTime + 1.05);
            purrWave.stop(audio.currentTime + 1.05);
            host.setTimeout(() => audio.close(), 1300);
          } catch (_) {}
        }, true);
      } catch (_) {
        // The app styling and cat helper remain usable if the browser blocks iframe effects.
      }
    })();
    </script>
    """,
    height=0,
    scrolling=False,
)

if "miso_chat" not in st.session_state:
    st.session_state.miso_chat = []

with st.container(key="floating_cat"):
    with st.popover("🐈‍⬛", help="Ask Miso, your degree study cat"):
        st.markdown('<div class="cat-title">Miso’s Study Nook ✨</div>', unsafe_allow_html=True)
        st.markdown('<div class="cat-subtitle">A tiny purr-sonal assistant for your degree.</div>', unsafe_allow_html=True)
        with st.form("miso_question_form", clear_on_submit=True):
            miso_question = st.text_input(
                "Ask Miso",
                placeholder="What should I work on next?",
                label_visibility="collapsed",
            )
            miso_submit = st.form_submit_button("Ask Miso ✦", use_container_width=True)

        if miso_submit:
            if not miso_question.strip():
                st.info("Miso is listening. Type a question first.")
            else:
                st.session_state.miso_chat.append({"role": "user", "content": miso_question.strip()})
                gemini_key = get_gemini_api_key()
                if not gemini_key:
                    answer = "I’m ready to help! Add your Gemini key as `GEMINI_API_KEY` in `.env`, then restart Degree OS."
                else:
                    try:
                        with st.spinner("Miso is thinking and purring…"):
                            answer = generate_gemini_answer(
                                miso_question.strip(),
                                gemini_key,
                                degree_ai_context(),
                                "You are Miso, a cute and thoughtful cat study assistant. Answer only from the supplied Degree OS data. If the answer is not in the data, say you cannot verify it. Keep replies warm, concise, and useful for a student.",
                            )
                    except Exception as error:
                        answer = f"Miso had trouble reaching Gemini: {error}"
                st.session_state.miso_chat.append({"role": "assistant", "content": answer})

        if not st.session_state.miso_chat:
            st.caption("Psst… I can help with courses, deadlines, scores, and your checklist.")
        for message in st.session_state.miso_chat[-8:]:
            with st.chat_message(message["role"], avatar="🐈‍⬛" if message["role"] == "assistant" else "🧑‍🎓"):
                st.markdown(message["content"])
