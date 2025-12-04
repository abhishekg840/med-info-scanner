import streamlit as st
import os
import google.generativeai as genai
from dotenv import load_dotenv
from PIL import Image
from fpdf import FPDF
import tempfile
import asyncio
import edge_tts

# 1. Configuration Setup
load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

st.set_page_config(page_title="MedInfo Pro", page_icon="🏥", layout="wide")

if not api_key:
    st.error("❌ API Key missing! Check .env file.")
    st.stop()

genai.configure(api_key=api_key)

# 2. PROFESSIONAL CSS (Fixed for Dark Mode Visibility) 👁️
st.markdown("""
    <style>
    /* 1. Force Light Theme Background & Dark Text */
    [data-testid="stAppViewContainer"] {
        background-color: #f4f7f6;
    }
    
    /* Sabhi Text ko Black Karo (Important Fix) */
    h1, h2, h3, h4, h5, h6, p, span, label, div {
        color: #2c3e50 !important;
    }
    
    /* 2. Banner Style (Iska text White hi rakhna hai) */
    .medical-banner {
        background: linear-gradient(135deg, #0061f2 0%, #00c6ff 100%);
        padding: 20px;
        border-radius: 0px 0px 20px 20px;
        text-align: center;
        margin-bottom: 30px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .medical-banner h1 {
        color: white !important;
        font-family: 'Segoe UI', sans-serif;
        font-weight: 700;
        margin: 0;
        font-size: 2.5rem;
    }
    .medical-banner p {
        color: rgba(255,255,255,0.9) !important;
        font-size: 1.1rem;
        margin-top: 5px;
    }

    /* 3. Input Card Styling */
    .input-card {
        background: white;
        padding: 20px;
        border-radius: 12px;
        border: 1px solid #e0e0e0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        margin-bottom: 20px;
    }

    /* 4. Professional Button */
    div.stButton > button {
        background-color: #0056b3;
        color: white !important; /* Button text white */
        border: none;
        padding: 10px 20px;
        border-radius: 8px;
        font-weight: 600;
        width: 100%;
    }
    div.stButton > button:hover {
        background-color: #004494;
    }
    
    /* 5. Result Report Styling */
    .medical-report {
        background-color: white;
        border-left: 6px solid #00c6ff;
        padding: 30px;
        border-radius: 10px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.05);
        font-family: 'Arial', sans-serif;
        margin-top: 20px;
    }
    .disclaimer-box {
        background-color: #fff3cd;
        border: 1px solid #ffeeba;
        color: #856404 !important;
        padding: 10px;
        border-radius: 5px;
        margin-top: 20px;
        font-size: 0.9rem;
    }
    .disclaimer-box b {
        color: #856404 !important;
    }
    </style>
""", unsafe_allow_html=True)

# 3. Logic & Functions
SYSTEM_PROMPT = """
You are a top-tier Medical AI Assistant. Analyze the image and provide:
1. Medicine Name & Salts.
2. Uses (in simple Hinglish).
3. Dosage Guide.
4. Side Effects.
FORMAT: Markdown with clear headings.
"""

async def generate_neural_voice(text, filename):
    voice = "hi-IN-SwaraNeural" 
    clean_text = text.replace("*", "").replace("#", "").replace("-", "").replace("Disclaimer:", "")
    communicate = edge_tts.Communicate(clean_text, voice)
    await communicate.save(filename)

def create_audio_neural(text):
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
            temp_filename = fp.name
        asyncio.run(generate_neural_voice(text, temp_filename))
        return temp_filename
    except: return None

class PDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 12)
        self.cell(0, 10, 'MedInfo Pro Report', 0, 1, 'C')
    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

def create_pdf(text):
    pdf = PDF()
    pdf.add_page()
    pdf.set_font("Arial", size=11)
    clean_text = text.encode('latin-1', 'replace').decode('latin-1')
    pdf.multi_cell(0, 10, clean_text)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as fp:
        pdf.output(fp.name)
        return fp.name

def get_gemini_response(image, prompt):
    try:
        model = genai.GenerativeModel('gemini-2.0-flash')
        response = model.generate_content([prompt, image])
        return response.text
    except Exception as e:
        return f"Error: {e}"

# 4. UI Layout

# -- Top Banner --
st.markdown("""
    <div class="medical-banner">
        <h1>🩺 MedInfo Pro</h1>
        <p>Advanced Medical Analysis & Assistance System</p>
    </div>
""", unsafe_allow_html=True)

# -- Main Layout --
col1, col2 = st.columns([1, 2])

with col1:
    # Custom HTML Container for styling
    st.markdown('<div class="input-card">', unsafe_allow_html=True)
    st.markdown("### 📋 Input Details")
    st.info("Select input source below:")
    
    input_option = st.radio("Mode:", ["📷 Live Camera", "📁 Upload Image"])
    
    image = None
    if input_option == "📷 Live Camera":
        camera_image = st.camera_input("Capture Prescription/Medicine")
        if camera_image: image = Image.open(camera_image)
    else:
        uploaded_file = st.file_uploader("Upload File", type=["jpg", "png", "jpeg"])
        if uploaded_file: image = Image.open(uploaded_file)
    
    st.markdown('</div>', unsafe_allow_html=True) # Close input card

    if image:
        if st.button("🔍 ANALYZE REPORT"):
            with st.spinner("🏥 Analyzing Medical Data..."):
                result = get_gemini_response(image, SYSTEM_PROMPT)
                st.session_state['result'] = result
                pdf_file = create_pdf(result)
                st.session_state['pdf_path'] = pdf_file
                audio_file = create_audio_neural(result)
                st.session_state['audio_path'] = audio_file

with col2:
    if 'result' in st.session_state:
        st.markdown(f"""
        <div class="medical-report">
            <h2 style="color:#0056b3; text-align:center;">🏥 Analysis Report</h2>
            <hr>
            {st.session_state['result']} 
            
            <div class="disclaimer-box">
                ⚠️ <b>Disclaimer:</b> This AI report is for informational purposes only. Consult a doctor before use.
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        act_col1, act_col2 = st.columns(2)
        
        with act_col1:
            if 'audio_path' in st.session_state:
                st.audio(st.session_state['audio_path'], format="audio/mp3")
                st.caption("🔊 Listen to Doctor's Note")
        
        with act_col2:
            if 'pdf_path' in st.session_state:
                with open(st.session_state['pdf_path'], "rb") as f:
                    st.download_button("📄 Download Report", f, "Medical_Report.pdf", "application/pdf")
    
    else:
        # Placeholder styling
        st.markdown("""
        <div class="medical-report" style="text-align:center; padding:50px; color:#666;">
            <h3 style="color:#ccc;">Waiting for Input...</h3>
            <p>Please upload a medicine strip or prescription to see the analysis here.</p>
        </div>
        """, unsafe_allow_html=True)