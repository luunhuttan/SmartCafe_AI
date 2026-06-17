import streamlit as st
import base64

def get_base64_of_bin_file(bin_file):
    try:
        with open(bin_file, 'rb') as f:
            data = f.read()
        return base64.b64encode(data).decode()
    except Exception:
        return ""

def inject_custom_css():
    """
    Injects minimalist, premium SaaS CSS for 'Tiệm Cà phê Hỷ'.
    Focuses on Serif headings, flat elegant cards, solid coffee branding, and hiding Streamlit defaults.
    """
    try:
        st.logo("assets/logo.jpg")
    except AttributeError:
        # Fallback for Streamlit versions < 1.36
        st.sidebar.image("assets/logo.jpg", use_container_width=True)
        
    css_string = """
        <style>
        /* Import Google Fonts: Lora for headings, Inter for body */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&family=Lora:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap');

        /* 1. Global Typography & Background */
        html, body, [class*="css"] {
            font-family: 'Inter', sans-serif !important;
            color: #3A2318 !important;
        }

        h1, h2, h3, h4, h5, h6, .hero-header h1 {
            font-family: 'Lora', serif !important;
            color: #2D1A11 !important;
        }

        /* Clean off-white paper background */
        .stApp {
            background-color: #FDFBF7 !important;
        }

        /* 2. Hide only Streamlit footer branding */
        footer {visibility: hidden;}
        .stDeployButton {display: none;}
        
        /* 3. Sidebar Styling */
        [data-testid="stSidebar"] {
            background-color: #F6F3E9 !important;
            border-right: 1px solid #EAE0D5 !important;
        }
        
        /* Sidebar items */
        [data-testid="stSidebarNav"] span {
            font-family: 'Inter', sans-serif;
            font-weight: 500;
            color: #4A2E1B;
            font-size: 0.95rem;
        }

        /* 4. Hero Header area */
        .hero-header {
            padding: 2rem 0 1rem 0;
            border-bottom: 1px solid #EAE0D5;
            margin-bottom: 2rem;
        }
        .hero-header h1 {
            font-size: 2.6rem;
            font-weight: 600;
            letter-spacing: -0.5px;
            margin-bottom: 0.5rem;
        }
        .hero-header p {
            font-size: 1.1rem;
            color: #795548;
            font-weight: 300;
            margin: 0;
        }

        /* 5. Minimalist Flat Cards */
        .flat-card {
            background: #FFFFFF;
            border: 1px solid #EAE0D5;
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: 0 4px 12px rgba(58, 35, 24, 0.03);
            transition: all 0.2s ease;
            height: 100%;
        }
        .flat-card:hover {
            box-shadow: 0 8px 24px rgba(58, 35, 24, 0.06);
            border-color: #D7C6B0;
        }

        .metric-card {
            text-align: left;
            display: flex;
            flex-direction: column;
            justify-content: center;
        }
        .metric-icon {
            font-size: 1.8rem;
            margin-bottom: 0.8rem;
            background: #FDFBF7;
            width: 45px;
            height: 45px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 8px;
            border: 1px solid #EAE0D5;
        }
        .metric-value {
            font-size: 2rem;
            font-weight: 600;
            color: #2D1A11;
            line-height: 1.2;
            font-family: 'Inter', sans-serif;
            letter-spacing: -0.5px;
        }
        .metric-title {
            font-weight: 500;
            color: #795548;
            font-size: 0.95rem;
            margin: 0.2rem 0;
        }

        /* 6. Professional Buttons */
        div.stButton > button[kind="primary"] {
            background-color: #5E270A !important;
            color: white !important;
            border: 1px solid #4A1E07 !important;
            border-radius: 8px !important;
            padding: 0.5rem 1.2rem !important;
            font-weight: 500 !important;
            box-shadow: 0 2px 6px rgba(94, 39, 10, 0.15) !important;
            transition: all 0.2s ease !important;
        }
        div.stButton > button[kind="primary"]:hover {
            background-color: #7A360F !important;
            box-shadow: 0 4px 10px rgba(94, 39, 10, 0.2) !important;
            border-color: #5E270A !important;
        }
        
        div.stButton > button[kind="secondary"] {
            background-color: #FFFFFF !important;
            color: #5E270A !important;
            border: 1px solid #D7C6B0 !important;
            border-radius: 8px !important;
            font-weight: 500 !important;
            padding: 0.5rem 1.2rem !important;
            transition: all 0.2s ease !important;
            box-shadow: 0 1px 3px rgba(0,0,0,0.02) !important;
        }
        div.stButton > button[kind="secondary"]:hover {
            border-color: #C9663B !important;
            color: #C9663B !important;
            background-color: #FDFBF7 !important;
        }

        /* 7. Dataframes & Tables */
        [data-testid="stDataFrame"] {
            border-radius: 12px;
            border: 1px solid #EAE0D5;
        }

        /* 8. Expander & Containers */
        [data-testid="stExpander"] {
            background-color: #FFFFFF;
            border-radius: 12px;
            border: 1px solid #EAE0D5;
            box-shadow: 0 1px 4px rgba(0,0,0,0.02);
        }
        [data-testid="stExpander"] summary {
            font-family: 'Inter', sans-serif;
            font-weight: 500;
            color: #3A2318;
        }
        
        /* 9. Forms & Inputs */
        input, select, textarea {
            border-radius: 8px !important;
            border: 1px solid #D7C6B0 !important;
            background-color: #FFFFFF !important;
        }
        input:focus, select:focus, textarea:focus {
            border-color: #7A8948 !important;
            box-shadow: 0 0 0 2px rgba(122, 137, 72, 0.15) !important;
        }

        /* 10. Info Alerts semantic colors */
        .info-alert {
            background-color: #F6F3E9;
            border-left: 4px solid #795548;
            padding: 1rem 1.2rem;
            border-radius: 0 8px 8px 0;
            font-size: 0.95rem;
            color: #4A2E1B;
            margin-bottom: 1rem;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .success-alert {
            background-color: #F1F4EB;
            border-left: 4px solid #7A8948;
            color: #4A5D23;
        }
        .warning-alert {
            background-color: #FAF2EF;
            border-left: 4px solid #C9663B;
            color: #A43922;
        }

        /* Adjust standard metric visually */
        [data-testid="stMetricValue"] {
            font-weight: 600 !important;
            font-size: 2rem !important;
            color: #2D1A11 !important;
            font-family: 'Inter', sans-serif !important;
            letter-spacing: -0.5px;
        }
        [data-testid="stMetricLabel"] {
            font-weight: 500 !important;
            color: #795548 !important;
            font-size: 0.9rem !important;
        }
        </style>
        """
    
    st.markdown(css_string, unsafe_allow_html=True)
