import streamlit as st
import requests
from PyPDF2 import PdfReader

# =============================
# CONFIG
# =============================
N8N_WEBHOOK_URL = st.secrets["N8N_WEBHOOK_URL"]

# =============================
# AI ANALYSIS PROMPT (SENT TO n8n)
# =============================
AI_ANALYSIS_PROMPT = """
You are an expert AI resume evaluator acting like a senior technical recruiter.

TASK:
1. Analyze the resume content.
2. Compare it with the job requirements.
3. Perform keyword matching.
4. Evaluate experience relevance and depth.
5. Decide whether the candidate should be shortlisted.
6- check if sum of total experince in resume is  less than experince in job requirement heavy penalize 
check if sum of total experince in resume is  greter than or equal to experince in job requirement give high score
check if score is less than 70 "Rejected" else  "status": "Shortlisted  ", 
7. Assign a realistic final score (0–100).

RULES:
- Use reasoning, not fixed formulas.

- Penalize missing critical skills.
- check with job reqirements and do keyword mathing for skills
- Return ONLY valid JSON.
- No explanations outside JSON.


OUTPUT FORMAT (STRICT JSON):

{
  "candidate_summary": "",
  "email": "",
  "matched_skills": [],
  "missing_skills": [],
  "experience_years_job_requirement": ,
  "experience_evaluation": "",
  "final_score": ,
  "status": "Shortlisted | Rejected", 
  "confidence_level": "High | Medium | Low"
}
"""

# =============================
# HELPERS
# =============================
def read_pdf(file):
    reader = PdfReader(file)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


# =============================
# STREAMLIT UI
# =============================
st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon="📄",
    layout="centered"
)

st.title("📄 AI Resume Analyzer")
st.caption("User-triggered AI automation powered by n8n")

st.divider()

# =============================
# INPUTS
# =============================
st.subheader("📥 Upload Resume")
uploaded_file = st.file_uploader(
    "Upload Resume (PDF only)",
    type=["pdf"]
)

st.subheader("🧠 Job Requirements")

skills = st.multiselect(
    "Required Skills",
    [
        "Python",
        "Machine Learning",
        "Deep Learning",
        "NLP",
        "SQL",
        "Data Analysis",
        "FastAPI",
        "Docker"
    ]
)

experience = st.selectbox(
    "Minimum Experience (Years)",
    [0, 1, 2, 3, 5, 7]
)

st.divider()

# =============================
# ANALYZE BUTTON
# =============================
if st.button("🔍 Analyze Resume", use_container_width=True):
    if not uploaded_file or not skills:
        st.warning("⚠️ Please upload a resume and select required skills.")
        st.stop()

    resume_text = read_pdf(uploaded_file)

    payload = {
        "resume_text": resume_text,
        "job_requirements": {
            "required_skills": skills,
            "minimum_experience": experience
        },
        "analysis_prompt": AI_ANALYSIS_PROMPT
    }

    with st.spinner("Sending resume to AI orchestration engine (n8n)..."):
        try:
            r = requests.post(N8N_WEBHOOK_URL, json=payload, timeout=20)

            if r.status_code == 200:
                st.session_state["result"] = r.json()
                st.success("✅ AI analysis completed successfully")
                st.rerun()  # 🔥 force UI reload when webhook responds
                st.write("Received result once at:", time.time())

            else:
                st.error(f"❌ n8n error: {r.status_code}")

        except Exception as e:
            st.error(f"❌ Failed to reach n8n: {str(e)}")

# =============================
# RESULTS (FROM n8n)
# =============================
# =============================
# RESULTS (FROM n8n)
# =============================
if "result" in st.session_state:
    raw_res = st.session_state["result"]
    
    # FIX: Extract the first object if the response is a list
    if isinstance(raw_res, list) and len(raw_res) > 0:
        res = raw_res[0]
    else:
        res = raw_res

    st.subheader("📊 Resume Evaluation Result")
    
    # Use the extracted 'res' dictionary for your metrics
    col1, col2, col3 = st.columns(3)
    col1.metric("Final Score", f"{res.get('final_score', 0)}%")
    
    st.write("**Matched Skills:**", ", ".join(res.get("matched_skills", [])) or "None")
    st.write("**Missing Skills:**", ", ".join(res.get("missing_skills", [])) or "None")

    st.subheader("📄 Candidate Summary")
    st.info(res.get("candidate_summary", "Not available"))

    st.subheader("🧑‍💼 Experience Evaluation")
    st.write(res.get("experience_evaluation", "Not available"))
    st.write(f"**Estimated Experience:** {res.get('experience_years', 0)} years")

    st.subheader("📧 Extracted Email")
    st.code(res.get("email", "Not found"))

    st.divider()

    with st.expander("📄 Full JSON Response from n8n"):
        st.json(res)

    # If second element exists, print it as well
    if isinstance(raw_res, list) and len(raw_res) > 1:
        st.markdown("### 📧 Email / Secondary Response")
        st.json(raw_res[1])



