import streamlit as st
import pandas as pd
from sqlalchemy import Column, Integer, String, Date, create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from datetime import datetime, date

# --- DATABASE SETUP ---
Base = declarative_base()
class Student(Base):
    __tablename__ = 'students'
    id = Column(Integer, primary_key=True)
    name = Column(String)
    grade = Column(String)
    gender = Column(String)
    dob = Column(Date)

engine = create_engine('sqlite:///school.db')
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
session = Session()

# --- UTILS ---
def parse_myanmar_date(date_str):
    """စာသားကို Date object ပြောင်းရန် (Support: DD-MM-YYYY, DD/MM/YYYY, DD.MM.YYYY)"""
    if not date_str: return None
    for fmt in ('%d-%m-%Y', '%d/%m/%Y', '%d.%m.%Y'):
        try:
            return datetime.strptime(date_str.strip(), fmt).date()
        except ValueError:
            continue
    return None

def calculate_age(dob, ref_date):
    if not dob or not ref_date: return 0
    age = ref_date.year - dob.year - ((ref_date.month, ref_date.day) < (dob.month, dob.day))
    return age

# --- UI CONFIG (MOBILE FRIENDLY & DARK GREEN THEME) ---
st.set_page_config(page_title="School Data System", layout="wide")
st.markdown("""
    <style>
    /* Mobile Responsiveness */
    @media (max-width: 640px) {
        .main .block-container { padding: 10px !important; }
        h1 { font-size: 22px !important; }
        h3 { font-size: 18px !important; }
        .stTable { font-size: 12px !important; }
    }

    .stApp { background-color: #002b1a; color: white; }
    [data-testid="stSidebar"] { background-color: #003d25; }
    
    /* Table Styling */
    .stTable { overflow-x: auto !important; display: block !important; }
    table { width: 100% !important; background-color: white !important; color: black !important; border-collapse: collapse !important; border-radius: 5px !important; }
    th { background-color: #004d31 !important; color: white !important; padding: 10px !important; border: 1px solid #333 !important; }
    td { border: 1px solid #ddd !important; padding: 8px !important; text-align: center !important; }

    /* Button Styling (Flask Style) */
    .stButton>button { 
        width: 100% !important; 
        background-color: #005c3c !important; 
        color: white !important; 
        border: none !important;
        border-bottom: 4px solid #001a10 !important;
        font-weight: bold !important;
        padding: 10px !important;
    }
    .stButton>button:active { transform: translateY(2px) !important; border-bottom: none !important; }
    
    h1, h2, h3 { color: #00ff88 !important; }
    .stTextInput>div>div>input { background-color: #f0f2f6 !important; }
    </style>
    """, unsafe_allow_html=True)

# --- NAVIGATION ---
st.sidebar.title("School App Menu")
menu = ["Data Entry", "Ages Summary", "Grade-wise Details", "Age Calculator"]
choice = st.sidebar.radio("သွားလိုသည့်ကဏ္ဍ ရွေးချယ်ပါ", menu)

# --- PAGE 1: DATA ENTRY ---
if choice == "Data Entry":
    st.header("ကျောင်းသားအသစ် စာရင်းသွင်းရန်")
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("📝 Manual Entry")
        with st.form("manual_entry", clear_on_submit=True):
            name = st.text_input("အမည်")
            grade = st.text_input("အတန်း (KG, Grade 1 စသဖြင့်)")
            gender = st.selectbox("ကျား/မ", ["ကျား", "မ"])
            dob_input = st.text_input("မွေးသက္ကရာဇ် (DD-MM-YYYY)", placeholder="ဥပမာ- 15-06-2015")
            
            if st.form_submit_button("သိမ်းဆည်းမည်"):
                dob_date = parse_myanmar_date(dob_input)
                if name and grade and dob_date:
                    new_s = Student(name=name.strip(), grade=grade.strip().upper(), gender=gender, dob=dob_date)
                    session.add(new_s)
                    session.commit()
                    st.success(f"{name} ကို စာရင်းသွင်းပြီးပါပြီ")
                else:
                    st.error("အချက်အလက်မှားယွင်းနေပါသည်။ (ရက်စွဲကို 01-01-2015 ပုံစံမျိုး ရိုက်ပါ)")

    with col2:
        st.subheader("📊 Excel Import")
        uploaded_file = st.file_uploader("Excel ဖိုင်တင်ရန် (.xlsx)", type=["xlsx"])
        if uploaded_file:
            df = pd.read_excel(uploaded_file)
            for _, row in df.iterrows():
                new_s = Student(name=row['name'], grade=str(row['grade']).strip().upper(), gender=row['gender'], dob=pd.to_datetime(row['dob']).date())
                session.add(new_s)
            session.commit()
            st.success("Excel မှ ဒေတာများ Import အောင်မြင်ပါသည်")

    st.divider()
    if st.button("🗑️ ဒေတာအားလုံးဖျက်ရန် (Delete All Data)"):
        session.query(Student).delete()
        session.commit()
        st.rerun()

