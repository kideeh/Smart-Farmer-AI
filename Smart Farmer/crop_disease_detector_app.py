# ============================================================
# SMART FARMER AI DETECTOR – SINGLE FILE VERSION
# ============================================================

import streamlit as st
import json, os, random
from datetime import datetime
from PIL import Image
import numpy as np
try:
    import tensorflow as tf
except ImportError:
    tf = None

# ---------- App Setup ----------
st.set_page_config(page_title="Smart Farmer AI", layout="centered")

# ---------- Styling ----------
PAGE_BG = """
<style>
body { background-color: #e8f5e9; }
div.stButton > button {
    background-color: #2e7d32; color: white; border-radius: 12px; height: 3em; width: 100%;
}
div.stButton > button:hover { background-color: #388e3c; }
.card { background-color: white; padding: 1.2em; border-radius: 15px; box-shadow: 0px 4px 8px rgba(0,0,0,0.1); }
h1,h2,h3 { color: #1b5e20; text-align:center; }
</style>
"""
st.markdown(PAGE_BG, unsafe_allow_html=True)

# ---------- Constants ----------
USERS_FILE = "users.json"
FREE_SCANS = 2

# ---------- Helpers ----------
def load_users():
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE,"w") as f: json.dump({}, f)
    with open(USERS_FILE,"r") as f: return json.load(f)

def save_users(users):
    with open(USERS_FILE,"w") as f: json.dump(users,f,indent=2)

def generate_code(): return str(random.randint(1000,9999))

def go_to(page): st.session_state.page = page

def get_user(email): return load_users().get(email)

def update_user(email, data):
    users = load_users()
    users[email] = data
    save_users(users)

# ---------- Load Model ----------
@st.cache_resource
def load_model():
    if tf is None:
        st.warning("⚠️ TensorFlow not available — using demo predictions.")
        return None
    try:
        model = tf.keras.models.load_model("model.h5")
        st.success("✅ AI Model loaded successfully")
        return model
    except Exception as e:
        st.warning(f"⚠️ Model not found or failed to load ({e}). Using demo predictions.")
        return None

model = load_model()

# ---------- Session ----------
if "page" not in st.session_state: st.session_state.page="login"
if "current_user" not in st.session_state: st.session_state.current_user=None

# ---------- Login ----------
def show_login():
    st.title("🌿 Smart Farmer AI")
    st.subheader("Welcome to Crop Disease Detector")
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        user = get_user(email)
        if not user: st.error("Account not found. Register first.")
        elif user["password"] != password: st.error("Incorrect password.")
        elif not user["verified"]: 
            st.warning("Account not verified. Enter verification code.")
            st.session_state.pending_email=email
            go_to("verify")
        else:
            st.session_state.current_user=email
            st.success("Login successful!")
            go_to("subscription")

    st.markdown("</div>", unsafe_allow_html=True)
    col1,col2=st.columns(2)
    with col1:
        if st.button("Create Account"): go_to("register")
    with col2:
        if st.button("Forgot Password?"): go_to("forgot")

# ---------- Register ----------
def show_register():
    st.title("🌾 Create Account")
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    email = st.text_input("Email")
    password = st.text_input("Password", type="password")
    if st.button("Register"):
        users = load_users()
        if email in users: st.warning("Email already registered")
        else:
            code = generate_code()
            users[email] = {
                "password":password,
                "verified":False,
                "verification_code":code,
                "free_scans_left":FREE_SCANS,
                "subscription":None,
                "registered_at":datetime.now().isoformat()
            }
            save_users(users)
            st.session_state.pending_email=email
            st.success("Account created! Verification code below:")
            st.info(f"**{code}**")
            go_to("verify")
    st.markdown("</div>", unsafe_allow_html=True)
    if st.button("Back to Login"): go_to("login")

# ---------- Verification ----------
def show_verification():
    email = st.session_state.get("pending_email")
    if not email: go_to("login"); return
    st.title("✅ Verify Account")
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    code_entered = st.text_input("Enter verification code")
    user = get_user(email)
    if st.button("Verify"):
        if code_entered == user.get("verification_code"):
            user["verified"]=True
            update_user(email,user)
            st.success("Verified! You can now login.")
            go_to("login")
        else: st.error("Wrong code")
    st.markdown("</div>", unsafe_allow_html=True)
    if st.button("Back to Login"): go_to("login")

