import streamlit as st
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold
import os
import glob
from pypdf import PdfReader 

# --- API KEY ---
API_KEY = "AIzaSyDFO1--Yqxh_D2Y1Nn0w5JM7GG9UO4z1-8" 

# --- AYARLAR ---
genai.configure(api_key=API_KEY)
st.set_page_config(page_title="CTIS AI", page_icon="🤖", layout="wide")

# --- CSS İLE SABİTLEME VE HİZALAMA (EN ÖNEMLİ KISIM) ---
st.markdown("""
    <style>
    /* 1. "+" Butonunu Sayfanın Sol Altına ÇİVİLE (Fixed) */
    [data-testid='stFileUploader'] {
        position: fixed !important;
        bottom: 40px !important; /* Aşağıdan mesafe (Chat bar ile hizalamak için) */
        left: 20px !important;   /* Soldan mesafe */
        width: 44px !important;
        height: 44px !important;
        z-index: 100000 !important; /* En üstte dursun */
    }

    /* 2. Uploader Alanını Yuvarlak Butona Çevir */
    [data-testid='stFileUploader'] section {
        padding: 0 !important;
        min-height: 44px !important;
        height: 44px !important;
        border: 1px solid #444 !important;
        border-radius: 50% !important;
        background-color: #1E1E1E !important;
        display: flex !important;
        justify-content: center !important;
        align-items: center !important;
        box-shadow: 0px 4px 10px rgba(0,0,0,0.3) !important;
    }

    /* 3. İçindeki gereksiz yazıları yok et */
    [data-testid='stFileUploader'] section > div,
    [data-testid='stFileUploader'] section > label,
    [data-testid='stFileUploaderInstructions'],
    [data-testid='stFileUploader'] small,
    [data-testid='stFileUploader'] button {
        display: none !important;
    }

    /* 4. '+' İkonunu Ekle ve Ortala */
    [data-testid='stFileUploader'] section::after {
        content: '+';
        color: #d1d1d1;
        font-family: 'Arial', sans-serif;
        font-size: 28px;
        font-weight: 300;
        margin-top: -3px; /* Optik hizalama */
    }

    /* 5. Hover Efekti */
    [data-testid='stFileUploader'] section:hover {
        background-color: #333 !important;
        border-color: #888 !important;
        cursor: pointer;
    }

    /* 6. Chat Input Barını Sağa İtele (Butonun üstüne binmesin) */
    [data-testid="stChatInput"] {
        padding-left: 60px !important; /* Soldan boşluk bırak */
    }
    
    /* 7. Dosya ismini ve silme butonunu gizle (Temiz görünüm) */
    [data-testid='stFileUploaderFileName'], 
    [data-testid='stFileUploaderDeleteBtn'] {
        display: none !important;
    }
    </style>
    """, unsafe_allow_html=True)

SAFETY_SETTINGS = {
    HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
}

SYSTEM_PROMPT = "Sen CTIS öğrencileri için uzman bir asistansın. Kısa ve öz cevap ver."

# --- FONKSİYONLAR ---
def extract_text_from_pdf(file):
    reader = PdfReader(file)
    text = ""
    for page in reader.pages:
        if page.extract_text(): text += page.extract_text() + "\n"
    return text

def load_selected_files(selected_filenames, local_folder="ders_notlari"):
    files_content = {}
    for filename in selected_filenames:
        try:
            path = os.path.join(local_folder, filename)
            if filename.lower().endswith('.pdf'):
                files_content[filename] = extract_text_from_pdf(path)
            else:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    files_content[filename] = f.read()
        except: pass
    return files_content

# --- ARAYÜZ ---
if "messages" not in st.session_state: st.session_state.messages = []

with st.sidebar:
    st.header("🗂️ Materyaller")
    if not os.path.exists("ders_notlari"): os.makedirs("ders_notlari")
    files = [os.path.basename(x) for x in glob.glob("ders_notlari/*.*")]
    selected = st.multiselect("Konuları seç:", files)
    
    if st.button("🚀 Yükle"):
        if selected:
            with st.spinner("Yükleniyor..."):
                data = load_selected_files(selected)
                model = genai.GenerativeModel("gemini-2.5-flash", system_instruction=SYSTEM_PROMPT, safety_settings=SAFETY_SETTINGS)
                intro = "Notlar:\n" + "\n".join([f"-- {k} --\n{v[:20000]}..." for k, v in data.items()])
                st.session_state.chat = model.start_chat(history=[{"role": "user", "parts": [intro]}, {"role": "model", "parts": ["Ok."]}])
                st.session_state.messages = []
                st.success("Yüklendi!")

# --- CHAT ---
if "chat" not in st.session_state:
    st.info("👈 Soldan notları yükle kanka.")
    st.stop()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"] if msg["role"] != "model" else "assistant"):
        st.markdown(msg["content"])

# --- ALT BAR YAPISI ---
# Artık st.columns kullanmıyoruz! CSS ile konumlama yapıyoruz.
# Dosya yükleyiciyi herhangi bir yere koyabiliriz, CSS onu alıp en alta taşıyacak.
uploaded_file = st.file_uploader("", type=["pdf", "txt"], label_visibility="collapsed")

# Chat Input zaten otomatil olarak en alta yapışır.
prompt = st.chat_input("Sorunu yaz...")

if prompt:
    final_prompt = prompt
    extra_info = ""
    if uploaded_file:
        st.toast(f"Dosya: {uploaded_file.name}", icon="✅")
        with st.spinner("Okunuyor..."):
            txt = extract_text_from_pdf(uploaded_file) if uploaded_file.name.endswith('.pdf') else uploaded_file.read().decode()
            final_prompt = f"EK: {uploaded_file.name}\n{txt[:10000]}\n\nSORU: {prompt}"
            extra_info = f" `+ {uploaded_file.name}`"

    st.session_state.messages.append({"role": "user", "content": prompt + extra_info})
    with st.chat_message("user"): 
        st.markdown(prompt)
        if uploaded_file: st.caption(f"📂 {uploaded_file.name}")

    with st.chat_message("assistant"):
        ph = st.empty()
        full_res = ""
        try:
            res = st.session_state.chat.send_message(final_prompt, stream=True)
            for chunk in res:
                if chunk.text:
                    full_res += chunk.text
                    ph.markdown(full_res + "▌")
            ph.markdown(full_res)
            st.session_state.messages.append({"role": "model", "content": full_res})
        except Exception as e: st.error(f"Hata: {e}")