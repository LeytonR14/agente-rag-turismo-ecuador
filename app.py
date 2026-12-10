"""Chat web (Streamlit): login, historial por usuario y agente con RAG."""
import html
import os
import uuid

import streamlit as st
from dotenv import load_dotenv
from supabase import create_client

from langchain_core.messages import ToolMessage

import db
from agent import construir_agente

load_dotenv()
st.set_page_config(page_title="Guía Turística de Ecuador", page_icon="🧭", layout="centered")

SUGERENCIAS = [
    "¿Qué hay para ver en Manta?",
    "¿Qué lugares recomiendas en las Islas Galápagos?",
    "¿Qué clima hace hoy en Guayaquil?",
]

# ---------------------------------------------------------------- estilos
ESTILOS_COMUNES = """
<style>
header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
</style>
"""

ESTILOS_LOGIN = """
<style>
.stApp { background: linear-gradient(135deg, #5aa5b2 0%, #a6dbe6 55%, #cbf1fb 100%); }
.block-container {
    position: relative; max-width: 410px !important;
    margin: 6rem auto 2rem !important; padding: 2.4rem 2.2rem 2.2rem !important;
    background: linear-gradient(165deg, #4aa4b2 0%, #2f8896 100%);
    border-radius: 6px; box-shadow: 0 18px 45px rgba(11, 42, 85, .35);
}
.titulo-login { text-align: center; color: #fff; margin: 0 0 .2rem; font-size: 1.25rem; font-weight: 700; }
.sub-login { text-align: center; color: rgba(255,255,255,.85); font-size: .85rem; margin-bottom: .6rem; }

/* pestañas */
.stTabs [data-baseweb="tab-list"] { gap: 1.2rem; justify-content: center; }
.stTabs button[data-baseweb="tab"] p { color: rgba(255,255,255,.75); font-weight: 600; }
.stTabs button[data-baseweb="tab"][aria-selected="true"] p { color: #fff; }
.stTabs [data-baseweb="tab-highlight"] { background: #fff; }
.stTabs [data-baseweb="tab-border"] { background: rgba(255,255,255,.3); }

/* formulario sin caja */
[data-testid="stForm"] { border: none; padding: 0; background: transparent; }
[data-testid="stForm"] label p { color: #fff !important; font-size: .9rem; }

/* campos con línea inferior */
[data-baseweb="input"], [data-baseweb="base-input"] { background: transparent !important; }
[data-baseweb="input"] {
    border: none !important; border-bottom: 1.5px solid rgba(255,255,255,.9) !important;
    border-radius: 0 !important;
}
[data-baseweb="input"] input {
    color: #fff !important; -webkit-text-fill-color: #fff !important; background: transparent !important;
}
[data-baseweb="input"] input:-webkit-autofill {
    -webkit-box-shadow: 0 0 0 1000px #3f98a6 inset !important; -webkit-text-fill-color: #fff !important;
}
[data-baseweb="input"] button, [data-baseweb="input"] svg { color: #fff !important; fill: #fff !important; }

/* botón LOGIN */
[data-testid="stFormSubmitButton"] > button {
    width: 100%; height: 3rem; margin-top: .8rem; border: none; border-radius: 2px;
    background: #0b2a55; letter-spacing: .18em; text-transform: uppercase; font-weight: 700;
}
[data-testid="stFormSubmitButton"] > button p { color: #fff !important; }
[data-testid="stFormSubmitButton"] > button:hover { background: #12407f; }
</style>
"""

ESTILOS_CHAT = """
<style>
.stApp { background: linear-gradient(180deg, #f2fafc 0%, #e3f3f7 100%); }
.block-container { padding-top: 2rem; max-width: 820px; }

.hero {
    background: linear-gradient(120deg, #0b2a55 0%, #1d6f86 100%);
    border-radius: 16px; padding: 1.3rem 1.6rem; margin-bottom: 1.2rem; color: #fff;
    box-shadow: 0 6px 20px rgba(11, 42, 85, .22);
}
.hero h1 { margin: 0; padding: 0; font-size: 1.8rem; color: #fff; }
.hero p { margin: .35rem 0 0; font-size: .95rem; color: rgba(255,255,255,.9); }

/* barra lateral */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #0b2a55 0%, #0e4a6a 100%); }
[data-testid="stSidebar"] h3, [data-testid="stSidebar"] p,
[data-testid="stSidebar"] span, [data-testid="stSidebar"] label { color: #fff; }
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.18); }
[data-testid="stSidebar"] .stButton > button {
    background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.22);
    color: #fff; border-radius: 12px; transition: all .15s;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(255,255,255,.18); border-color: #7fd6e4; color: #fff;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"],
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] {
    background: #2fa3b5; border-color: #2fa3b5; color: #fff;
}

/* botones de la zona principal (sugerencias) */
.block-container .stButton > button {
    border-radius: 14px; border: 1.5px solid #9fd0da; background: #fff; color: #0b2a55;
    transition: all .15s;
}
.block-container .stButton > button:hover { border-color: #2f8896; color: #2f8896; transform: translateY(-1px); }

/* mensajes: usuario a la derecha, asistente a la izquierda */
[data-testid^="stChatMessageAvatar"] { display: none; }
[data-testid="stChatMessage"] { background: transparent !important; padding: .4rem 0; }
[data-testid="stChatMessage"]:has(.msg-user) {
    background: linear-gradient(135deg, #0b2a55, #1d6f86) !important;
    border-radius: 18px 18px 4px 18px; margin-left: auto; width: fit-content;
    max-width: 78%; padding: .7rem 1.1rem; box-shadow: 0 3px 10px rgba(11, 42, 85, .2);
}
[data-testid="stChatMessage"]:has(.msg-user) * { color: #fff !important; }

/* caja de escribir */
[data-testid="stChatInput"] { border-radius: 26px; border: 1.5px solid #2f8896; background: #fff; }
[data-testid="stChatInput"] textarea { color: #0b2a55; }
</style>
"""

