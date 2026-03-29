import streamlit as st
import sqlite3
import pandas as pd
import hashlib
from datetime import datetime, date

# -------------------------------
# Page Config
# -------------------------------
st.set_page_config(
    page_title="Enterprise Real Time Employee Payroll Processing System",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -------------------------------
# LIGHT THEME STYLES
# -------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=DM+Mono:wght@400;500&display=swap');

*, *::before, *::after { box-sizing: border-box; }

html, body, .stApp {
    background: #f5f7fa !important;
    color: #1a1d23 !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}

#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 2rem 2.5rem !important; max-width: 1100px !important; }

/* ===== SIDEBAR ===== */
section[data-testid="stSidebar"] {
    background: #ffffff !important;
    border-right: 1.5px solid #e8ecf0 !important;
    box-shadow: 2px 0 16px rgba(0,0,0,0.05) !important;
}
section[data-testid="stSidebar"] * {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    color: #374151 !important;
}
section[data-testid="stSidebar"] .stSelectbox label {
    font-size: 11px !important;
    text-transform: uppercase !important;
    letter-spacing: 1px !important;
    color: #9ca3af !important;
    font-weight: 600 !important;
}

/* ===== INPUTS ===== */
.stTextInput input, .stNumberInput input {
    background: #ffffff !important;
    border: 1.5px solid #e5e7eb !important;
    border-radius: 10px !important;
    color: #111827 !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 14px !important;
    transition: all 0.2s !important;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04) !important;
}
.stTextInput input:focus, .stNumberInput input:focus {
    border-color: #6366f1 !important;
    box-shadow: 0 0 0 3px rgba(99,102,241,0.12) !important;
}
.stTextInput label, .stNumberInput label, .stSelectbox label {
    color: #6b7280 !important;
    font-size: 12px !important;
    font-weight: 600 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.7px !important;
}

/* ===== SELECTBOX ===== */
div[data-baseweb="select"] > div {
    background: #ffffff !important;
    border: 1.5px solid #e5e7eb !important;
    border-radius: 10px !important;
    box-shadow: 0 1px 3px rgba(0,0,0,0.04) !important;
}

/* ===== BUTTONS ===== */
.stButton > button {
    background: linear-gradient(135deg, #6366f1, #8b5cf6) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 14px !important;
    font-weight: 700 !important;
    height: 44px !important;
    letter-spacing: 0.2px !important;
    box-shadow: 0 4px 14px rgba(99,102,241,0.35) !important;
    transition: all 0.2s ease !important;
}
.stButton > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 20px rgba(99,102,241,0.45) !important;
}
.delete-btn .stButton > button {
    background: linear-gradient(135deg, #ef4444, #f97316) !important;
    box-shadow: 0 4px 14px rgba(239,68,68,0.3) !important;
}

/* ===== DATAFRAME ===== */
[data-testid="stDataFrameContainer"] {
    border: 1.5px solid #e8ecf0 !important;
    border-radius: 14px !important;
    overflow: hidden !important;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04) !important;
}

hr { border: none; border-top: 1.5px solid #e8ecf0; margin: 1.5rem 0; }
div[data-testid="stNotification"] { border-radius: 10px !important; }
</style>
""", unsafe_allow_html=True)


# --------------------------------
# Database
# --------------------------------
@st.cache_resource
def get_connection():
    conn = sqlite3.connect("employees.db", check_same_thread=False)
    return conn

conn = get_connection()
c = conn.cursor()

# Users table for auth
c.execute("""CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password TEXT NOT NULL,
    full_name TEXT,
    created_at TEXT)""")

# Employees table
c.execute("""CREATE TABLE IF NOT EXISTS employees (
    emp_id TEXT PRIMARY KEY, name TEXT, department TEXT,
    designation TEXT, basic REAL, join_date TEXT,
    dob TEXT, gender TEXT)""")
conn.commit()

# Migrate existing employees table if needed
existing_cols = [r[1] for r in c.execute("PRAGMA table_info(employees)")]
for col, typ in [("department","TEXT"),("designation","TEXT"),("join_date","TEXT"),("dob","TEXT"),("gender","TEXT")]:
    if col not in existing_cols:
        c.execute(f"ALTER TABLE employees ADD COLUMN {col} {typ}")
conn.commit()


# --------------------------------
# Auth Helpers
# --------------------------------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(username, password, full_name):
    try:
        c.execute("INSERT INTO users VALUES (?,?,?,?)",
                  (username.strip().lower(), hash_password(password), full_name.strip(), str(datetime.today().date())))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def login_user(username, password):
    c.execute("SELECT * FROM users WHERE username=? AND password=?",
              (username.strip().lower(), hash_password(password)))
    return c.fetchone()

def get_user_info(username):
    c.execute("SELECT full_name FROM users WHERE username=?", (username,))
    row = c.fetchone()
    return row[0] if row else username


# --------------------------------
# Age Validation Helper
# --------------------------------
def calculate_age(dob):
    """Calculate age from date of birth. Returns age in years."""
    today = date.today()
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    return age


# --------------------------------
# DB Functions
# --------------------------------
def add_employee(emp_id, name, dept, desig, basic, join_date, dob, gender):
    try:
        c.execute("INSERT INTO employees VALUES (?,?,?,?,?,?,?,?)",
                  (emp_id, name, dept, desig, basic, join_date, dob, gender))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def get_employees():
    c.execute("SELECT * FROM employees")
    return c.fetchall()

def search_employee(emp_id):
    c.execute("SELECT * FROM employees WHERE emp_id=?", (emp_id,))
    return c.fetchone()

def delete_employee(emp_id):
    c.execute("DELETE FROM employees WHERE emp_id=?", (emp_id,))
    conn.commit()
    return c.rowcount

def update_employee(emp_id, name, dept, desig, basic, dob, gender):
    c.execute("UPDATE employees SET name=?,department=?,designation=?,basic=?,dob=?,gender=? WHERE emp_id=?",
              (name, dept, desig, basic, dob, gender, emp_id))
    conn.commit()

def calculate_salary(basic, leaves):
    hra=round(0.20*basic,2); da=round(0.10*basic,2); med=round(0.05*basic,2)
    gross=round(basic+hra+da+med,2)
    tax=round(0.05*gross,2) if gross>25000 else 0
    pf=round(0.12*basic,2); extra=max(0,leaves-2)
    ld=round(extra*(basic/30),2); total_ded=round(tax+pf+ld,2)
    return {"basic":basic,"hra":hra,"da":da,"medical":med,"gross":gross,
            "tax":tax,"pf":pf,"leave_deduction":ld,"total_deductions":total_ded,
            "net":round(gross-total_ded,2),"extra_leaves":extra}

DEPTS = ["Engineering","Sales","Marketing","HR","Finance","Operations","Design","Product","Other"]
GENDERS = ["Male", "Female", "Non-binary", "Prefer not to say"]


# --------------------------------
# UI Helpers
# --------------------------------
def page_header(icon, title, sub):
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:16px;margin-bottom:2rem;padding-bottom:1.2rem;border-bottom:2px solid #ede9fe">
      <div style="width:50px;height:50px;border-radius:14px;background:linear-gradient(135deg,#6366f1,#8b5cf6);
                  display:flex;align-items:center;justify-content:center;font-size:24px;
                  box-shadow:0 4px 14px rgba(99,102,241,0.3)">{icon}</div>
      <div>
        <div style="font-size:23px;font-weight:800;color:#111827;letter-spacing:-0.5px">{title}</div>
        <div style="font-size:13px;color:#9ca3af;margin-top:2px">{sub}</div>
      </div>
    </div>""", unsafe_allow_html=True)

