import streamlit as st
import PyPDF2
import json
import os
from dotenv import load_dotenv
from openai import OpenAI
import plotly.graph_objects as go
import io

# -----------------------------
# Load API key
# -----------------------------
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# -----------------------------
# AI Function
# -----------------------------
def ask_ai(prompt):
    r = client.chat.completions.create(
        model="gpt-4o-mini",
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": prompt}]
    )
    return r.choices[0].message.content

# -----------------------------
# PDF Extractor
# -----------------------------
def extract_pdf(file):
    reader = PyPDF2.PdfReader(file)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text
    return text

# -----------------------------
# UI Setup
# -----------------------------
st.set_page_config(page_title="Resume Scanner", layout="wide")

left, right = st.columns([1, 1])

# -----------------------------
# LEFT SIDE
# -----------------------------
with left:
    st.subheader("Upload Resume")

    resume_file = st.file_uploader("PDF resume", type=["pdf"])

    job_role = st.text_input(
        "Target job role:",
        placeholder="e.g. Data Scientist"
    )

    job_desc = st.text_area(
        "Paste Job Description (optional):",
        height=130
    )

    scan_btn = st.button("Scan Resume", use_container_width=True)

# -----------------------------
# RIGHT SIDE
# -----------------------------
with right:
    if scan_btn:

        if not resume_file:
            st.error("Please upload a PDF resume!")

        elif not job_role:
            st.error("Please enter target job role!")

        else:
            with st.spinner("Scanning resume..."):

                # Extract text
                resume_text = extract_pdf(resume_file)

                # Prompt
                prompt = (
                    "You are an ATS and HR expert. "
                    "Analyze resume for role: " + job_role +
                    " Resume text: " + resume_text[:3000] +
                    " Return JSON with keys: "
                    "ats_score, overall_rating, strengths (list of 3), "
                    "weaknesses (list of 3), missing_keywords (list of 5), "
                    "improvement_tips (list of 3), summary (2 sentences)"
                )

                # AI response
                ai_response = ask_ai(prompt)

                try:
                    result = json.loads(ai_response)

                    # -----------------------------
                    # SCORE + COLOR
                    # -----------------------------
                    score = result["ats_score"]

                    if score >= 75:
                        color = "green"
                    elif score >= 50:
                        color = "orange"
                    else:
                        color = "red"

                    # -----------------------------
                    # GAUGE CHART (PLOTLY)
                    # -----------------------------
                    fig = go.Figure(go.Indicator(
                        mode="gauge+number",
                        value=score,
                        title={'text': "ATS Score"},
                        gauge={
                            'axis': {'range': [0, 100]},
                            'bar': {'color': color},
                            'steps': [
                                {'range': [0, 50], 'color': "#ef4444"},
                                {'range': [50, 75], 'color': "#f59e0b"},
                                {'range': [75, 100], 'color': "#22c55e"},
                            ]
                        }
                    ))

                    st.plotly_chart(fig, use_container_width=True)

                    # -----------------------------
                    # SCORE CARD
                    # -----------------------------
                    st.markdown(
                        "<div style='text-align:center;padding:20px;"
                        "background:#1a1a2e;border-radius:12px;"
                        "border:2px solid " + color + "'>"
                        "<h1 style='color:" + color + ";font-size:64px'>"
                        + str(score) +
                        "</h1>"
                        "<p>ATS Score / 100</p>"
                        "<p>" + result["overall_rating"] + "</p></div>",
                        unsafe_allow_html=True
                    )

                    st.info(result["summary"])

                    # -----------------------------
                    # DETAILS
                    # -----------------------------
                    c1, c2 = st.columns(2)

                    with c1:
                        st.success("Strengths")
                        for s in result["strengths"]:
                            st.write("- " + s)

                        st.error("Weaknesses")
                        for w in result["weaknesses"]:
                            st.write("- " + w)

                    with c2:
                        st.warning("Missing Keywords")
                        for k in result["missing_keywords"]:
                            st.write("- " + k)

                        st.info("Improvement Tips")
                        for t in result["improvement_tips"]:
                            st.write("- " + t)

                except Exception:
                    st.error("AI did not return valid JSON")
                    st.code(ai_response)