# --- PAGE 2: AGES SUMMARY ---
elif choice == "Ages Summary":
    st.header("အသက်အလိုက် အကျဉ်းချုပ်")
    ref_input = st.text_input("သတ်မှတ်ရက်စွဲ (DD-MM-YYYY)", value="01-06-2026")
    ref_date = parse_myanmar_date(ref_input)
    
    if ref_date:
        data = session.query(Student).all()
        age_list = [calculate_age(s.dob, ref_date) for s in data]
        filtered_ages = [a for a in age_list if 5 <= a <= 18]
        if filtered_ages:
            summary_df = pd.Series(filtered_ages).value_counts().sort_index().reset_index()
            summary_df.columns = ["အသက် (နှစ်)", "ဦးရေ (စုစုပေါင်း)"]
            st.table(summary_df)
        else:
            st.info("ဒေတာမရှိသေးပါ။")

# --- PAGE 3: GRADE-WISE DETAILS ---
elif choice == "Grade-wise Details":
    st.header("အတန်းအလိုက် အသေးစိတ်")
    ref_input = st.text_input("တွက်ချက်မည့် ရက်စွဲ (DD-MM-YYYY)", value="01-06-2026")
    ref_date = parse_myanmar_date(ref_input)
    
    if ref_date:
        data = session.query(Student).all()
        if data:
            all_grades = list(set([s.grade for s in data]))
            # KG ကို ထိပ်ဆုံးပို့ပြီး ကျန်တာကို အစဉ်လိုက်စီခြင်း
            grades = sorted(all_grades, key=lambda x: (x != 'KG', x))
            
            for g in grades:
                st.markdown(f"### 📍 {g}")
                g_students = [s for s in data if s.grade == g]
                l_col, r_col = st.columns([1.2, 2.3])
                
                with l_col:
                    st.write("📊 Matrix (ကျား/မ/စု)")
                    stats = {}
                    for s in g_students:
                        age = calculate_age(s.dob, ref_date)
                        if age not in stats: stats[age] = {"ကျား": 0, "မ": 0}
                        stats[age][s.gender] += 1
                    
                    matrix_rows = []
                    for a in sorted(stats.keys()):
                        m, f = stats[a]["ကျား"], stats[a]["မ"]
                        matrix_rows.append({"အသက်": f"{a} နှစ်", "ကျား": m, "မ": f, "စုစုပေါင်း": m+f})
                    st.table(pd.DataFrame(matrix_rows))

                with r_col:
                    st.write("📋 ကျောင်းသားအမည်စာရင်း")
                    details = [{"စဉ်": i, "အမည်": s.name, "ကျား/မ": s.gender, "အသက်": f"{calculate_age(s.dob, ref_date)} နှစ်", "မွေးရက်": s.dob.strftime('%d-%m-%Y')} for i, s in enumerate(g_students, 1)]
                    st.table(pd.DataFrame(details))
                st.markdown("---")
        else:
            st.info("ဒေတာမရှိသေးပါ။")

# --- PAGE 4: AGE CALCULATOR ---
else:
    st.header("Manual Age Calculator")
    colA, colB = st.columns(2)
    with colA: dob_txt = st.text_input("မွေးသက္ကရာဇ် ရိုက်ထည့်ပါ (DD-MM-YYYY)", placeholder="15-06-2015")
    with colB: today_txt = st.text_input("နှိုင်းယှဉ်မည့်ရက် (Today Date)", value=datetime.now().strftime('%d-%m-%Y'))
    
    if dob_txt and today_txt:
        d1, d2 = parse_myanmar_date(dob_txt), parse_myanmar_date(today_txt)
        if d1 and d2:
            res = calculate_age(d1, d2)
            st.markdown(f"<h1 style='text-align: center; color: #00ff88; padding: 20px;'>ရလဒ် - {res} နှစ်</h1>", unsafe_allow_html=True)
        else:
            st.warning("ရက်စွဲပုံစံ မှားယွင်းနေပါသည်။ (ဥပမာ- 01-01-2015 ပုံစံမျိုး ရိုက်ပါ)")