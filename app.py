"""Streamlit app: RBO Cinema page with integrated AI chat assistant.

Architecture:
- Main area: full cinema landing page rendered via st.components.v1.html
  using the ORIGINAL HTML file content (preserving all base64 fonts, images,
  WebGL shaders, animations, and interactive JS)
- Sidebar: AI chat assistant using native Streamlit chat components
- Device toggle: switch between desktop/mobile HTML layouts
"""
import os
from pathlib import Path

import streamlit as st
from streamlit.components.v1 import html

import service
import chat_storage

ASSETS = Path(__file__).parent / "assets"
BOT_AVATAR = str(ASSETS / "bot.png")
USER_AVATAR = str(ASSETS / "user.png")
HTML_DIR = Path(__file__).parent

st.set_page_config(
    page_title="RBO Cinema at Christmas",
    page_icon="🎭",
    layout="wide",
    initial_sidebar_state="expanded",
)

api_key = os.environ.get("ZHIPU_API_KEY")
if not api_key:
    try:
        api_key = st.secrets.get("ZHIPU_API_KEY")
    except FileNotFoundError:
        api_key = None

if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = chat_storage.create_session()
if "history" not in st.session_state:
    saved = chat_storage.load_session(st.session_state.current_session_id)
    st.session_state.history = saved["messages"] if saved else []
if "is_mobile" not in st.session_state:
    st.session_state.is_mobile = False

WELCOME = """Hi, I'm the RBO Cinema Guide, an AI assistant that recommends productions showing in cinemas \
and finds screenings near you. I can't book tickets, but I'll link you to the cinema.

Try asking:
- Which production suits me? (first ballet, family outing, opera...)
- How long is it, or how does it differ from another?
- Where can I watch it? (your town, date and group size)"""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Lora:wght@500;600&display=swap');

#MainMenu, footer, [data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stDecoration"] { display: none !important; }

