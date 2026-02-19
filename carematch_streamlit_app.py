import streamlit as st
import google.generativeai as genai
from datetime import datetime
import json
import time

# Page configuration
st.set_page_config(
    page_title="CareMatch AI - Medical Diagnosis Assistant",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for dark futuristic medical theme
st.markdown("""
<style>
    /* Main theme */
    .stApp {
        background-color: #0a0f1a;
        color: #e2e8f0;
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background-color: #0f1628;
        border-right: 1px solid #1e2d4a;
    }
    
    /* Header styling */
    .main-header {
        background: linear-gradient(135deg, #00d4ff, #7c3aed);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 28px;
        font-weight: 700;
        margin-bottom: 5px;
    }
    
    .sub-header {
        color: #475569;
        font-size: 11px;
        letter-spacing: 2px;
        text-transform: uppercase;
        margin-bottom: 20px;
    }
    
    /* Status indicator */
    .status-online {
        display: flex;
        align-items: center;
        gap: 8px;
        color: #10b981;
        font-size: 13px;
        margin-bottom: 20px;
    }
    
    .status-dot {
        width: 8px;
        height: 8px;
        background-color: #10b981;
        border-radius: 50%;
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.5; }
    }
    
    /* Stats cards */
    .stat-card {
        background-color: #151e35;
        border: 1px solid #1e2d4a;
        border-radius: 10px;
        padding: 16px;
        text-align: center;
        margin: 8px 0;
    }
    
    .stat-value {
        font-size: 28px;
        font-weight: 600;
        color: #00d4ff;
    }
    
    .stat-label {
        font-size: 11px;
        color: #475569;
        margin-top: 4px;
    }
    
    /* Disclaimer box */
    .disclaimer-box {
        background-color: rgba(245,158,11,0.08);
        border: 1px solid rgba(245,158,11,0.25);
        border-radius: 10px;
        padding: 12px;
        font-size: 11px;
        color: #f59e0b;
        margin-top: 20px;
    }
    
    /* Chat messages */
    .user-message {
        background: linear-gradient(135deg, #7c3aed, #6d28d9);
        color: white;
        padding: 14px 18px;
        border-radius: 16px 4px 16px 16px;
        margin: 10px 0;
        margin-left: 20%;
        font-size: 14px;
    }
    
    .ai-message {
        background-color: #111827;
        border: 1px solid #1e2d4a;
        color: #e2e8f0;
        padding: 14px 18px;
        border-radius: 4px 16px 16px 16px;
        margin: 10px 0;
        margin-right: 20%;
        font-size: 14px;
        line-height: 1.7;
    }
    
    /* Severity meter */
    .severity-card {
        background-color: #151e35;
        border: 1px solid #1e2d4a;
        border-radius: 12px;
        padding: 16px;
        margin: 10px 0;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Input box styling */
    .stTextInput input {
        background-color: #151e35;
        border: 1px solid #1e2d4a;
        color: #e2e8f0;
        border-radius: 10px;
    }
    
    /* Button styling */
    .stButton button {
        background: linear-gradient(135deg, #00d4ff, #0891b2);
        color: black;
        font-weight: 600;
        border-radius: 10px;
        border: none;
        padding: 8px 24px;
    }
    
    /* Fix button container */
    div[data-testid="column"] button {
        width: 100%;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'query_count' not in st.session_state:
    st.session_state.query_count = 0
if 'disease_count' not in st.session_state:
    st.session_state.disease_count = 0
if 'current_severity' not in st.session_state:
    st.session_state.current_severity = "—"
if 'current_specialist' not in st.session_state:
    st.session_state.current_specialist = "Awaiting diagnosis"
if 'api_key' not in st.session_state:
    st.session_state.api_key = ""
if 'processing' not in st.session_state:
    st.session_state.processing = False

# Sidebar - Left Panel
with st.sidebar:
    st.markdown('<div class="main-header">🏥 CareMatch AI</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Medical Diagnosis Assistant</div>', unsafe_allow_html=True)
    
    # API Key input
    api_key_input = st.text_input(
        "🔑 Gemini API Key",
        type="password",
        value=st.session_state.api_key,
        help="Get your free key at aistudio.google.com",
        key="api_key_input"
    )
    
    if api_key_input and api_key_input != st.session_state.api_key:
        st.session_state.api_key = api_key_input
        genai.configure(api_key=api_key_input)
        st.markdown('<div class="status-online"><div class="status-dot"></div>AI Online</div>', unsafe_allow_html=True)
        
        # Show available models (collapsible)
        with st.expander("🔍 Available Models"):
            try:
                models = genai.list_models()
                st.write("✅ Working models:")
                for m in models:
                    if 'generateContent' in m.supported_generation_methods:
                        st.code(m.name.replace('models/', ''), language="")
            except Exception as e:
                st.error(f"Cannot list models: {str(e)}")
    elif api_key_input:
        st.markdown('<div class="status-online"><div class="status-dot"></div>AI Online</div>', unsafe_allow_html=True)
    else:
        st.warning("⚠️ Please enter your Gemini API key to start")
    
    st.markdown("---")
    
    # Session Stats
    st.markdown("### 📊 SESSION STATS")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f'<div class="stat-card"><div class="stat-value">{st.session_state.query_count}</div><div class="stat-label">Queries</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="stat-card"><div class="stat-value" style="color:#10b981">{st.session_state.disease_count}</div><div class="stat-label">Diagnosed</div></div>', unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Quick Diagnose Section
    st.markdown("### 🩺 QUICK DIAGNOSE")
    
    quick_diseases = [
        ("🩸", "Diabetes Type 2"),
        ("❤️", "Hypertension"),
        ("🧠", "Migraine"),
        ("🫁", "Asthma"),
        ("🧘", "Depression"),
        ("🫀", "Pneumonia"),
        ("🦴", "Arthritis"),
        ("😰", "Anxiety Disorder")
    ]
    
    for emoji, disease in quick_diseases:
        if st.button(f"{emoji} {disease}", key=f"quick_{disease}", use_container_width=True):
            if not st.session_state.processing:
                # Add to messages immediately
                query_text = f"Tell me about {disease} - symptoms, diagnosis, treatment, and medicines"
                st.session_state.messages.append({"role": "user", "content": query_text})
                st.session_state.query_count += 1
                st.session_state.processing = True
                st.rerun()
    
    st.markdown("---")
    
    # Medical Disclaimer
    st.markdown("""
    <div class="disclaimer-box">
        <strong>⚠️ Medical Disclaimer</strong><br>
        This tool is for educational purposes only. Always consult a licensed physician before taking any medication.
    </div>
    """, unsafe_allow_html=True)

# Main content area
st.markdown('<div class="main-header" style="font-size:32px;">Medical AI Assistant</div>', unsafe_allow_html=True)
st.markdown('<p style="color:#94a3b8;font-size:15px;margin-bottom:30px;">Ask me about any disease — I\'ll provide diagnosis information, treatment steps, and medicine recommendations.</p>', unsafe_allow_html=True)

# Right sidebar - Stats panel
col_main, col_right = st.columns([3, 1])

with col_right:
    st.markdown("### LAST SEVERITY")
    st.markdown(f"""
    <div class="severity-card">
        <div style="font-size:10px;color:#475569;letter-spacing:2px;text-transform:uppercase;margin-bottom:12px;">URGENCY LEVEL</div>
        <div style="font-size:28px;font-weight:600;color:#00d4ff;margin-bottom:4px;">{st.session_state.current_severity}</div>
        <div style="font-size:12px;color:#94a3b8;">{"No assessment yet" if st.session_state.current_severity == "—" else ""}</div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("### SPECIALIST")
    st.markdown(f"""
    <div class="severity-card">
        <div style="font-size:28px;margin-bottom:8px;">👨‍⚕️</div>
        <div style="font-size:14px;font-weight:500;color:#e2e8f0;">{st.session_state.current_specialist}</div>
        <div style="font-size:12px;color:#475569;margin-top:4px;">{"Ask about a disease" if st.session_state.current_specialist == "Awaiting diagnosis" else ""}</div>
    </div>
    """, unsafe_allow_html=True)

with col_main:
    # Display chat messages
    chat_container = st.container()
    
    with chat_container:
        if len(st.session_state.messages) == 0:
            # Welcome screen
            st.markdown("""
            <div style="text-align:center;padding:60px 20px;">
                <div style="font-size:60px;margin-bottom:20px;">🩺</div>
                <div style="font-size:24px;font-weight:600;color:#e2e8f0;margin-bottom:12px;">Ask me anything about medical conditions</div>
                <div style="color:#94a3b8;font-size:14px;">I'll provide triage assessment, specialist recommendations, and treatment guidance</div>
            </div>
            """, unsafe_allow_html=True)
            
            # Suggestion chips
            st.markdown("### Try asking:")
            cols = st.columns(4)
            suggestions = [
                "Diabetes symptoms",
                "Hypertension treatment",
                "Migraine diagnosis",
                "Asthma medicines"
            ]
            for idx, suggestion in enumerate(suggestions):
                with cols[idx]:
                    if st.button(suggestion, key=f"suggest_{idx}"):
                        if not st.session_state.processing:
                            st.session_state.messages.append({"role": "user", "content": suggestion})
                            st.session_state.query_count += 1
                            st.session_state.processing = True
                            st.rerun()
        else:
            # Display existing messages
            for idx, message in enumerate(st.session_state.messages):
                if message["role"] == "user":
                    st.markdown(f'<div class="user-message">👤 {message["content"]}</div>', unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="ai-message">🏥 {message["content"]}</div>', unsafe_allow_html=True)
    
    # Process the last user message if we're in processing state
    if st.session_state.processing and st.session_state.api_key:
        with st.spinner("🩺 Analyzing..."):
            try:
                # Get the last user message
                last_user_message = None
                for msg in reversed(st.session_state.messages):
                    if msg["role"] == "user":
                        last_user_message = msg["content"]
                        break
                
                if last_user_message:
                    # Try multiple model names
                    model_names = [
                        "gemini-2.5-flash",
                        "gemini-flash-latest",
                        "gemini-2.5-pro",
                        "gemini-2.0-flash",
                        "gemini-pro-latest",
                        "gemini-pro"
                    ]
                    
                    model = None
                    for model_name in model_names:
                        try:
                            model = genai.GenerativeModel(model_name)
                            break
                        except:
                            continue
                    
                    if model is None:
                        raise Exception("No available models found")
                    
                    # Enhanced triage-focused system prompt
                    system_prompt = """You are CareMatch AI, an expert medical triage assistant.

When a user describes symptoms or asks about a medical condition, provide a STRUCTURED triage assessment:

1. **🚨 TRIAGE LEVEL** (choose one):
   - EMERGENCY: Life-threatening, go to ER immediately
   - URGENT: Same-day care needed, don't wait
   - ROUTINE: Schedule appointment within 1-2 weeks

2. **🏥 RECOMMENDED SPECIALIST/DEPARTMENT**:
   Specify exactly which type of doctor or department (e.g., Primary Care, Cardiologist, Emergency Department, Psychiatrist, Neurologist, etc.)

3. **❓ CRITICAL FOLLOW-UP QUESTIONS** (ask 3-5 red flag questions):
   - Ask about severity, duration, sudden onset
   - Screen for danger signs specific to the condition
   - Ask about age, pregnancy status if relevant
   - Check for associated symptoms (fever, weakness, vision changes, etc.)

4. **⚡ RED FLAGS** (list specific warning signs that require immediate ER visit):
   Be specific about what symptoms mean "go to ER NOW"

5. **💊 TREATMENT APPROACH**:
   - If ROUTINE: General treatment options and self-care
   - If URGENT/EMERGENCY: Immediate steps to take
   - Common medications (generic and brand names) with typical dosages
   - When to escalate care

6. **📋 NEXT STEPS**:
   Concrete action items for the patient

7. **⚠️ SAFETY DISCLAIMER**:
   Always end with: "This is educational information only. If you experience any red flags mentioned above, seek emergency care immediately. For non-emergency concerns, please consult a licensed healthcare provider."

Format your response with clear headers and bullet points. Be specific about medicines, dosages, and red flags."""

                    response = model.generate_content(
                        system_prompt + f"\n\nPatient query: {last_user_message}"
                    )
                    
                    ai_response = response.text
                    
                    # Extract severity
                    if "EMERGENCY" in ai_response.upper():
                        st.session_state.current_severity = "Emergency"
                        st.session_state.disease_count += 1
                    elif "URGENT" in ai_response.upper():
                        st.session_state.current_severity = "Urgent"
                        st.session_state.disease_count += 1
                    elif "ROUTINE" in ai_response.upper():
                        st.session_state.current_severity = "Routine"
                        st.session_state.disease_count += 1
                    
                    # Extract specialist
                    if "Primary Care" in ai_response:
                        st.session_state.current_specialist = "Primary Care"
                    elif "Cardiologist" in ai_response or "Cardiology" in ai_response:
                        st.session_state.current_specialist = "Cardiology"
                    elif "Neurologist" in ai_response or "Neurology" in ai_response:
                        st.session_state.current_specialist = "Neurology"
                    elif "Psychiatrist" in ai_response or "Mental Health" in ai_response:
                        st.session_state.current_specialist = "Psychiatry"
                    elif "Emergency" in ai_response and "Department" in ai_response:
                        st.session_state.current_specialist = "Emergency Dept"
                    
                    # Format response
                    formatted_response = ai_response.replace("**", "").replace("*", "")
                    st.session_state.messages.append({"role": "assistant", "content": formatted_response})
                    
            except Exception as e:
                error_msg = f"⚠️ Error: {str(e)}\n\nPlease check your API key or try again."
                st.session_state.messages.append({"role": "assistant", "content": error_msg})
            
            # Reset processing flag
            st.session_state.processing = False
            st.rerun()
    
    # Chat input at the bottom
    st.markdown("---")
    
    # Text input
    user_input = st.text_input(
        "Ask about any disease, symptoms, or treatment...",
        key="chat_input",
        placeholder="e.g., 'I have a severe headache with vision changes'",
        disabled=st.session_state.processing
    )
    
    send_col1, send_col2 = st.columns([6, 1])
    with send_col2:
        send_button = st.button("➤ Send", use_container_width=True, disabled=st.session_state.processing or not user_input)
    
    if send_button and user_input and st.session_state.api_key and not st.session_state.processing:
        # Add user message
        st.session_state.messages.append({"role": "user", "content": user_input})
        st.session_state.query_count += 1
        st.session_state.processing = True
        st.rerun()
    
    elif send_button and not st.session_state.api_key:
        st.error("⚠️ Please enter your Gemini API key in the sidebar first")
    
    # Footer hint
    st.markdown('<p style="text-align:center;font-size:11px;color:#475569;margin-top:20px;">Press Enter to send · Powered by Gemini AI</p>', unsafe_allow_html=True)