ENCABEZADO = """
<div class="hero">
  <h1>🧭 Guía Turística de Ecuador</h1>
  <p>Pregunta por destinos, qué hacer y el clima. Respondo con citas de mis documentos.</p>
</div>
"""

AVATAR_SVG = """
<div class="titulo-login">🧭 Guía Turística de Ecuador</div>
<div class="sub-login">Inicia sesión para conversar con el asistente</div>
"""

st.markdown(ESTILOS_COMUNES, unsafe_allow_html=True)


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


def burbuja(rol: str, contenido: str) -> None:
    """Dibuja un mensaje; el del usuario lleva una marca para alinearlo a la derecha."""
    with st.chat_message(rol):
        if rol == "user":
            st.markdown(
                "<span class='msg-user'></span>\n\n" + html.escape(contenido),
                unsafe_allow_html=True,
            )
        else:
            st.markdown(contenido)


def reparar_hilo(agente, config) -> None:
    """Si una ejecución anterior quedó a medias (llamada a herramienta sin respuesta),
    la cierra para que OpenAI no rechace el historial."""
    try:
        msgs = agente.get_state(config).values.get("messages", [])
        respondidos = {m.tool_call_id for m in msgs if m.type == "tool"}
        faltantes = [
            ToolMessage(
                content="La herramienta no llegó a ejecutarse.",
                tool_call_id=tc["id"],
                name=tc["name"],
            )
            for m in msgs
            if m.type == "ai"
            for tc in (getattr(m, "tool_calls", None) or [])
            if tc["id"] not in respondidos
        ]
        if faltantes:
            agente.update_state(config, {"messages": faltantes}, as_node="tools")
    except Exception:
        pass


# ---------------------------------------------------------------- login
def pantalla_login():
    st.markdown(ESTILOS_LOGIN, unsafe_allow_html=True)
    st.markdown(AVATAR_SVG, unsafe_allow_html=True)
    tab_in, tab_up = st.tabs(["Iniciar sesión", "Registrarse"])
    sb = get_supabase()
    with tab_in:
        with st.form("form_login"):
            email = st.text_input("✉  Correo")
            pw = st.text_input("🔒  Contraseña", type="password")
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
            email = st.text_input("✉  Correo", key="su_email")
            pw = st.text_input("🔒  Contraseña (mín. 6)", type="password", key="su_pw")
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

# ---------------------------------------------------------------- chat
st.markdown(ESTILOS_CHAT, unsafe_allow_html=True)

user = st.session_state.user
agent = get_agent()
thread_id = st.session_state.get("thread_id")

with st.sidebar:
    st.markdown("### 🧭 Mis conversaciones")
    st.markdown(
        f"<span style='color:rgba(255,255,255,.8);font-size:.85rem'>Sesión: "
        f"{html.escape(user['email'])}</span>",
        unsafe_allow_html=True,
    )
    if st.button("➕ Nueva conversación", use_container_width=True, type="primary"):
        st.session_state.thread_id = None
        st.rerun()
    st.divider()
    conversaciones = db.listar_conversaciones(user["id"])
    if not conversaciones:
        st.caption("Aún no tienes conversaciones.")
    for c in conversaciones:
        activa = c["thread_id"] == thread_id
        if st.button(
            c["titulo"],
            key=c["thread_id"],
            use_container_width=True,
            type="primary" if activa else "secondary",
        ):
            st.session_state.thread_id = c["thread_id"]
            st.rerun()
    st.divider()
    if st.button("Cerrar sesión", use_container_width=True):
        st.session_state.clear()
        st.rerun()

st.markdown(ENCABEZADO, unsafe_allow_html=True)

if thread_id:
    if not db.es_dueno(thread_id, user["id"]):  # aislamiento por usuario
        st.session_state.thread_id = None
        st.error("No tienes acceso a esa conversación.")
        st.stop()
    estado = agent.get_state({"configurable": {"thread_id": thread_id}})
    for m in estado.values.get("messages", []):
        if m.type in ("human", "ai") and texto(m):
            burbuja("user" if m.type == "human" else "assistant", texto(m))
else:
    st.markdown("**Prueba con una de estas preguntas:**")
    cols = st.columns(len(SUGERENCIAS))
    for col, q in zip(cols, SUGERENCIAS):
        if col.button(q, key=f"sug_{q}", use_container_width=True):
            st.session_state.pendiente = q
            st.rerun()

prompt = st.chat_input("Pregunta sobre turismo en Ecuador o el clima…")
if not prompt and st.session_state.get("pendiente"):
    prompt = st.session_state.pop("pendiente")

if prompt:
    if not thread_id:
        thread_id = str(uuid.uuid4())
        st.session_state.thread_id = thread_id
        db.crear_conversacion(thread_id, user["id"], prompt)
    burbuja("user", prompt)
    config = {"configurable": {"thread_id": thread_id}}
    reparar_hilo(agent, config)
    with st.chat_message("assistant"):
        with st.spinner("Buscando en la guía…"):
            try:
                res = agent.invoke(
                    {"messages": [{"role": "user", "content": prompt}]}, config=config
                )
                respuesta = texto(res["messages"][-1])
            except Exception:
                respuesta = None
        if respuesta is None:
            st.error("Ocurrió un problema al responder. Intenta de nuevo o abre una nueva conversación.")
            st.stop()
        st.markdown(respuesta)
    st.rerun()