def kpi(label, val, sub, bar_color):
    return f"""<div style="background:#fff;border:1.5px solid #e8ecf0;border-radius:16px;padding:22px 24px;
                position:relative;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,0.05)">
      <div style="position:absolute;top:0;left:0;right:0;height:3px;background:{bar_color};border-radius:16px 16px 0 0"></div>
      <div style="font-size:11px;text-transform:uppercase;letter-spacing:1px;color:#9ca3af;font-weight:600;margin-bottom:8px">{label}</div>
      <div style="font-size:26px;font-weight:800;color:#111827;font-family:'DM Mono',monospace;letter-spacing:-0.5px">{val}</div>
      <div style="font-size:12px;color:#9ca3af;margin-top:5px">{sub}</div></div>"""

def form_wrap(title):
    st.markdown(f"""<div style="background:#ffffff;border:1.5px solid #e8ecf0;border-radius:18px;
        padding:28px 32px;box-shadow:0 2px 12px rgba(0,0,0,0.05);margin-bottom:1.5rem">
      <div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:1px;color:#9ca3af;
                  margin-bottom:20px;padding-bottom:12px;border-bottom:1.5px solid #f3f4f6">{title}</div>""",
        unsafe_allow_html=True)


# ================================
# AUTH PAGES
# ================================
def show_auth_page():
    st.markdown("""
    <div style="max-width:480px;margin:60px auto 0">
      <div style="text-align:center;margin-bottom:2.5rem">
        <div style="width:64px;height:64px;border-radius:18px;background:linear-gradient(135deg,#6366f1,#8b5cf6);
                    display:flex;align-items:center;justify-content:center;font-size:32px;
                    box-shadow:0 8px 24px rgba(99,102,241,0.35);margin:0 auto 16px">🏢</div>
        <div style="font-size:22px;font-weight:800;color:#111827;letter-spacing:-0.5px;line-height:1.3">Enterprise Real Time Employee</div>
        <div style="font-size:22px;font-weight:800;color:#6366f1;letter-spacing:-0.5px;line-height:1.3">Payroll Processing System</div>
        <div style="font-size:11px;color:#9ca3af;text-transform:uppercase;letter-spacing:2px;font-weight:600;margin-top:6px">Secure · Scalable · Real-Time</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["🔐 Login", "📝 Register"])

    with tab1:
        st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
        username = st.text_input("Username", placeholder="Enter your username", key="login_user")
        password = st.text_input("Password", type="password", placeholder="Enter your password", key="login_pass")
        if st.button("🔐 Sign In", use_container_width=True, key="login_btn"):
            if not username or not password:
                st.warning("⚠️ Please fill in all fields.")
            else:
                user = login_user(username, password)
                if user:
                    st.session_state["logged_in"] = True
                    st.session_state["username"] = username.strip().lower()
                    st.rerun()
                else:
                    st.error("❌ Invalid username or password.")

    with tab2:
        st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
        full_name = st.text_input("Full Name", placeholder="e.g. Ravi Kumar", key="reg_name")
        col1, col2 = st.columns(2)
        with col1:
            new_user = st.text_input("Username", placeholder="Choose a username", key="reg_user")
        with col2:
            new_pass = st.text_input("Password", type="password", placeholder="Create a password", key="reg_pass")
        confirm_pass = st.text_input("Confirm Password", type="password", placeholder="Re-enter password", key="reg_confirm")
        if st.button("📝 Create Account", use_container_width=True, key="reg_btn"):
            if not full_name or not new_user or not new_pass or not confirm_pass:
                st.warning("⚠️ Please fill in all fields.")
            elif len(new_pass) < 6:
                st.warning("⚠️ Password must be at least 6 characters.")
            elif new_pass != confirm_pass:
                st.error("❌ Passwords do not match.")
            elif register_user(new_user, new_pass, full_name):
                st.success("✅ Account created! Please switch to the Login tab to sign in.")
            else:
                st.error(f"❌ Username **{new_user}** is already taken.")


# ================================
# SESSION STATE INIT
# ================================
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if not st.session_state["logged_in"]:
    show_auth_page()
    st.stop()


# ================================
# MAIN APP (authenticated)
# ================================

# --------------------------------
# Sidebar
# --------------------------------
with st.sidebar:
    username = st.session_state.get("username", "")
    display_name = get_user_info(username)

    st.markdown(f"""
    <div style="padding:1.5rem 1rem 1.2rem;border-bottom:1.5px solid #f0f2f5;margin-bottom:1rem">
      <div style="display:flex;align-items:center;gap:10px">
        <div style="width:40px;height:40px;border-radius:12px;background:linear-gradient(135deg,#6366f1,#8b5cf6);
                    display:flex;align-items:center;justify-content:center;font-size:20px;
                    box-shadow:0 4px 12px rgba(99,102,241,0.3)">🏢</div>
        <div>
          <div style="font-size:11px;font-weight:800;color:#111827;letter-spacing:-0.2px;line-height:1.3">Enterprise Real Time Employee Payroll Processing System</div>
          <div style="font-size:9px;color:#9ca3af;text-transform:uppercase;letter-spacing:1px;font-weight:600">Secure · Real-Time</div>
        </div>
      </div>
      <div style="margin-top:14px;padding:10px 14px;background:#f5f3ff;border-radius:10px;border:1.5px solid #ede9fe">
        <div style="font-size:10px;text-transform:uppercase;letter-spacing:1px;color:#7c3aed;font-weight:700">Logged in as</div>
        <div style="font-size:13px;font-weight:700;color:#6366f1;margin-top:2px">{display_name}</div>
      </div>
    </div>""", unsafe_allow_html=True)

    menu = st.selectbox("Navigation", [
        "🏠 Dashboard","👤 Add Employee","🗂️ Employee Directory",
        "🔧 Edit Employee","🚮 Remove Employee","📄 Generate Payslip"])

    employees = get_employees()
    total_emp = len(employees)
    total_payroll = sum(float(e[4] or 0) for e in employees) if employees else 0

    st.markdown(f"""
    <div style="margin-top:1.5rem">
      <div style="background:#f5f3ff;border:1.5px solid #ddd6fe;border-radius:14px;padding:16px 18px;margin-bottom:10px">
        <div style="font-size:10px;text-transform:uppercase;letter-spacing:1px;color:#7c3aed;font-weight:700;margin-bottom:4px">Total Employees</div>
        <div style="font-size:28px;font-weight:800;color:#6366f1;font-family:'DM Mono',monospace">{total_emp}</div>
      </div>
      <div style="background:#f0fdf4;border:1.5px solid #bbf7d0;border-radius:14px;padding:16px 18px">
        <div style="font-size:10px;text-transform:uppercase;letter-spacing:1px;color:#15803d;font-weight:700;margin-bottom:4px">Monthly Basic</div>
        <div style="font-size:22px;font-weight:800;color:#059669;font-family:'DM Mono',monospace">₹{total_payroll:,.0f}</div>
      </div>
    </div>""", unsafe_allow_html=True)

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state["logged_in"] = False
        st.session_state["username"] = ""
        st.rerun()


# ===================================
# DASHBOARD
# ===================================
if menu == "🏠 Dashboard":
    page_header("🏠", "Dashboard", "Live overview of your workforce and payroll")
    employees = get_employees()

    if employees:
        basics = [float(e[4] or 0) for e in employees]
        c1, c2, c3 = st.columns(3)
        with c1: st.markdown(kpi("Total Employees", len(employees), "Active headcount", "linear-gradient(90deg,#6366f1,#8b5cf6)"), unsafe_allow_html=True)
        with c2: st.markdown(kpi("Monthly Payroll", f"₹{sum(basics):,.0f}", "Basic salary total", "linear-gradient(90deg,#059669,#10b981)"), unsafe_allow_html=True)
        with c3: st.markdown(kpi("Avg Basic Salary", f"₹{(sum(basics)/len(basics)):,.0f}", f"Min ₹{min(basics):,.0f} · Max ₹{max(basics):,.0f}", "linear-gradient(90deg,#f59e0b,#f97316)"), unsafe_allow_html=True)

        st.markdown("<div style='height:1.5rem'></div>", unsafe_allow_html=True)

        depts = {}
        for e in employees:
            d = e[2] or "Unassigned"; depts[d] = depts.get(d,0)+1

        st.markdown("<div style='font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:1px;color:#9ca3af;margin-bottom:12px'>🏢 Departments</div>", unsafe_allow_html=True)
        dept_colors = ["#6366f1","#059669","#f59e0b","#ef4444","#06b6d4","#ec4899"]
        dcols = st.columns(min(len(depts), 4))
        for i,(dept,cnt) in enumerate(depts.items()):
            with dcols[i%4]:
                st.markdown(f"""<div style="background:#fff;border:1.5px solid #e8ecf0;border-radius:14px;
                    padding:18px 20px;border-left:4px solid {dept_colors[i%len(dept_colors)]};
                    box-shadow:0 2px 8px rgba(0,0,0,0.04)">
                  <div style="font-size:11px;text-transform:uppercase;letter-spacing:1px;color:#9ca3af;font-weight:600;margin-bottom:6px">{dept}</div>
                  <div style="font-size:24px;font-weight:800;color:#111827">{cnt}</div>
                  <div style="font-size:12px;color:#9ca3af">employee{"s" if cnt>1 else ""}</div>
                </div>""", unsafe_allow_html=True)

        st.markdown("<hr>", unsafe_allow_html=True)
        st.markdown("<div style='font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:1px;color:#9ca3af;margin-bottom:12px'>👥 Recent Employees</div>", unsafe_allow_html=True)
        df = pd.DataFrame(employees[-5:], columns=["ID","Name","Department","Designation","Basic (₹)","Join Date","DOB","Gender"])
        df = df.fillna("").astype({"ID":str,"Name":str,"Department":str,"Designation":str,"Join Date":str,"DOB":str,"Gender":str})
        df["Basic (₹)"] = df["Basic (₹)"].apply(lambda x: f"₹{float(x or 0):,.0f}")
        st.dataframe(df[["ID","Name","Department","Designation","Basic (₹)","Join Date"]], use_container_width=True, hide_index=True)
    else:
        st.markdown("""<div style="text-align:center;padding:80px 20px">
          <div style="font-size:60px;margin-bottom:16px">👥</div>
          <div style="font-size:20px;font-weight:700;color:#374151;margin-bottom:8px">No Employees Yet</div>
          <div style="font-size:14px;color:#9ca3af">Add your first employee to get started</div>
        </div>""", unsafe_allow_html=True)


# ===================================
# ADD EMPLOYEE
# ===================================
elif menu == "👤 Add Employee":
    page_header("👤", "Add Employee", "Register a new employee in the system")
    form_wrap("Employee Information")

    col1, col2 = st.columns(2)
    with col1: emp_id = st.text_input("Employee ID", placeholder="e.g. EMP001")
    with col2: name = st.text_input("Full Name", placeholder="e.g. Vishnu Sharma")

    col3, col4 = st.columns(2)
    with col3: department = st.selectbox("Department", DEPTS)
    with col4: designation = st.text_input("Designation", placeholder="e.g. Software Engineer")

    col5, col6 = st.columns(2)
    with col5: basic = st.number_input("Basic Salary (₹)", min_value=0.0, step=1000.0, format="%.2f")
    with col6: join_date = st.date_input("Joining Date", value=datetime.today())

    col7, col8 = st.columns(2)
    with col7:
        dob = st.date_input("Date of Birth", value=datetime(1995, 1, 1), min_value=datetime(1940,1,1), max_value=datetime.today())
        # Real-time age validation feedback
        age = calculate_age(dob)
        if age < 18:
            st.markdown(f"""
            <div style="background:#fff5f5;border:1.5px solid #fecaca;border-radius:10px;
                padding:10px 14px;margin-top:6px;display:flex;align-items:center;gap:8px">
              <span style="font-size:16px">🚫</span>
              <div>
                <div style="font-size:12px;font-weight:700;color:#ef4444">Minimum Age Required: 18 years</div>
                <div style="font-size:11px;color:#9ca3af;margin-top:2px">Current age: <strong>{age} year{"s" if age != 1 else ""}</strong> — Employee must be at least 18 years old.</div>
              </div>
            </div>""", unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div style="background:#f0fdf4;border:1.5px solid #bbf7d0;border-radius:10px;
                padding:10px 14px;margin-top:6px;display:flex;align-items:center;gap:8px">
              <span style="font-size:16px">✅</span>
              <div style="font-size:12px;font-weight:700;color:#059669">Age verified: {age} years old</div>
            </div>""", unsafe_allow_html=True)
    with col8: gender = st.selectbox("Gender", GENDERS)

    st.markdown("</div>", unsafe_allow_html=True)

    if st.button("👤 Add Employee", use_container_width=True):
        if not emp_id.strip() or not name.strip():
            st.warning("⚠️ Employee ID and Name are required.")
        elif basic <= 0:
            st.warning("⚠️ Please enter a valid basic salary.")
        elif age < 18:
            st.error(f"❌ Cannot add employee. Minimum age required is **18 years**. This employee is only **{age} year{'s' if age != 1 else ''} old**.")
        elif add_employee(emp_id.strip().upper(), name.strip(), department, designation.strip(), basic,
                          str(join_date), str(dob), gender):
            st.success(f"✅ **{name}** added successfully with ID `{emp_id.upper()}`")
            st.balloons()
        else:
            st.error(f"❌ Employee ID **{emp_id.upper()}** already exists.")


