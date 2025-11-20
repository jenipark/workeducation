import streamlit as st

def init_session_state():
    """Initialize session state variables."""
    if 'logged_in_user' not in st.session_state:
        st.session_state['logged_in_user'] = None
    if 'current_view' not in st.session_state:
        st.session_state['current_view'] = 'login'  # Start at login
    if 'test_data' not in st.session_state:
        st.session_state['test_data'] = None