.stApp { background: #fff; }

[data-testid="stMainBlockContainer"], .block-container {
    max-width: 100% !important;
    padding: 0 !important;
    gap: 0 !important;
}

[data-testid="stSidebar"] { background: #000; }
[data-testid="stSidebar"] * { color: #fff; }
[data-testid="stSidebar"] .stMarkdown h3 {
    font-family: 'Lora', Georgia, serif;
    color: #fff;
    border-bottom: 2px solid #c8102e;
    padding-bottom: 8px;
}

[data-testid="stChatMessage"] {
    background: transparent !important;
    border: 0;
    padding: .3rem 0;
    gap: .55rem;
}
[data-testid="stChatMessageAvatar"] {
    width: 30px; height: 30px; min-width: 30px;
    border-radius: 50% !important; overflow: hidden;
    margin-left: 24px !important;
}
[data-testid="stChatMessageContent"] {
    flex: 0 1 auto; max-width: 85%;
    background: #1a1a1a; color: #fff;
    border-radius: 14px 14px 14px 4px;
    padding: .5rem .75rem;
    font: 400 .82rem/1.5 'Inter', sans-serif;
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
    background: #c8102e; color: #fff;
    border-radius: 14px 14px 4px 14px;
}
[data-testid="stChatMessageContent"] a { color: #ff6b7d; }

[data-testid="stChatInput"] {
    border: 1px solid #333;
    border-radius: 10px;
    background: #1a1a1a;
}
[data-testid="stChatInput"] textarea { color: #fff; font: 400 .82rem/1.4 'Inter', sans-serif; }
[data-testid="stChatInput"] button { background: #c8102e; color: #fff; border-radius: 50%; }

#floatingControls{position:fixed;right:18px;bottom:60px;z-index:9999;display:flex;gap:8px;align-items:center}
#floatingControls button{background:#000;color:#fff;border:1px solid #fff;padding:8px 14px;font:600 13px/1 'Inter',Arial,sans-serif;cursor:pointer;border-radius:8px;box-shadow:0 4px 12px rgba(0,0,0,.3)}
#floatingControls button:hover{background:#c8102e}
#floatingControls #chatToggle{border-radius:999px;padding:8px 16px 8px 8px;display:flex;align-items:center;gap:8px}
#floatingControls #chatToggle i{width:30px;height:30px;border-radius:50%;background:#c8102e;display:grid;place-items:center}
#floatingControls #chatToggle:hover i{background:#000}
@media (max-width:700px){#floatingControls{right:10px;bottom:50px;gap:4px}#floatingControls button{padding:6px 10px;font-size:11px}#floatingControls #chatToggle{padding:6px 12px 6px 6px}#floatingControls #chatToggle i{width:24px;height:24px}}
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)


def get_cinema_html():
    """Read the ORIGINAL HTML file content - preserving all styles, fonts, images, animations."""
    mobile = st.session_state.get("is_mobile", False)
    html_file = "nutcracker-cinema-mobile.html" if mobile else "nutcracker-cinema-desktop.html"
    content = (HTML_DIR / html_file).read_text(encoding="utf-8")
    content = content.replace('href="nutcracker-storybook.html"', 'href="#" data-storybook="1"')
    content = content.replace('href="nutcracker-storybook.html#m"', 'href="#" data-storybook="1"')
    return content


def get_storybook_html():
    """Read the storybook HTML file content."""
    content = (HTML_DIR / "nutcracker-storybook.html").read_text(encoding="utf-8")
    return content


current_view = st.query_params.get("view", "cinema")

if current_view == "storybook":
    storybook_html = get_storybook_html()
    html(storybook_html, height=1400, scrolling=True)
else:
    with st.sidebar:
        device_label = "📱 Switch to Desktop" if st.session_state.is_mobile else "💻 Switch to Mobile"
        if st.button(device_label, key="device_toggle", help="Toggle between desktop and mobile layout"):
            st.session_state.is_mobile = not st.session_state.is_mobile
            st.rerun()

        st.markdown("### 🎭 RBO Cinema Guide")
        st.caption("AI assistant for cinema screenings")

        chat_box = st.container(height=420, border=False)
        with chat_box:
            with st.chat_message("assistant", avatar=BOT_AVATAR):
                st.markdown(WELCOME)
            for message in st.session_state.history:
                avatar = USER_AVATAR if message["role"] == "user" else BOT_AVATAR
                with st.chat_message(message["role"], avatar=avatar):
                    st.markdown(message["content"])

        prompt = st.chat_input(
            "Ask about a production or screening" if api_key else "Chat unavailable (no API key)",
            disabled=not api_key,
        )
        if prompt:
            st.session_state.history.append({"role": "user", "content": prompt})
            chat_storage.save_messages(st.session_state.current_session_id, st.session_state.history)
            with st.spinner("Checking the guide…"):
                reply, trace = service.run_chat(st.session_state.history, api_key)
            st.session_state.history.append({"role": "assistant", "content": reply})
            chat_storage.save_messages(st.session_state.current_session_id, st.session_state.history)
            st.rerun()

        if st.button("🔄 New Chat Session"):
            st.session_state.current_session_id = chat_storage.create_session()
            st.session_state.history = []
            st.rerun()

    cinema_html = get_cinema_html()
    html(cinema_html, height=1400, scrolling=True)

    html("""
    <script>
    (function(){
      var pdoc=window.parent.document;
      if(pdoc.getElementById('floatingControls'))return;

      var container=pdoc.createElement('div');
      container.id='floatingControls';
      container.style.cssText='position:fixed;right:18px;bottom:60px;z-index:9999;display:flex;gap:8px;align-items:center';

      function addBtn(text,onclick){
        var b=pdoc.createElement('button');
        b.textContent=text;
        b.onclick=onclick;
        container.appendChild(b);
        return b;
      }

      addBtn('Replay intro',function(){
        pdoc.querySelectorAll('iframe').forEach(function(f){
          try{f.contentWindow.postMessage({action:'replay'},'*')}catch(e){}
        });
      });
      addBtn('Play music',function(){
        pdoc.querySelectorAll('iframe').forEach(function(f){
          try{f.contentWindow.postMessage({action:'music'},'*')}catch(e){}
        });
      });
      addBtn('Effects on',function(){
        pdoc.querySelectorAll('iframe').forEach(function(f){
          try{f.contentWindow.postMessage({action:'motion'},'*')}catch(e){}
        });
      });

      var chatBtn=pdoc.createElement('button');
      chatBtn.id='chatToggle';
      chatBtn.style.cssText='border-radius:999px;padding:8px 16px 8px 8px;display:flex;align-items:center;gap:8px;background:#000;color:#fff;border:1px solid #fff;cursor:pointer;box-shadow:0 4px 12px rgba(0,0,0,.3);font:600 13px/1 Inter,Arial,sans-serif';
      chatBtn.innerHTML='<i style="width:30px;height:30px;border-radius:50%;background:#c8102e;display:grid;place-items:center"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="round"><path d="M4 5h16v11H9l-5 4z"/></svg></i>Ask the Guide';
      var sidebarHidden=false;
      chatBtn.onclick=function(){
        try{
          var s=pdoc.querySelector('[data-testid="stSidebar"]');
          var m=pdoc.querySelector('[data-testid="stMainBlockContainer"]')||pdoc.querySelector('.block-container');
          if(!s)return;
          if(!sidebarHidden){
            s.style.setProperty('transform','translateX(-100%)','important');
            s.style.setProperty('transition','transform 0.3s ease','important');
            if(m){m.style.setProperty('margin-left','0','important');m.style.setProperty('transition','margin-left 0.3s ease','important');}
            sidebarHidden=true;
          }else{
            s.style.setProperty('transform','none','important');
            s.style.setProperty('transition','transform 0.3s ease','important');
            if(m){m.style.setProperty('margin-left','','important');m.style.setProperty('transition','margin-left 0.3s ease','important');}
            sidebarHidden=false;
          }
        }catch(e){}
      };
      container.appendChild(chatBtn);

      pdoc.body.appendChild(container);

      window.addEventListener('message',function(e){
        if(!e.data||!e.data.action)return;
        if(e.data.action==='storybook'){
          try{window.parent.location.href='?view=storybook';}catch(err){}
        }
      });
    })();
    </script>
    """, height=0)