# ===================================
# EMPLOYEE DIRECTORY
# ===================================
elif menu == "🗂️ Employee Directory":
    page_header("🗂️", "Employee Directory", "View and search all registered employees")
    employees = get_employees()

    if employees:
        search = st.text_input("🔍 Search by name, ID or department", placeholder="Type to filter...")
        df = pd.DataFrame(employees, columns=["ID","Name","Department","Designation","Basic (₹)","Join Date","DOB","Gender"])
        df = df.fillna("").astype({"ID":str,"Name":str,"Department":str,"Designation":str,"Join Date":str,"DOB":str,"Gender":str})
        if search:
            mask = df.apply(lambda row: search.lower() in row.astype(str).str.lower().to_string(), axis=1)
            df = df[mask]
        df_d = df.copy()
        df_d["Basic (₹)"] = df_d["Basic (₹)"].apply(lambda x: f"₹{float(x or 0):,.2f}")
        st.dataframe(df_d, use_container_width=True, hide_index=True)
        st.markdown(f"<p style='font-size:12px;color:#9ca3af;margin-top:8px'>Showing {len(df)} of {len(employees)} employees</p>", unsafe_allow_html=True)
        st.download_button("⬇️ Export CSV", data=df.to_csv(index=False).encode("utf-8"), file_name="employees.csv", mime="text/csv")
    else:
        st.markdown("""<div style="text-align:center;padding:80px 20px">
          <div style="font-size:60px;margin-bottom:16px">🗂️</div>
          <div style="font-size:20px;font-weight:700;color:#374151;margin-bottom:8px">No Employees Found</div>
          <div style="font-size:14px;color:#9ca3af">Add employees first to view the directory</div>
        </div>""", unsafe_allow_html=True)


