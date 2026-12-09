"""Chat web (Streamlit): login, historial por usuario y agente con RAG."""
import os
import uuid

import streamlit as st
from dotenv import load_dotenv
from supabase import create_client

import db
from agent import construir_agente

load_dotenv()
st.set_page_config(page_title="Guía Turística de Ecuador", page_icon="🇪🇨")


@st.cache_resource
def get_agent():
    return construir_agente()


@st.cache_resource
def get_supabase():
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_ANON_KEY"])


def texto(m) -> str:
    c = m.content
    if isinstance(c, list):
        return "".join(b.get("text", "") for b in c if isinstance(b, dict))
    return c or ""


# ---------- Autenticación ----------
def pantalla_login():
    st.title("🇪🇨 Guía Turística de Ecuador")
    tab_in, tab_up = st.tabs(["Iniciar sesión", "Registrarse"])
    sb = get_supabase()
    with tab_in:
        with st.form("form_login"):
            email = st.text_input("Correo")
            pw = st.text_input("Contraseña", type="password")
            enviar = st.form_submit_button("Entrar")
        if enviar:
            if not email.strip() or not pw:
                st.warning("Escribe tu correo y tu contraseña.")
            else:
                try:
                    r = sb.auth.sign_in_with_password(
                        {"email": email.strip(), "password": pw}
                    )
                    st.session_state.user = {"id": r.user.id, "email": r.user.email}
                    st.rerun()
                except Exception as e:
                    st.error(f"No se pudo iniciar sesión: {e}")
    with tab_up:
        with st.form("form_registro"):
            email = st.text_input("Correo", key="su_email")
            pw = st.text_input("Contraseña (mín. 6)", type="password", key="su_pw")
            crear = st.form_submit_button("Crear cuenta")
        if crear:
            if not email.strip() or len(pw) < 6:
                st.warning("Escribe un correo y una contraseña de al menos 6 caracteres.")
            else:
                try:
                    sb.auth.sign_up({"email": email.strip(), "password": pw})
                    st.success("Cuenta creada. Ahora inicia sesión.")
                except Exception as e:
                    st.error(f"No se pudo registrar: {e}")


if "user" not in st.session_state:
    pantalla_login()
    st.stop()

user = st.session_state.user
agent = get_agent()

# ---------- Barra lateral: conversaciones ----------
with st.sidebar:
    st.caption(f"Sesión: {user['email']}")
    if st.button("➕ Nueva conversación", use_container_width=True):
        st.session_state.thread_id = None
        st.rerun()
    st.divider()
    for c in db.listar_conversaciones(user["id"]):
        if st.button(c["titulo"], key=c["thread_id"], use_container_width=True):
            st.session_state.thread_id = c["thread_id"]
            st.rerun()
    st.divider()
    if st.button("Cerrar sesión"):
        st.session_state.clear()
        st.rerun()

st.title("🇪🇨 Guía Turística de Ecuador")
thread_id = st.session_state.get("thread_id")

# ---------- Historial de la conversación abierta ----------
if thread_id:
    if not db.es_dueno(thread_id, user["id"]):  # aislamiento por usuario
        st.session_state.thread_id = None
        st.error("No tienes acceso a esa conversación.")
        st.stop()
    estado = agent.get_state({"configurable": {"thread_id": thread_id}})
    for m in estado.values.get("messages", []):
        if m.type in ("human", "ai") and texto(m):
            with st.chat_message("user" if m.type == "human" else "assistant"):
                st.markdown(texto(m))

# ---------- Nueva pregunta ----------
if prompt := st.chat_input("Pregunta sobre turismo en Ecuador o el clima…"):
    if not thread_id:
        thread_id = str(uuid.uuid4())
        st.session_state.thread_id = thread_id
        db.crear_conversacion(thread_id, user["id"], prompt)
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Pensando…"):
            res = agent.invoke(
                {"messages": [{"role": "user", "content": prompt}]},
                config={"configurable": {"thread_id": thread_id}},
            )
        st.markdown(texto(res["messages"][-1]))
    st.rerun()
