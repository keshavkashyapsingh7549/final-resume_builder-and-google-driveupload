import streamlit as st
from groq import Groq
from config import GROQ_API_KEY, MODEL_NAME
from drive_uploader import upload_pdf

from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer


# -------- INIT --------

client = Groq(api_key=GROQ_API_KEY)

st.set_page_config(
    page_title="Resume Agent",
    page_icon="🤖",
    layout="wide"
)

# -------- UI STYLE (Professional) --------

st.markdown("""
<style>
.main {
    background: linear-gradient(180deg,#0f172a,#020617);
}
.header {
    background: linear-gradient(90deg,#2563eb,#7c3aed);
    padding:20px;
    border-radius:16px;
    color:white;
    text-align:center;
    font-size:26px;
    font-weight:700;
    margin-bottom:18px;
}
.card {
    background:#020617;
    border:1px solid #1e293b;
    padding:18px;
    border-radius:16px;
}
.stButton>button {
    width:100%;
    border-radius:12px;
    height:46px;
    font-weight:600;
}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="header">🤖 AI Chat Resume Generator</div>', unsafe_allow_html=True)


# -------- SESSION --------

if "msgs" not in st.session_state:
    st.session_state.msgs = [{
        "role": "system",
        "content": """
You are a resume agent.
Ask one question at a time and collect resume data.

Ask about:
name, role, summary, skills, education,
projects, experience, certifications,
achievements, contact.

Do NOT generate resume yet.
When data complete say exactly: RESUME_READY
"""
    }]


# -------- CHAT --------

st.markdown('<div class="card">', unsafe_allow_html=True)

for m in st.session_state.msgs[1:]:
    with st.chat_message(m["role"]):
        st.write(m["content"])

user_input = st.chat_input("Type your answer...")

if user_input:
    st.session_state.msgs.append({"role": "user", "content": user_input})

    with st.chat_message("user"):
        st.write(user_input)

    with st.spinner("Thinking..."):
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=st.session_state.msgs[-14:],
            temperature=0.3
        )
        reply = resp.choices[0].message.content

    reply = reply.replace("RESUME_READY", "").strip()

    st.session_state.msgs.append({"role": "assistant", "content": reply})

    with st.chat_message("assistant"):
        st.write(reply)

st.markdown('</div>', unsafe_allow_html=True)


# -------- GENERATE RESUME --------

st.divider()

if st.button("📄 Generate Resume"):

    convo = "\n".join(
        m["content"]
        for m in st.session_state.msgs
        if m["role"] != "system"
    )

    prompt = """
Generate a clean ATS resume ONLY.
No intro text.
No explanation.
No markdown symbols.

Sections order:

Name
Contact
Summary
Skills
Education
Projects
Experience
Certifications
Achievements
"""

    with st.spinner("Building resume..."):
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": prompt + "\n\n" + convo}],
            temperature=0.2
        )

    resume_text = resp.choices[0].message.content

    st.subheader("Preview")
    st.text_area("", resume_text, height=420)

    # -------- PDF STYLE --------

    DARK_BLUE = HexColor("#0b2e8a")

    name_style = ParagraphStyle(
        name="Name",
        fontSize=22,          # SAME
        alignment=TA_CENTER,
        textColor=DARK_BLUE,
        spaceAfter=10
    )

    heading_style = ParagraphStyle(
        name="Heading",
        fontSize=13,          # SAME
        textColor=DARK_BLUE,
        spaceAfter=2,
        spaceBefore=8
    )

    # 👇 ONLY CHANGE — slightly smaller body font
    body_style = ParagraphStyle(
        name="Body",
        fontSize=11,
        leading=13
    )

    pdf_file = "resume.pdf"

    doc = SimpleDocTemplate(
        pdf_file,
        pagesize=A4,
        leftMargin=55,
        rightMargin=55,
        topMargin=45,
        bottomMargin=45
    )

    story = []
    lines = [l.strip() for l in resume_text.split("\n") if l.strip()]

    if not lines:
        st.error("Resume text empty")
        st.stop()

    # ---- NAME ----
    story.append(Paragraph(f"<b>{lines[0]}</b>", name_style))
    i = 1

    # ---- CONTACT ----
    while i < len(lines) and any(k in lines[i].lower() for k in ["email","phone","linkedin","github","city"]):
        story.append(Paragraph(lines[i], body_style))
        i += 1

    story.append(Spacer(1,6))

    headings = [
        "summary","skills","education",
        "projects","experience",
        "certifications","achievements"
    ]

    for line in lines[i:]:

        low = line.lower().replace(":", "").strip()

        if any(low.startswith(h) for h in headings):
            story.append(Paragraph(f"<b>{line.upper()}</b>", heading_style))
        else:
            story.append(Paragraph(line, body_style))

    doc.build(story)

    # -------- DOWNLOAD --------

    with open(pdf_file, "rb") as f:
        st.download_button(
            "⬇ Download PDF",
            data=f,
            file_name="resume.pdf",
            use_container_width=True
        )

    # -------- GOOGLE DRIVE --------

    with st.spinner("Uploading to Google Drive..."):
        link = upload_pdf(pdf_file, "chat_resume.pdf")

    st.success("Uploaded ✅")
    st.code(link)