# ===================================
# EDIT EMPLOYEE
# ===================================
elif menu == "🔧 Edit Employee":
    page_header("🔧", "Edit Employee", "Update employee details")
    emp_id = st.text_input("Enter Employee ID to Edit", placeholder="e.g. EMP001")

    if emp_id:
        emp = search_employee(emp_id.strip().upper())
        if emp:
            form_wrap("Update Information")
            col1,col2 = st.columns(2)
            with col1: new_name = st.text_input("Full Name", value=emp[1])
            with col2:
                idx = DEPTS.index(emp[2]) if emp[2] in DEPTS else len(DEPTS)-1
                new_dept = st.selectbox("Department", DEPTS, index=idx)
            col3,col4 = st.columns(2)
            with col3: new_desig = st.text_input("Designation", value=emp[3] or "")
            with col4: new_basic = st.number_input("Basic Salary (₹)", value=float(emp[4] or 0), step=1000.0)
            col5, col6 = st.columns(2)
            with col5:
                try:
                    dob_val = datetime.strptime(emp[6], "%Y-%m-%d").date() if emp[6] else datetime(1995,1,1).date()
                except:
                    dob_val = datetime(1995,1,1).date()
                new_dob = st.date_input("Date of Birth", value=dob_val, min_value=datetime(1940,1,1), max_value=datetime.today())
                # Age validation on edit too
                edit_age = calculate_age(new_dob)
                if edit_age < 18:
                    st.markdown(f"""
                    <div style="background:#fff5f5;border:1.5px solid #fecaca;border-radius:10px;
                        padding:10px 14px;margin-top:6px;display:flex;align-items:center;gap:8px">
                      <span style="font-size:16px">🚫</span>
                      <div>
                        <div style="font-size:12px;font-weight:700;color:#ef4444">Minimum Age Required: 18 years</div>
                        <div style="font-size:11px;color:#9ca3af;margin-top:2px">Current age: <strong>{edit_age} year{"s" if edit_age != 1 else ""}</strong></div>
                      </div>
                    </div>""", unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                    <div style="background:#f0fdf4;border:1.5px solid #bbf7d0;border-radius:10px;
                        padding:10px 14px;margin-top:6px;display:flex;align-items:center;gap:8px">
                      <span style="font-size:16px">✅</span>
                      <div style="font-size:12px;font-weight:700;color:#059669">Age verified: {edit_age} years old</div>
                    </div>""", unsafe_allow_html=True)
            with col6:
                g_idx = GENDERS.index(emp[7]) if emp[7] in GENDERS else 0
                new_gender = st.selectbox("Gender", GENDERS, index=g_idx)
            st.markdown("</div>", unsafe_allow_html=True)
            if st.button("💾 Save Changes", use_container_width=True):
                if edit_age < 18:
                    st.error(f"❌ Cannot save. Minimum age required is **18 years**. This employee is only **{edit_age} year{'s' if edit_age != 1 else ''} old**.")
                else:
                    update_employee(emp_id.upper(), new_name, new_dept, new_desig, new_basic, str(new_dob), new_gender)
                    st.success("✅ Employee updated successfully!")
        else:
            st.error(f"❌ No employee found with ID **{emp_id.upper()}**")


# ===================================
# REMOVE EMPLOYEE
# ===================================
elif menu == "🚮 Remove Employee":
    page_header("🚮", "Remove Employee", "Permanently delete an employee record")
    emp_id = st.text_input("Employee ID", placeholder="e.g. EMP001")

    if emp_id:
        emp = search_employee(emp_id.strip().upper())
        if emp:
            st.markdown(f"""
            <div style="background:#fff5f5;border:1.5px solid #fecaca;border-radius:16px;padding:24px 28px;margin-bottom:1.5rem">
              <div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:1px;color:#ef4444;margin-bottom:14px">⚠️ Confirm Deletion</div>
              <div style="font-size:17px;font-weight:800;color:#111827;margin-bottom:4px">{emp[1]}</div>
              <div style="font-size:13px;color:#6b7280;margin-bottom:4px">{emp[2] or ""} · {emp[3] or "N/A"}</div>
              <div style="font-size:13px;color:#6b7280">Basic Salary: <span style="font-weight:700;color:#111827">₹{float(emp[4] or 0):,.2f}</span></div>
              <div style="font-size:12px;color:#ef4444;margin-top:14px;font-weight:600">This action is permanent and cannot be undone.</div>
            </div>""", unsafe_allow_html=True)
            st.markdown('<div class="delete-btn">', unsafe_allow_html=True)
            if st.button("🚮 Confirm Delete", use_container_width=True):
                delete_employee(emp_id.upper())
                st.success(f"✅ Employee **{emp[1]}** removed.")
            st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.error(f"❌ No employee found with ID **{emp_id.upper()}**")


# ===================================
# GENERATE PAYSLIP
# ===================================
elif menu == "📄 Generate Payslip":
    page_header("📄", "Generate Payslip", "Calculate and preview detailed salary breakdown")

    col1, col2, col3 = st.columns([2,1,1])
    with col1: emp_id = st.text_input("Employee ID", placeholder="e.g. EMP001")
    with col2: leaves = st.number_input("Leaves Taken", min_value=0, max_value=30, value=0)
    with col3: month = st.selectbox("Month", ["January","February","March","April","May","June",
        "July","August","September","October","November","December"], index=datetime.today().month-1)
    year = datetime.today().year

    if st.button("📄 Generate Payslip", use_container_width=True):
        emp = search_employee(emp_id.strip().upper()) if emp_id.strip() else None
        if emp:
            s = calculate_salary(float(emp[4] or 0), leaves)
            leave_note = f"2 paid · {s['extra_leaves']} extra deducted" if s['extra_leaves'] > 0 else "2 paid days included"
            desig = emp[3] or emp[2] or "—"
            gt = datetime.now().strftime("%d %b %Y, %I:%M %p")

            html = (
                '<div style="background:#fff;border:1.5px solid #e8ecf0;border-radius:20px;overflow:hidden;'
                'max-width:640px;margin:0 auto;box-shadow:0 8px 40px rgba(99,102,241,0.12);font-family:Plus Jakarta Sans,sans-serif">'

                # ---- Header ----
                '<div style="background:linear-gradient(135deg,#6366f1 0%,#8b5cf6 60%,#06b6d4 100%);padding:30px 34px 26px">'
                '<div style="font-size:10px;text-transform:uppercase;letter-spacing:2.5px;color:rgba(255,255,255,0.6);margin-bottom:6px">Enterprise Payroll Processing System · Salary Statement</div>'
                f'<div style="font-size:28px;font-weight:800;color:#fff;letter-spacing:-0.5px;margin-bottom:18px">{emp[1]}</div>'
                '<div style="display:flex;gap:26px;flex-wrap:wrap">'
                f'<div><div style="font-size:10px;letter-spacing:1px;color:rgba(255,255,255,0.55);text-transform:uppercase">Employee ID</div><div style="font-size:13px;font-weight:700;color:#fff;margin-top:2px">{emp[0]}</div></div>'
                f'<div><div style="font-size:10px;letter-spacing:1px;color:rgba(255,255,255,0.55);text-transform:uppercase">Designation</div><div style="font-size:13px;font-weight:700;color:#fff;margin-top:2px">{desig}</div></div>'
                f'<div><div style="font-size:10px;letter-spacing:1px;color:rgba(255,255,255,0.55);text-transform:uppercase">Pay Period</div><div style="font-size:13px;font-weight:700;color:#fff;margin-top:2px">{month} {year}</div></div>'
                f'<div><div style="font-size:10px;letter-spacing:1px;color:rgba(255,255,255,0.55);text-transform:uppercase">Leaves</div><div style="font-size:13px;font-weight:700;color:#fff;margin-top:2px">{leaves} days</div></div>'
                '</div></div>'

                # ---- Body ----
                '<div style="padding:26px 34px">'

                # Earnings label
                '<div style="font-size:10px;text-transform:uppercase;letter-spacing:1.5px;font-weight:700;'
                'color:#9ca3af;margin-bottom:12px;padding-bottom:8px;border-bottom:1.5px solid #f3f4f6">Earnings</div>'

                f'<div style="display:flex;justify-content:space-between;padding:9px 0;border-bottom:1px solid #f9fafb">'
                f'<span style="font-size:13px;color:#6b7280">Basic Salary</span>'
                f'<span style="font-size:13px;font-weight:700;color:#059669;font-family:DM Mono,monospace">₹{s["basic"]:,.2f}</span></div>'

                f'<div style="display:flex;justify-content:space-between;padding:9px 0;border-bottom:1px solid #f9fafb">'
                f'<span style="font-size:13px;color:#6b7280">HRA — House Rent Allowance (20%)</span>'
                f'<span style="font-size:13px;font-weight:700;color:#059669;font-family:DM Mono,monospace">₹{s["hra"]:,.2f}</span></div>'

                f'<div style="display:flex;justify-content:space-between;padding:9px 0;border-bottom:1px solid #f9fafb">'
                f'<span style="font-size:13px;color:#6b7280">DA — Dearness Allowance (10%)</span>'
                f'<span style="font-size:13px;font-weight:700;color:#059669;font-family:DM Mono,monospace">₹{s["da"]:,.2f}</span></div>'

                f'<div style="display:flex;justify-content:space-between;padding:9px 0;border-bottom:1px solid #f9fafb">'
                f'<span style="font-size:13px;color:#6b7280">Medical Allowance (5%)</span>'
                f'<span style="font-size:13px;font-weight:700;color:#059669;font-family:DM Mono,monospace">₹{s["medical"]:,.2f}</span></div>'

                f'<div style="display:flex;justify-content:space-between;align-items:center;'
                f'padding:10px 14px;background:#f5f3ff;border-radius:10px;margin-top:8px">'
                f'<span style="font-size:13px;font-weight:700;color:#4c1d95">Gross Salary</span>'
                f'<span style="font-size:15px;font-weight:800;color:#6366f1;font-family:DM Mono,monospace">₹{s["gross"]:,.2f}</span></div>'

                # Deductions label
                '<div style="font-size:10px;text-transform:uppercase;letter-spacing:1.5px;font-weight:700;'
                'color:#9ca3af;margin:20px 0 12px;padding-bottom:8px;border-bottom:1.5px solid #f3f4f6">Deductions</div>'

                f'<div style="display:flex;justify-content:space-between;padding:9px 0;border-bottom:1px solid #f9fafb">'
                f'<span style="font-size:13px;color:#6b7280">Income Tax (5% on gross &gt;₹25,000)</span>'
                f'<span style="font-size:13px;font-weight:700;color:#ef4444;font-family:DM Mono,monospace">−₹{s["tax"]:,.2f}</span></div>'

                f'<div style="display:flex;justify-content:space-between;padding:9px 0;border-bottom:1px solid #f9fafb">'
                f'<span style="font-size:13px;color:#6b7280">Provident Fund (12% of basic)</span>'
                f'<span style="font-size:13px;font-weight:700;color:#ef4444;font-family:DM Mono,monospace">−₹{s["pf"]:,.2f}</span></div>'

                f'<div style="display:flex;justify-content:space-between;padding:9px 0;border-bottom:1px solid #f9fafb">'
                f'<span style="font-size:13px;color:#6b7280">Leave Deduction — {s["extra_leaves"]} extra day(s) ({leave_note})</span>'
                f'<span style="font-size:13px;font-weight:700;color:#ef4444;font-family:DM Mono,monospace">−₹{s["leave_deduction"]:,.2f}</span></div>'

                f'<div style="display:flex;justify-content:space-between;align-items:center;'
                f'padding:10px 14px;background:#fff5f5;border-radius:10px;margin-top:8px">'
                f'<span style="font-size:13px;font-weight:700;color:#7f1d1d">Total Deductions</span>'
                f'<span style="font-size:15px;font-weight:800;color:#ef4444;font-family:DM Mono,monospace">−₹{s["total_deductions"]:,.2f}</span></div>'

                # Net salary
                f'<div style="margin-top:20px;padding:22px 26px;'
                f'background:linear-gradient(135deg,#f0fdf4,#ecfdf5);border:2px solid #6ee7b7;'
                f'border-radius:14px;display:flex;justify-content:space-between;align-items:center">'
                f'<div>'
                f'<div style="font-size:10px;text-transform:uppercase;letter-spacing:1.5px;font-weight:700;color:#059669;margin-bottom:4px">Net Take-Home Salary</div>'
                f'<div style="font-size:12px;color:#6b7280">{month} {year} · After all deductions</div>'
                f'</div>'
                f'<div style="font-size:32px;font-weight:800;color:#059669;font-family:DM Mono,monospace;letter-spacing:-1px">₹{s["net"]:,.2f}</div>'
                f'</div></div>'

                # Footer
                f'<div style="padding:14px 34px;background:#f9fafb;border-top:1.5px solid #f3f4f6;'
                f'display:flex;justify-content:space-between;align-items:center">'
                f'<span style="font-size:11px;color:#9ca3af">Generated: {gt}</span>'
                f'<span style="font-size:11px;color:#9ca3af">Enterprise Payroll Processing System · Confidential</span>'
                f'</div></div>'
            )
            st.markdown(html, unsafe_allow_html=True)
        else:
            if emp_id: st.error(f"❌ No employee found with ID **{emp_id.upper()}**")
            else: st.warning("⚠️ Please enter an Employee ID.")
