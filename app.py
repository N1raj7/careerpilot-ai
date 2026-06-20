import os
import streamlit as st
from config import logger, get_api_key, UPLOAD_DIR
from utils.pdf_parser import extract_text_from_pdf
from utils.security import sanitize_input, validate_safe_path, sanitize_filename
from utils.vector_store import FAISSIndexManager
from agents.coordinator_agent import CoordinatorAgent

# -------------------------------------------------------------
# Streamlit Configuration & Custom Styling
# -------------------------------------------------------------
st.set_page_config(
    page_title="CareerPilot AI - Placement Prep Assistant",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom premium styling (Gemini Glassmorphic Theme)
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;800&display=swap');
  html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

        :root{
                --bg: #F8FAFC; /* app background */
                --sidebar: #FFFFFF; /* sidebar background */
                --card: #FFFFFF; /* card background */
                --primary: #4F46E5; /* primary accent */
                --secondary: #7C3AED; /* secondary accent */
                --accent: #06B6D4; /* accent */
                --text: #111827; /* main text */
                --muted: #6B7280; /* secondary text */
                --border: #E2E8F0; /* borders */
                --primary-100: #EEF2FF;
                --secondary-100: #F3E8FF;
                --accent-100: #ECFEFF;
                --success: #10B981;
                --success-100: #ECFDF5;
                --warning: #F59E0B;
                --warning-100: #FFFBEB;
                --danger: #EF4444;
                --danger-100: #FEF2F2;
        }

        .stApp { background: var(--bg); color: var(--text); }

        /* Sidebar styling */
        .stSidebar { background: var(--sidebar) !important; color: var(--text) !important; border-right:1px solid var(--border); width:280px !important; min-width:280px !important; }

        /* Center main content and prevent horizontal scroll */
        .block-container{ max-width:1100px; margin-left:auto; margin-right:auto; padding-left:24px; padding-right:24px; }
        html, body { overflow-x: hidden; }

        .glass-card{ background: var(--card); border:1px solid var(--border); border-radius:16px; padding:20px; margin-bottom:18px; box-shadow: 0 8px 20px rgba(15,23,42,0.06); }

    .title-gradient{ color:var(--text); font-size:2.2rem; font-weight:800; margin-bottom:6px; }
    .subtitle{ color:var(--muted); margin-bottom:14px; }

    /* Tabs adjustments - single row, no horizontal scroll */
        .stTabs [data-baseweb="tab-list"]{ gap:8px; padding:6px; border-radius:12px; background:transparent; border:1px solid var(--border); display:flex; flex-wrap:nowrap; overflow:hidden; }
        .stTabs [data-baseweb="tab"]{ padding:8px 12px; border-radius:12px; color:var(--muted) !important; font-weight:600; transition: all 160ms ease; white-space:nowrap; }
        .stTabs [data-baseweb="tab"]:hover{ transform: translateY(-2px); color:var(--text) !important; box-shadow: 0 8px 24px rgba(15,23,42,0.06); }
        .stTabs [aria-selected="true"]{ background: linear-gradient(90deg, var(--primary-100), var(--secondary-100)); color:var(--text) !important; border-bottom:3px solid var(--primary) !important; }

    /* Chat bubbles */
        .assistant-bubble{ display:inline-block; max-width:78%; background:var(--card); color:var(--text); padding:14px 18px; border-radius:16px; margin:8px 0; border:1px solid var(--border); }
        .user-bubble{ display:inline-block; max-width:78%; background: linear-gradient(90deg,var(--primary),var(--secondary)); color: #FFFFFF; padding:14px 18px; border-radius:16px; margin:8px 0; float:right; text-align:right; box-shadow: 0 10px 30px rgba(99,102,241,0.08); }

        div[data-baseweb="input"], div[data-baseweb="textarea"], div[data-baseweb="select"]{ background:var(--card) !important; border-radius:12px !important; border:1px solid var(--border) !important; }
        div[data-baseweb="input"] input, div[data-baseweb="textarea"] textarea, div[data-baseweb="select"] span{ color:var(--text) !important; }

        .kpibadge{ display:inline-block; background: var(--primary-100); color:var(--primary); padding:6px 10px; border-radius:999px; margin:4px; font-weight:700; font-size:0.82rem; border:1px solid var(--border); }
        .skill-badge{ display:inline-block; background: var(--secondary-100); color:var(--secondary); padding:6px 10px; border-radius:8px; margin:4px; font-weight:600; font-size:0.82rem; border:1px solid var(--border); }

        .score-card{ background: var(--card); border:1px solid var(--border); padding:16px; border-radius:12px; }
        .progress{ height:12px; background: var(--border); border-radius:999px; overflow:hidden; }
        .progress > i{ display:block; height:100%; background: linear-gradient(90deg,var(--primary),var(--secondary)); }

        .timeline{ border-left:2px solid var(--border); padding-left:16px; }
    .timeline-item{ margin:12px 0; }

        .status-badge{ background: var(--success-100); border:1px solid var(--border); padding:10px 12px; border-radius:12px; }
        .status-dot{ width:10px; height:10px; border-radius:999px; display:inline-block; margin-right:8px; vertical-align:middle; }
        .status-dot.ready{ background:var(--success); box-shadow: 0 6px 16px rgba(16,185,129,0.12); }

        label[data-testid="stWidgetLabel"]{ color:var(--text) !important; font-weight:700 !important; }

        /* File uploader as modern drag-and-drop card */
        .stFileUploader { border-radius:16px; border:2px dashed var(--border); padding:18px; background: transparent; }
        .stFileUploader > div{ display:flex; align-items:center; gap:12px; }
        .stFileUploader svg{ width:34px; height:34px; opacity:0.9; }
        .file-name { font-weight:600; color:var(--text); }

        /* Compact upload chips */
        .upload-chip{ display:inline-block; padding:6px 10px; border-radius:999px; background:var(--primary-100); color:var(--primary); font-weight:700; margin-right:8px; font-size:0.9rem; }



        /* Buttons hover */
        .stButton>button{ border-radius:12px; padding:8px 12px; box-shadow: 0 6px 18px rgba(15,23,42,0.06); transition: all 160ms ease; }
        .stButton>button:hover{ transform: translateY(-3px); box-shadow: 0 12px 30px rgba(15,23,42,0.08); }

    @media (max-width:768px){ .assistant-bubble,.user-bubble{ max-width:92%; } .stTabs [data-baseweb="tab"]{ padding:6px 8px; } }
</style>
""", unsafe_allow_html=True)

# -------------------------------------------------------------
# Initialize Session State Variables
# -------------------------------------------------------------
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "mock_history" not in st.session_state:
    st.session_state.mock_history = []
if "mock_active" not in st.session_state:
    st.session_state.mock_active = False
if "mock_evaluation" not in st.session_state:
    st.session_state.mock_evaluation = None
if "practice_question" not in st.session_state:
    st.session_state.practice_question = None
if "practice_feedback" not in st.session_state:
    st.session_state.practice_feedback = None
if "resume_text" not in st.session_state:
    st.session_state.resume_text = ""
if "jd_text" not in st.session_state:
    st.session_state.jd_text = ""
if "study_notes_text" not in st.session_state:
    st.session_state.study_notes_text = ""
if "notes_vector_manager" not in st.session_state:
    st.session_state.notes_vector_manager = None
if "api_key" not in st.session_state:
    st.session_state.api_key = get_api_key() or ""
if "study_plan" not in st.session_state:
    st.session_state.study_plan = ""

# Helper to configure API keys dynamically
def get_current_api_key():
    return st.session_state.api_key

# Instantiate Coordinator Agent dynamically
def get_coordinator():
    key = get_current_api_key()
    return CoordinatorAgent(api_key=key)

# -------------------------------------------------------------
# Sidebar: Setup & File Processing
# -------------------------------------------------------------
with st.sidebar:
    st.image("https://img.icons8.com/color/96/space-shuttle.png", width=70)
    st.markdown("<h2 style='margin-top:0;'>CareerPilot Control</h2>", unsafe_allow_html=True)
    
    # API Configuration / System Status
    st.markdown("### ⚙️ Assistant Engine")
    api_key_set = bool(st.session_state.api_key) or bool(get_api_key())
    if api_key_set:
        # Show only a minimal system ready badge. Do NOT expose or allow reconfiguration here.
        st.markdown("""
        <div class='status-badge' role='status' aria-live='polite' style='display:flex; align-items:center; gap:10px;'>
            <span class='status-dot ready' aria-hidden='true'></span>
            <strong style='vertical-align:middle; color:var(--text);'>🟢 System Ready</strong>
        </div>
        """, unsafe_allow_html=True)
    else:
        user_key = st.text_input(
            "AI Assistant Access Key",
            type="password",
            value=st.session_state.api_key,
            help="Enter your AI assistant credentials to proceed."
        )
        if user_key:
            st.session_state.api_key = user_key
            st.rerun()
            
    st.divider()
    
    # Document Upload Panel
    st.markdown("### 📁 Upload preparation Materials")
    
    # 1. Resume
    uploaded_resume = st.file_uploader("Resume (PDF)", type=["pdf"])
    if uploaded_resume:
        filename = sanitize_filename(uploaded_resume.name)
        filepath = os.path.join(UPLOAD_DIR, filename)
        if validate_safe_path(filepath):
            with open(filepath, "wb") as f:
                f.write(uploaded_resume.read())
            resume_text = extract_text_from_pdf(filepath)
            if resume_text != st.session_state.resume_text:
                st.session_state.resume_text = resume_text
                st.toast("Resume parsed successfully!", icon="📄")
            # store filename for tooltip display; do not render long filename text
            st.session_state.uploaded_resume_filename = filename
                
    # 2. Job Description
    uploaded_jd = st.file_uploader("Job Description (PDF/TXT)", type=["pdf", "txt"])
    if uploaded_jd:
        filename = sanitize_filename(uploaded_jd.name)
        filepath = os.path.join(UPLOAD_DIR, filename)
        if validate_safe_path(filepath):
            with open(filepath, "wb") as f:
                f.write(uploaded_jd.read())
            
            if filename.endswith(".pdf"):
                jd_text = extract_text_from_pdf(filepath)
            else:
                with open(filepath, "r", encoding="utf-8") as f:
                    jd_text = f.read()
                    
            if jd_text != st.session_state.jd_text:
                st.session_state.jd_text = jd_text
                st.toast("Job Description loaded!", icon="💼")
            st.session_state.uploaded_jd_filename = filename

    # 3. Study Notes
    uploaded_notes = st.file_uploader("Study Notes (PDF/TXT)", type=["pdf", "txt"])
    if uploaded_notes:
        filename = sanitize_filename(uploaded_notes.name)
        filepath = os.path.join(UPLOAD_DIR, filename)
        if validate_safe_path(filepath):
            with open(filepath, "wb") as f:
                f.write(uploaded_notes.read())
                
            if filename.endswith(".pdf"):
                notes_text = extract_text_from_pdf(filepath)
            else:
                with open(filepath, "r", encoding="utf-8") as f:
                    notes_text = f.read()
                    
            if notes_text != st.session_state.study_notes_text:
                st.session_state.study_notes_text = notes_text
                st.toast("Study Notes parsed. Building search index...", icon="⚙️")
                
                # Build Search Index
                key = get_current_api_key()
                if not key:
                    st.warning("Please configure access key first to build search index.")
                else:
                    manager = FAISSIndexManager(doc_type="study_notes", api_key=key)
                    with st.spinner("Building notes search database..."):
                        if manager.build_index(notes_text):
                            st.session_state.notes_vector_manager = manager
                            st.success("Search Database Index Ready!")
                        else:
                            st.error("Search database indexing failed.")
            st.session_state.uploaded_notes_filename = filename

    # Status Monitor
    st.divider()
    st.markdown("### 📊 System Status")
    # Compact chips for uploaded files. Filenames appear on hover via title attribute.
    chips = []
    if st.session_state.get('resume_text'):
        fname = st.session_state.get('uploaded_resume_filename', '')
        chips.append(f"<span class='upload-chip' title='{fname}'>✓ Resume Loaded</span>")
    if st.session_state.get('jd_text'):
        fname = st.session_state.get('uploaded_jd_filename', '')
        chips.append(f"<span class='upload-chip' title='{fname}'>✓ Job Description Loaded</span>")
    if st.session_state.get('notes_vector_manager') or st.session_state.get('study_notes_text'):
        fname = st.session_state.get('uploaded_notes_filename', '')
        chips.append(f"<span class='upload-chip' title='{fname}'>✓ Study Notes Loaded</span>")

    if chips:
        st.markdown(''.join(chips), unsafe_allow_html=True)
    else:
        st.markdown("<div style='color:var(--muted)'>No files uploaded yet.</div>", unsafe_allow_html=True)

# -------------------------------------------------------------
# Main Dashboard Layout
# -------------------------------------------------------------
st.markdown("""
<div class='glass-card' style='padding:20px; margin-bottom:20px;'>
    <div class='title-gradient'>CareerPilot AI</div>
    <div class='subtitle'>Premium Placement Preparation Dashboard</div>
</div>
""", unsafe_allow_html=True)

# API warning blocker
if not get_current_api_key():
    st.warning("⚠️ **Access key configuration missing.** Please enter your AI Assistant Access Key in the control panel sidebar.")
    st.stop()

# Define main dashboard tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "💬 Preparation Assistant", 
    "📊 Resume & Job Alignment", 
    "🎯 Mock Interview Hub", 
    "📚 Study Roadmap & Notes"
])

# -------------------------------------------------------------
# Tab 1: Coordinator Chat
# -------------------------------------------------------------
with tab1:
    st.markdown("""
    <div class='glass-card'>
        <h3>💬 CareerPilot Chat Assistant</h3>
        <p>Ask anything about your resume, missing skills, preparation strategy, or test the coordinator agent routing capabilities.</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Display chat logs
    for message in st.session_state.chat_history:
        role = message["role"]
        class_name = "user-bubble" if role == "user" else "assistant-bubble"
        with st.chat_message(role):
            st.markdown(f"<div class='{class_name}'>{message['content']}</div>", unsafe_allow_html=True)

    # Chat Input handler
    user_query = st.chat_input("Ask a question, e.g., 'What are my main skill gaps?' or 'Review my resume'")
    if user_query:
        # Prompt Injection check
        sanitized_query, injection_detected = sanitize_input(user_query)
        
        # Display user bubble
        with st.chat_message("user"):
            st.markdown(f"<div class='user-bubble'>{user_query}</div>", unsafe_allow_html=True)
            
        st.session_state.chat_history.append({"role": "user", "content": user_query})
        
        # Handle response
        with st.chat_message("assistant"):
            if injection_detected:
                response = "⚠️ Security Warning: System override instructions or injection payloads detected and blocked."
                st.markdown(f"<div class='assistant-bubble'>{response}</div>", unsafe_allow_html=True)
            else:
                with st.spinner("Coordinator routing request..."):
                    try:
                        coord = get_coordinator()
                        response = coord.route_and_respond(
                            user_message=sanitized_query,
                            chat_history=st.session_state.chat_history,
                            resume_text=st.session_state.resume_text,
                            jd_text=st.session_state.jd_text,
                            notes_vector_manager=st.session_state.notes_vector_manager
                        )
                        st.markdown(f"<div class='assistant-bubble'>{response}</div>", unsafe_allow_html=True)
                    except Exception as e:
                        error_msg = f"Failed to process your request: {str(e)}"
                        logger.error(f"Agent error in chat: {e}")
                        st.error("⚠️ Unable to process your request at this moment. Please try again.")
                        response = error_msg
            
            st.session_state.chat_history.append({"role": "assistant", "content": response})

# -------------------------------------------------------------
# Tab 2: Resume & ATS Analyzer
# -------------------------------------------------------------
with tab2:
    st.markdown("### 📊 Resume Evaluation & ATS Matcher")
    
    if not st.session_state.resume_text:
        st.info("💡 Please upload your resume in the sidebar to review formatting and structure.")
    else:
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
            st.markdown("#### 📄 Standard Resume Critique")
            if st.button("Generate Professional Review", key="run_critique"):
                with st.spinner("Resume Agent analyzing bullet points and flow..."):
                    try:
                        coord = get_coordinator()
                        review_md = coord.resume_agent.review_resume(st.session_state.resume_text)
                        st.markdown(review_md)
                        # mark that resume has been analyzed for KPI display
                        st.session_state.resume_analyzed = True
                    except Exception as e:
                        logger.error(f"Resume review error: {e}")
                        st.error("⚠️ Unable to generate resume review. Please try again.")
            st.markdown("</div>", unsafe_allow_html=True)
            
        with col2:
            st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
            st.markdown("#### ⚙️ Job Description ATS Alignment")
            if not st.session_state.jd_text:
                st.info("💡 Upload a target Job Description in the sidebar to run the ATS scoring scanner.")
            else:
                                if st.button("Run ATS Matching Report", key="run_ats"):
                                        with st.spinner("Comparing resume keywords with job description..."):
                                                try:
                                                        coord = get_coordinator()
                                                        ats_report = coord.resume_agent.analyze_ats(
                                                                resume_text=st.session_state.resume_text,
                                                                jd_text=st.session_state.jd_text
                                                        )

                                                        # Extract report fields
                                                        score = int(ats_report.get("score", 0))
                                                        matching_kws = ats_report.get("matching_keywords", [])
                                                        missing_kws = ats_report.get("missing_keywords", [])
                                                        layout_issues = ats_report.get("formatting_issues", [])
                                                        recommendations = ats_report.get("recommendations", [])

                                                        # Render a polished score card with large circular score and KPIs
                                                        st.markdown(f"""
                                                        <div class='score-card' style='display:flex; gap:18px; align-items:center;'>
                                                            <div style='flex:0 0 auto;'>
                                                                <div class='score-circle' style="background: conic-gradient(var(--primary) {score}%, var(--border) {score}%); width:120px; height:120px;">
                                                                    <div style='width:86px; height:86px; border-radius:999px; background:var(--card); display:flex; align-items:center; justify-content:center; font-weight:800; color:var(--text); font-size:1.25rem;'>{score}%</div>
                                                                </div>
                                                            </div>
                                                            <div style='flex:1 1 auto;'>
                                                                <div style='color:var(--muted); font-weight:700; font-size:0.78rem; text-transform:uppercase;margin-bottom:6px;'>Alignment Index</div>
                                                                <div style='display:flex; gap:8px; align-items:center; flex-wrap:wrap;'>
                                                                    <span class='kpibadge'>Matches: {len(matching_kws)}</span>
                                                                    <span class='kpibadge' style='background: var(--danger-100); color:var(--danger);'>Missing: {len(missing_kws)}</span>
                                                                    <span class='kpibadge' style='background: var(--warning-100); color:var(--warning);'>Issues: {len(layout_issues)}</span>
                                                                </div>
                                                            </div>
                                                        </div>
                                                        """, unsafe_allow_html=True)
                                                        # store ATS score and mark analysis performed
                                                        st.session_state.ats_score = score
                                                        st.session_state.resume_analyzed = True

                                                        # Skill badges
                                                        match_badges = "".join([f"<span class='skill-badge'>{sanitize_input(kw)[0]}</span>" for kw in matching_kws]) if matching_kws else "<div style='color:var(--muted)'>None identified.</div>"
                                                        missing_badges = "".join([f"<span class='skill-badge' style='background: var(--danger-100); color:var(--danger);'>{sanitize_input(kw)[0]}</span>" for kw in missing_kws]) if missing_kws else "<div style='color:var(--muted)'>No critical skills missing.</div>"

                                                        issues_html = "".join([f"<div style='background: var(--warning-100); color:var(--warning); padding:8px; border-radius:6px; margin-bottom:8px;'>⚠️ {issue}</div>" for issue in layout_issues]) if layout_issues else "<div style='color:var(--success)'>✔ No formatting issues detected.</div>"
                                                        recs_html = "".join([f"<div style='background: var(--secondary-100); color:var(--secondary); padding:8px; border-radius:6px; margin-bottom:8px;'>💡 {rec}</div>" for rec in recommendations]) if recommendations else "<div style='color:var(--muted)'>No actions needed.</div>"

                                                        d_tab1, d_tab2, d_tab3 = st.tabs(["Keywords Analysis", "Layout & Formatting", "Improvement Actions"])
                                                        with d_tab1:
                                                                st.markdown("##### Matching Target Keywords")
                                                                st.markdown(match_badges, unsafe_allow_html=True)
                                                                st.markdown("<div style='margin-bottom:12px;'></div>", unsafe_allow_html=True)
                                                                st.markdown("##### Missing Target Keywords")
                                                                st.markdown(missing_badges, unsafe_allow_html=True)
                                                        with d_tab2:
                                                                st.markdown("##### Layout Compliance Alerts")
                                                                st.markdown(issues_html, unsafe_allow_html=True)
                                                        with d_tab3:
                                                                st.markdown("##### Key Improvement Actions")
                                                                st.markdown(recs_html, unsafe_allow_html=True)
                                                except Exception as e:
                                                        logger.error(f"ATS analysis error: {e}")
                                                        st.error("⚠️ Unable to generate ATS report. Please try again.")
            st.markdown("</div>", unsafe_allow_html=True)

# -------------------------------------------------------------
# Tab 3: Interview Prep Portal
# -------------------------------------------------------------
with tab3:
    st.markdown("### 🎯 Interactive Interview Simulation Hub")
    
    if not st.session_state.resume_text or not st.session_state.jd_text:
        st.info("💡 To start mock interviews, please upload your Resume and the target Job Description in the control panel.")
    else:
        mode = st.radio("Select Practice Mode", ["Quick Card Practice", "Conversational Mock Interview"], horizontal=True)
        
        # ---------------------------------------------------------
        # Mode A: Card Practice
        # ---------------------------------------------------------
        if mode == "Quick Card Practice":
            col1, col2 = st.columns([1, 1])
            
            with col1:
                st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
                st.markdown("#### 🎫 Practice Card Generator")
                category = st.selectbox("Interview Topic", ["Technical", "HR / Behavioral"])
                
                if st.button("Generate Interview Card", key="gen_card"):
                    with st.spinner("Interview Agent selecting question..."):
                        try:
                            coord = get_coordinator()
                            q = coord.interview_agent.generate_practice_question(
                                resume_text=st.session_state.resume_text,
                                jd_text=st.session_state.jd_text,
                                category=category
                            )
                            st.session_state.practice_question = q
                            st.session_state.practice_feedback = None
                        except Exception as e:
                            logger.error(f"Interview question generation error: {e}")
                            st.error("⚠️ Unable to generate interview question. Please try again.")
                        
                if st.session_state.practice_question:
                    st.info(st.session_state.practice_question)
                    user_answer = st.text_area("Write your answer:", height=150, placeholder="Type your response detail here...")
                    
                    if st.button("Submit Answer for Evaluation", key="submit_card"):
                        with st.spinner("Analyzing answer correctness..."):
                            try:
                                coord = get_coordinator()
                                feedback = coord.interview_agent.review_practice_answer(
                                    question=st.session_state.practice_question,
                                    user_answer=user_answer,
                                    resume_text=st.session_state.resume_text,
                                    jd_text=st.session_state.jd_text
                                )
                                st.session_state.practice_feedback = feedback
                            except Exception as e:
                                logger.error(f"Interview answer evaluation error: {e}")
                                st.error("⚠️ Unable to evaluate your answer. Please try again.")
                st.markdown("</div>", unsafe_allow_html=True)
                
            with col2:
                if st.session_state.practice_feedback:
                    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
                    st.markdown("#### 📈 Analysis Result")
                    fb = st.session_state.practice_feedback
                    rating = fb.get("rating", "N/A")
                    score = fb.get("score", 0)
                    rating_color = "#10b981" if score >= 75 else "#f59e0b" if score >= 50 else "#ef4444"
                    
                                        # Render a compact evaluation card
                    st.markdown(f"""
                    <div class='score-card'>
                         <div style='display:flex; justify-content:space-between; align-items:center;'>
                                <div>
                                    <div style='color:var(--muted); font-weight:700; font-size:0.78rem; text-transform:uppercase;'>Performance Evaluation</div>
                                         <h3 style='margin:6px 0 0 0; color:var(--text); font-size:1.25rem;'>{rating}</h3>
                                    </div>
                    <div style='text-align:right;'>
                                <div style='font-size:1.1rem; font-weight:800; color:{rating_color};'>{score}/100</div>
                    <div style='width:160px; margin-top:8px;'><div class='progress' aria-hidden='true'><i style='width:{score}%;'></i></div></div>
                    </div>
                    </div>
                    </div>
                                        """, unsafe_allow_html=True)
                    
                    strengths_list = fb.get("strengths", [])
                    weaknesses_list = fb.get("weaknesses", [])
                    
                    strengths_html = "".join([f"<div style='color: var(--success); margin-bottom:8px; font-size:0.95rem;'>✔ {s}</div>" for s in strengths_list]) if strengths_list else "<div style='color:var(--muted); font-size:0.95rem;'>No strengths noted.</div>"
                    weaknesses_html = "".join([f"<div style='color: var(--warning); margin-bottom:8px; font-size:0.95rem;'>⚡ {w}</div>" for w in weaknesses_list]) if weaknesses_list else "<div style='color:var(--muted); font-size:0.95rem;'>No specific weaknesses noted.</div>"

                    st.markdown("##### Core Strengths")
                    st.markdown(strengths_html, unsafe_allow_html=True)
                    st.markdown("<div style='margin-bottom:12px;'></div>", unsafe_allow_html=True)
                    st.markdown("##### Areas to Improve")
                    st.markdown(weaknesses_html, unsafe_allow_html=True)
                    st.markdown("<div style='margin-bottom:15px;'></div>", unsafe_allow_html=True)
                    
                    with st.expander("Show Ideal Model Answer"):
                        st.markdown(fb.get("sample_answer", ""))
                    st.markdown("</div>", unsafe_allow_html=True)
                    
        # ---------------------------------------------------------
        # Mode B: Conversational Interview
        # ---------------------------------------------------------
        else:
            st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
            st.markdown("#### 🎙️ Conversational Mock Interview Simulation")
            
            # Start/Reset controls
            if not st.session_state.mock_active:
                if st.button("Start Live Conversational Mock Interview"):
                    st.session_state.mock_active = True
                    st.session_state.mock_history = []
                    st.session_state.mock_evaluation = None
                    # Generate first question
                    try:
                        coord = get_coordinator()
                        with st.spinner("Simulating interviewer greeting..."):
                            first_q = coord.interview_agent.generate_conversational_question(
                                chat_history=[],
                                resume_text=st.session_state.resume_text,
                                jd_text=st.session_state.jd_text
                            )
                            st.session_state.mock_history.append({"role": "interviewer", "content": first_q})
                        st.rerun()
                    except Exception as e:
                        logger.error(f"Conversational interview start error: {e}")
                        st.session_state.mock_active = False
                        st.error("⚠️ Unable to start the mock interview. Please try again.")
            else:
                col_end1, col_end2 = st.columns([1, 4])
                with col_end1:
                    if st.button("🔴 Stop & Evaluate Session", type="primary"):
                        try:
                            with st.spinner("Recruiter evaluating complete transcript..."):
                                coord = get_coordinator()
                                evaluation = coord.interview_agent.evaluate_full_conversational_interview(
                                    chat_history=st.session_state.mock_history,
                                    resume_text=st.session_state.resume_text,
                                    jd_text=st.session_state.jd_text
                                )
                                st.session_state.mock_evaluation = evaluation
                                st.session_state.mock_active = False
                            st.rerun()
                        except Exception as e:
                            logger.error(f"Interview evaluation error: {e}")
                            st.error("⚠️ Unable to evaluate the interview. Please try again.")
                            st.session_state.mock_active = False
                with col_end2:
                    if st.button("🔄 Reset Interview", type="secondary"):
                        st.session_state.mock_active = False
                        st.session_state.mock_history = []
                        st.session_state.mock_evaluation = None
                        st.rerun()

            # Live Transcript render
            st.divider()
            for msg in st.session_state.mock_history:
                role = msg["role"]
                bubble_class = "assistant-bubble" if role == "interviewer" else "user-bubble"
                label = "👤 Interviewer" if role == "interviewer" else "🗣️ Candidate (You)"
                st.markdown(f"**{label}**")
                st.markdown(f"<div class='{bubble_class}'>{msg['content']}</div>", unsafe_allow_html=True)
                
            # Input response for interview
            if st.session_state.mock_active:
                user_resp = st.chat_input("Type your response here...", key="mock_input_field")
                if user_resp:
                    # Append candidate answer
                    st.session_state.mock_history.append({"role": "candidate", "content": user_resp})
                    
                    # Generate next follow-up
                    try:
                        with st.spinner("Interviewer typing next question..."):
                            coord = get_coordinator()
                            next_q = coord.interview_agent.generate_conversational_question(
                                chat_history=st.session_state.mock_history,
                                resume_text=st.session_state.resume_text,
                                jd_text=st.session_state.jd_text
                            )
                            st.session_state.mock_history.append({"role": "interviewer", "content": next_q})
                        st.rerun()
                    except Exception as e:
                        logger.error(f"Interview next question error: {e}")
                        st.error("⚠️ Unable to generate the next question. Please try again.")
                        st.session_state.mock_history.pop()  # Remove the candidate answer that failed
                    
            # Render evaluation if done
            if st.session_state.mock_evaluation:
                st.markdown("### 🏆 Performance Evaluation Report")
                eval_data = st.session_state.mock_evaluation
                score = eval_data.get("overall_score", 0)
                score_color = "#10b981" if score >= 75 else ("#f59e0b" if score >= 50 else "#ef4444")
                
                                # High-level mock interview scorecard
                st.markdown(f"""
                <div class='score-card'>
                    <div style='display:flex; justify-content:space-between; align-items:center;'>
                        <div>
                            <h3 style='margin:0; color:var(--text); font-weight:800; font-size:1.3rem;'>Mock Interview Summary</h3>
                            <div style='color:var(--muted); margin-top:6px; font-size:0.9rem;'>Detailed dialogue performance scorecard</div>
                        </div>
                        <div style='text-align:right;'>
                            <div style='font-size:1.6rem; font-weight:800; color:{score_color};'>{score}%</div>
                            <div style='width:180px; margin-top:8px;'><div class='progress' aria-hidden='true'><i style='width:{score}%;'></i></div></div>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                c1, c2 = st.columns([1, 1])
                with c1:
                    strengths_list = eval_data.get("strengths", [])
                    dev_list = eval_data.get("development_areas", [])
                    
                    strengths_html = "".join([f"<div style='color: var(--success); margin-bottom:8px; font-size:0.95rem;'>✔ {stg}</div>" for stg in strengths_list]) if strengths_list else "<div style='color:var(--muted); font-size:0.95rem;'>None identified.</div>"
                    dev_html = "".join([f"<div style='color: var(--warning); margin-bottom:8px; font-size:0.95rem;'>⚡ {dev}</div>" for dev in dev_list]) if dev_list else "<div style='color:var(--success); font-size:0.95rem;'>No critical improvements needed.</div>"

                    st.markdown("##### Core Strengths")
                    st.markdown(strengths_html, unsafe_allow_html=True)
                    st.markdown("<div style='margin-bottom:12px;'></div>", unsafe_allow_html=True)
                    st.markdown("##### Development Areas")
                    st.markdown(dev_html, unsafe_allow_html=True)
                with c2:
                    criteria = eval_data.get("grading_criteria", {})
                    depth = criteria.get('technical_depth', 'N/A')
                    comm = criteria.get('communication', 'N/A')
                    solving = criteria.get('problem_solving', 'N/A')
                    
                                        # Recruitment metrics card with clearer contrast
                    st.markdown(f"""
                    <div class='score-card'>
                        <h5 style='margin:0 0 8px 0; color:var(--text); font-size:0.95rem; font-weight:700;'>Recruitment Metrics</h5>
                        <div style='margin-bottom:8px;'><strong style='color:var(--secondary);'>Technical Depth:</strong> <span style='color:var(--text);'>{depth}</span></div>
                        <div style='margin-bottom:8px;'><strong style='color:var(--secondary);'>Communication:</strong> <span style='color:var(--text);'>{comm}</span></div>
                        <div style='margin-bottom:0;'><strong style='color:var(--secondary);'>Problem Solving:</strong> <span style='color:var(--text);'>{solving}</span></div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                st.markdown("<div style='margin-bottom:15px;'></div>", unsafe_allow_html=True)
                st.write("**Overall Performance Summary:**")
                st.info(eval_data.get("summary", ""))
            
            st.markdown("</div>", unsafe_allow_html=True)

# -------------------------------------------------------------
# Tab 4: Study Planner & RAG Search
# -------------------------------------------------------------
with tab4:
    st.markdown("### 📚 Personalized Learning Assistant & Study Notes Manager")
    
    col1, col2 = st.columns([3, 2])
    
    with col1:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("#### 📅 Personalized Week-by-Week Study Plan")
        
        if not st.session_state.resume_text or not st.session_state.jd_text:
            st.info("💡 To generate custom study roadmaps, please upload your Resume and target Job Description.")
        else:
            if st.button("Generate Study Plan", key="gen_plan"):
                with st.spinner("Analyzing skill gaps and preparing personalized study roadmap..."):
                    try:
                        coord = get_coordinator()
                        
                        # 1. Identify missing skills first
                        gaps = coord.learning_agent.analyze_skill_gaps(
                            resume_text=st.session_state.resume_text,
                            jd_text=st.session_state.jd_text
                        )
                        skill_list = gaps.get("missing_technical_skills", []) + gaps.get("missing_soft_skills", [])
                        
                        # 2. Call generator (internally runs RAG search on study notes)
                        plan = coord.learning_agent.generate_study_plan(
                            resume_text=st.session_state.resume_text,
                            jd_text=st.session_state.jd_text,
                            skill_gaps=skill_list,
                            notes_vector_manager=st.session_state.notes_vector_manager
                        )
                        st.session_state.study_plan = plan
                    except Exception as e:
                        logger.error(f"Study plan generation error: {e}")
                        st.error("⚠️ Unable to generate study plan. Please try again.")
                    
            if st.session_state.study_plan:
                plan_text = st.session_state.study_plan
                # Try to render as a timeline by splitting into paragraphs
                paragraphs = [p.strip() for p in plan_text.split('\n\n') if p.strip()]
                timeline_html = "<div class='timeline'>"
                for p in paragraphs:
                    # Treat the first line as a heading if it looks like 'Week' or starts with '#'
                    lines = p.split('\n')
                    heading = lines[0]
                    body = '\n'.join(lines[1:]) if len(lines) > 1 else ''
                    timeline_html += "<div class='timeline-item'>"
                    timeline_html += f"<div style='font-weight:700; color:var(--text); margin-bottom:6px;'>{heading}</div>"
                    if body:
                        # preserve simple markdown as preformatted block for readability
                        safe_body = body.replace('\n', '<br/>')
                        timeline_html += f"<div style='color:var(--muted); font-size:0.95rem;'>{safe_body}</div>"
                    timeline_html += "</div>"
                timeline_html += "</div>"
                st.markdown(timeline_html, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
    with col2:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("#### 🔍 Search Uploaded Study Notes")
        st.markdown("<p style='font-size:0.9rem; color:var(--text);'>Execute semantic keyword search directly against your uploaded study material.</p>", unsafe_allow_html=True)
        
        if not st.session_state.notes_vector_manager:
            st.info("💡 Upload Study Notes PDF in the sidebar to activate semantic search lookup.")
        else:
            query = st.text_input("Semantic Query", placeholder="e.g. 'REST API Design principles' or 'Java collections'")
            if query:
                with st.spinner("Searching study material database..."):
                    results = st.session_state.notes_vector_manager.similarity_search(query, k=3)
                    if not results:
                        st.write("No matching blocks found.")
                    else:
                        for idx, (text, distance) in enumerate(results):
                            st.markdown(f"**Search Result {idx+1} (Relevance Score: `{1.0 - min(distance, 1.0):.2%}`)**")
                            st.text_area(f"text_chunk_{idx}", text, height=130, disabled=True)
        st.markdown("</div>", unsafe_allow_html=True)