# ---------- Forgot Password ----------
def show_forgot_password():
    st.title("🔑 Forgot Password")
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    email=st.text_input("Enter your email")
    if st.button("Send Reset Code"):
        users=load_users()
        if email not in users: st.error("Email not registered")
        else:
            code=generate_code()
            users[email]["reset_code"]=code
            save_users(users)
            st.session_state.reset_email=email
            st.success(f"Reset code: **{code}**")
            go_to("reset")
    st.markdown("</div>", unsafe_allow_html=True)
    if st.button("Back to Login"): go_to("login")

# ---------- Reset Password ----------
def show_reset_password():
    email=st.session_state.get("reset_email")
    if not email: go_to("login"); return
    st.title("🔒 Reset Password")
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    code=st.text_input("Enter reset code")
    new_pass=st.text_input("New password", type="password")
    user=get_user(email)
    if st.button("Reset Password"):
        if user and code==user.get("reset_code"):
            user["password"]=new_pass
            user.pop("reset_code",None)
            update_user(email,user)
            st.success("Password reset successful!")
            go_to("login")
        else: st.error("Invalid reset code")
    st.markdown("</div>", unsafe_allow_html=True)
    if st.button("Back to Login"): go_to("login")

# ---------- Subscription ----------
def show_subscription():
    st.title("💳 Subscription Plans")
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    user = get_user(st.session_state.current_user)
    free_left=user.get("free_scans_left",0)
    st.info(f"Free scans left: {free_left}")
    if free_left<=0:
        st.subheader("Select a plan:")
        cols=st.columns(4)
        plans=["Daily","Weekly","Monthly","Yearly"]
        for i,plan in enumerate(plans):
            with cols[i]:
                st.markdown(f"### {plan}\n₵{(i+1)*50}")
                if st.button(f"Select {plan}",key=plan):
                    user["subscription"]=plan
                    update_user(st.session_state.current_user,user)
                    st.success(f"{plan} plan activated!")
                    go_to("scan")
    else:
        if st.button("Continue to Scan"): go_to("scan")
    st.markdown("</div>", unsafe_allow_html=True)
    if st.button("Logout"): st.session_state.current_user=None; go_to("login")

# ---------- AI Prediction ----------
def ai_predict(image):
    if model is None:
        diseases=[("Blight","Use Mancozeb"),("Rust","Use Propiconazole"),("Healthy","No action needed")]
        d=random.choice(diseases)
        return d[0],random.randint(85,99),d[1]
    img=Image.open(image).resize((224,224))
    img_array=np.expand_dims(np.array(img)/255.0,0)
    preds=model.predict(img_array)
    idx=np.argmax(preds)
    conf=float(np.max(preds)*100)
    classes=["Healthy","Blight","Rust"]
    disease=classes[idx] if idx<len(classes) else "Unknown"
    recs={"Healthy":"No action needed","Blight":"Use Mancozeb","Rust":"Use Propiconazole"}
    return disease,conf,recs.get(disease,"Consult agronomist")

# ---------- Scan ----------
def show_scan():
    user=get_user(st.session_state.current_user)
    if not user: go_to("login"); return
    st.title("📷 Scan Your Crop")
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    img_file=st.camera_input("Take Photo") or st.file_uploader("Upload Image",type=["jpg","png","jpeg"])
    if img_file:
        if user["free_scans_left"]>0:
            user["free_scans_left"]-=1
            update_user(st.session_state.current_user,user)
        elif not user.get("subscription"):
            st.warning("Free scans used! Subscribe first.")
            go_to("subscription")
            return
        st.image(img_file,caption="Your Crop Image",use_container_width=True)
        st.write("Analyzing...")
        disease,conf,advice=ai_predict(img_file)
        st.success(f"Prediction: {disease}")
        st.info(f"Confidence: {conf:.2f}%")
        st.write(f"Recommended Action: {advice}")
    st.markdown("</div>", unsafe_allow_html=True)
    if st.button("Back to Subscription"): go_to("subscription")
    if st.button("Logout"): st.session_state.current_user=None; go_to("login")

# ---------- Router ----------
pages={"login":show_login,"register":show_register,"verify":show_verification,
       "forgot":show_forgot_password,"reset":show_reset_password,
       "subscription":show_subscription,"scan":show_scan}
pages.get(st.session_state.page,show_login)()
