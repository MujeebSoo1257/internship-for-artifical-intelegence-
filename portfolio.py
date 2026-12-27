import csv
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

# ========== APNA DATA YAHAN BADLEIN ==========
NAME = "Mujeeb ur Rehman"
ROLE = "Python Developer"
CITY = "Hyderabad, Sindh"
EMAIL = "mujeeb@example.com"
PHONE = "03196624036"
GITHUB = "https://github.com/mujeeburrehman"
LINKEDIN = "https://linkedin.com/in/mujeeburrehman"
ABOUT = ("Main Python developer hoon. Web apps, automation aur data analysis "
         "ke projects banata hoon jo asal masail hal karte hain.")
PHOTO = "yy.jpeg"  # apni tasveer app.py ke saath rakhein

SKILLS = {"Python": 90, "Streamlit": 85, "Pandas": 80, "SQL": 75,
          "Flask": 70, "Git": 75}

PROJECTS = [
    {"name": "Student Result System", "type": "Web app",
     "desc": "Students ke marks, grade aur report card manage karta hai.",
     "tech": "Python, Streamlit, SQLite", "link": GITHUB},
    {"name": "Sales Dashboard", "type": "Data",
     "desc": "Sales data ke charts aur monthly report.",
     "tech": "Pandas, Streamlit", "link": GITHUB},
    {"name": "File Organizer", "type": "Automation",
     "desc": "Folder ki files ko type ke hisaab se khud arrange karta hai.",
     "tech": "Python", "link": GITHUB},
]

EXPERIENCE = [
    ("2025 - ab tak", "Freelance Python Developer",
     "Clients ke liye automation scripts aur dashboards."),
    ("2024 - 2025", "Intern, Software House",
     "Flask APIs aur database par kaam kiya."),
]

EDUCATION = [
    ("2021 - 2025", "BS Computer Science", "University of Sindh, Jamshoro"),
    ("2019 - 2021", "Intermediate (Pre-Engineering)", "Board of Hyderabad"),
]
# =============================================

BASE = Path(__file__).parent
st.set_page_config(page_title=f"{NAME} | Portfolio", page_icon="💼", layout="wide")


def resume_text():
    lines = [NAME, ROLE, f"{CITY} | {EMAIL} | {PHONE}", "", ABOUT, "", "SKILLS",
             ", ".join(SKILLS), "", "EXPERIENCE"]
    lines += [f"{y}: {t} - {d}" for y, t, d in EXPERIENCE]
    lines += ["", "EDUCATION"] + [f"{y}: {t}, {d}" for y, t, d in EDUCATION]
    lines += ["", "PROJECTS"] + [f"{p['name']}: {p['desc']}" for p in PROJECTS]
    return "\n".join(lines)


with st.sidebar:
    if (BASE / PHOTO).exists():
        st.image(str(BASE / PHOTO))
    st.title(NAME)
    st.caption(f"{ROLE}, {CITY}")
    page = st.radio("Menu", ["Home", "Skills", "Projects", "Experience", "Contact"])
    st.link_button("GitHub", GITHUB, use_container_width=True)
    st.link_button("LinkedIn", LINKEDIN, use_container_width=True)
    st.download_button("Resume download karein", resume_text(),
                       "resume.txt", use_container_width=True)

if page == "Home":
    st.title(f"Assalam o Alaikum, main {NAME} hoon")
    st.subheader(ROLE)
    st.write(ABOUT)
    a, b, c = st.columns(3)
    a.metric("Projects", len(PROJECTS))
    b.metric("Skills", len(SKILLS))
    c.metric("Experience", len(EXPERIENCE))

elif page == "Skills":
    st.header("Skills")
    for skill, level in SKILLS.items():
        st.progress(level, text=f"{skill}: {level}%")
    st.bar_chart(pd.DataFrame({"Level": SKILLS}))

elif page == "Projects":
    st.header("Projects")
    kind = st.selectbox("Category", ["All"] + sorted({p["type"] for p in PROJECTS}))
    for p in PROJECTS:
        if kind in ("All", p["type"]):
            with st.container(border=True):
                st.subheader(p["name"])
                st.write(p["desc"])
                st.caption(p["tech"])
                st.link_button("Code dekhein", p["link"])

elif page == "Experience":
    for heading, items in (("Experience", EXPERIENCE), ("Education", EDUCATION)):
        st.header(heading)
        for years, title, detail in items:
            st.subheader(title)
            st.caption(years)
            st.write(detail)

else:
    st.header("Contact")
    st.write(f"Email: {EMAIL}")
    st.write(f"Phone: {PHONE}")
    with st.form("contact", clear_on_submit=False):
        name = st.text_input("Naam")
        email = st.text_input("Email")
        msg = st.text_area("Message")
        sent = st.form_submit_button("Message bhejein")
    if sent:
        if not (name.strip() and msg.strip()):
            st.error("Naam aur message likhein.")
        elif "@" not in email or "." not in email.split("@")[-1]:
            st.error("Sahi email likhein.")
        else:
            file = BASE / "messages.csv"
            new = not file.exists()
            # Excel formula injection se bachao
            safe = ["'" + v if v.startswith(("=", "+", "-", "@")) else v
                    for v in (name.strip(), email.strip(), msg.strip())]
            with file.open("a", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["time", "name", "email", "message"])
                w.writerow([datetime.now().isoformat(timespec="seconds"), *safe])
            st.success("Shukriya! Aap ka message save ho gaya.")