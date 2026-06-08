import streamlit as st
import requests

API_URL = "http://localhost:8000"

st.set_page_config(page_title="KrishiMitra AI", page_icon="🌾", layout="centered")

# Initialize session state
if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None
if "current_page" not in st.session_state:
    st.session_state.current_page = "auth"

# Routing
def navigate_to(page):
    st.session_state.current_page = page
    st.rerun()

def logout():
    st.session_state.logged_in_user = None
    st.session_state.current_page = "auth"
    st.rerun()

# --- Auth Page ---
if st.session_state.current_page == "auth":
    st.title("🌾 Welcome to KrishiMitra")
    st.markdown("Your AI agricultural assistant.")
    
    tab1, tab2 = st.tabs(["Login", "Register New Farmer"])
    
    with tab1:
        st.subheader("Login")
        phone_login = st.text_input("Enter Registered Phone Number")
        if st.button("Login"):
            if not phone_login:
                st.warning("Please enter a phone number.")
            else:
                try:
                    res = requests.get(f"{API_URL}/profiles/login/{phone_login}")
                    if res.status_code == 200:
                        st.session_state.logged_in_user = res.json()
                        st.success(f"Welcome back, {st.session_state.logged_in_user['name']}!")
                        navigate_to("chat")
                    else:
                        st.error("Profile not found. Please register.")
                except Exception as e:
                    st.error("Cannot connect to backend.")
                
    with tab2:
        st.subheader("Create Profile")
        with st.form("register_form"):
            name = st.text_input("Name")
            phone = st.text_input("Phone Number")
            pref = st.selectbox("Notification Preference", ["sms", "whatsapp"])
            loc = st.text_input("Location (e.g., Pune)")
            crops = st.text_input("Crops (comma separated)")
            
            if st.form_submit_button("Register"):
                if not name or not phone:
                    st.error("Name and Phone are required!")
                else:
                    payload = {
                        "name": name,
                        "phone_number": phone,
                        "notification_preference": pref,
                        "location": loc,
                        "crops": crops,
                        "wants_daily_prices": 0,
                        "wants_govt_schemes": 0
                    }
                    try:
                        res = requests.post(f"{API_URL}/profiles", json=payload)
                        if res.status_code == 200:
                            st.session_state.logged_in_user = res.json()
                            st.success("Registration successful!")
                            navigate_to("preferences")
                        else:
                            st.error(f"Failed to create: {res.text}")
                    except Exception as e:
                        st.error("Cannot connect to backend.")

# --- Preferences Page ---
elif st.session_state.current_page == "preferences":
    user = st.session_state.logged_in_user
    st.title("⚙️ Notification Preferences")
    st.write(f"Hello **{user['name']}**, customize what updates you'd like to receive.")
    
    wants_daily = st.checkbox("Send me daily market prices", value=bool(user.get("wants_daily_prices", False)))
    wants_schemes = st.checkbox("Alert me about new Government Schemes", value=bool(user.get("wants_govt_schemes", False)))
    
    if st.button("Save & Continue to Chat", type="primary"):
        payload = {
            "wants_daily_prices": 1 if wants_daily else 0,
            "wants_govt_schemes": 1 if wants_schemes else 0
        }
        try:
            res = requests.put(f"{API_URL}/profiles/{user['id']}", json=payload)
            if res.status_code == 200:
                st.session_state.logged_in_user = res.json() # refresh data
                navigate_to("chat")
            else:
                st.error("Failed to update preferences.")
        except Exception as e:
             st.error("Cannot connect to backend.")
             
    if st.button("Skip for now"):
        navigate_to("chat")

# --- Chat Page ---
elif st.session_state.current_page == "chat":
    user = st.session_state.logged_in_user
    
    # Sidebar
    with st.sidebar:
        st.write(f"👤 Logged in as: **{user['name']}**")
        st.write(f"📞 {user['phone_number']}")
        if st.button("Change Preferences"):
            navigate_to("preferences")
        if st.button("Logout"):
            logout()
            
    st.title("🌾 Ask KrishiMitra")
    
    with st.expander("⚙️ Request Settings", expanded=False):
        col1, col2 = st.columns(2)
        with col1:
            input_type = st.selectbox("Simulate Input Type", ["sms", "voice", "app"])
        with col2:
            user_category = st.selectbox("User Category", ["B (Keypad)", "A (Smartphone)"])
        override_loc = st.text_input("Override Location (Optional)", placeholder="Leave blank to use profile default")

    query = st.text_area("What is your question?", placeholder="e.g., What is the onion price in Pune?")

    if st.button("Send Query", type="primary"):
        if not query.strip():
            st.warning("Please enter a query.")
        else:
            category_code = "A" if "Smartphone" in user_category else "B"
            payload = {
                "query": query,
                "input_type": input_type,
                "user_category": category_code,
                "farmer_id": user["id"]
            }
            if override_loc:
                payload["location"] = override_loc
                
            with st.spinner("Processing through KrishiMitra Pipeline..."):
                try:
                    response = requests.post(f"{API_URL}/query", json=payload)
                    response.raise_for_status()
                    data = response.json()
                    
                    st.subheader("Final Response")
                    st.info(data.get("delivery", {}).get("full_text", "No answer available."))
                    
                    mock_notif = data.get("delivery", {}).get("notification_status")
                    if mock_notif:
                        st.success(f"🔔 {mock_notif}")
                    
                    if input_type == "sms":
                        st.subheader("📱 SMS Preview")
                        st.code(data.get("delivery", {}).get("sms_text", ""), language="text")
                    
                    with st.expander("🔍 View Full Pipeline Trace"):
                        st.json(data)
                except Exception as e:
                    st.error(f"Error connecting to API. Is FastAPI running? {e}")
