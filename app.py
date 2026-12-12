"""Streamlit app: RBO Cinema Guide — HTML page + Python-backend chat.

Architecture (following Final2's proven approach):
  1. Modified HTML written to temp file, rendered via st.iframe(Path).
  2. Chat UI inside iframe communicates with hidden Streamlit form
     via window.parent.document (same-origin srcdoc iframe).
  3. Storybook links replaced with href="#" data-storybook="1" —
     storybook content embedded in hidden textarea, shown via JS overlay.
  4. CSS injected via st.markdown (including .stApp iframe position:fixed)
     to hide Streamlit chrome and fullscreen the iframe.
"""
import base64
import json
import os
import re
from pathlib import Path

import streamlit as st

from service import run_chat
import chat_storage

BASE = Path(__file__).parent
ASSETS = BASE / "assets"
APP_PAGE = BASE / "_app_page.html"
STORYBOOK_SRC = BASE / "nutcracker-storybook.html"

st.set_page_config(page_title="RBO Cinema Guide", page_icon="🎭", layout="wide",
               initial_sidebar_state="collapsed")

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
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []

desktop_html = (BASE / "nutcracker-cinema-desktop.html").read_text(encoding="utf-8")

BOT_B64 = base64.b64encode((ASSETS / "bot.png").read_bytes()).decode()
USER_B64 = base64.b64encode((ASSETS / "user.png").read_bytes()).decode()

MOBILE_CSS = r"""
#intro{z-index:50}
.ctrl{bottom:64px !important}
@media (max-width:768px){
  html{scroll-padding-top:56px}
  body{-webkit-text-size-adjust:100%;padding-bottom:env(safe-area-inset-bottom);min-width:0 !important}
  .wrap{padding:0 20px !important}section{padding:56px 0 !important}
  h2{font-size:34px !important}h3{font-size:22px !important}
  .proto{font-size:10px;line-height:1.4;padding:5px 12px}
  nav .wrap{height:52px;gap:22px;overflow-x:auto;white-space:nowrap;scrollbar-width:none;padding:0 16px !important}
  nav b{font-size:17px;margin-right:0}nav a{font-size:14px}
  .hero{height:calc(100svh - 80px);min-height:560px;max-height:none}
  .hero img,#depth{left:0;right:auto;width:100%;height:calc(100% - 212px);
    -webkit-mask-image:linear-gradient(#000 82%,transparent);
    mask-image:linear-gradient(#000 82%,transparent)}
  .hero img{object-position:50% 100%}
  .hero .text{left:20px;right:20px;bottom:18px;width:auto;text-align:center}
  .hero h1{font-size:clamp(38px,12vw,56px);white-space:nowrap}.hero h1 br{display:none}
  .hero .slogan{font-size:17px;line-height:1.45;margin:10px 0 16px}.hero .sub{display:none}
  .actions{align-items:stretch;gap:8px}.actions .btn{padding:12px}
  .ctrl{position:fixed;right:10px;bottom:10px;top:auto !important;gap:4px;z-index:5;flex-wrap:wrap;max-width:calc(100vw - 20px);justify-content:flex-end}
  .ctrl button{padding:6px 8px;font-size:10px;background:rgba(0,0,0,.7);border-color:rgba(255,255,255,.5)}
  #askGuideBtn{padding:6px 8px !important;font-size:10px !important;border-radius:999px !important;background:rgba(0,0,0,.7) !important;border:1px solid rgba(255,255,255,.5) !important;box-shadow:none !important}
  #askGuideBtn i{width:18px !important;height:18px !important}
  #toTopBtn{padding:6px 8px !important;font-size:10px !important;background:rgba(0,0,0,.7) !important;border:1px solid rgba(255,255,255,.5) !important}
  .facts .wrap{grid-template-columns:1fr 1fr;gap:12px;font-size:15px;padding-top:18px;padding-bottom:18px}
  .tabs{gap:24px}
  .search{grid-template-columns:1fr;gap:12px}.search .btn{height:52px}
  .search label+label select{border-left:1px solid #000}
  input[type=text],select{font-size:16px}
  .chips{gap:4px 16px;margin-bottom:24px}.chips button{padding:6px 0}
  .venue{grid-template-columns:1fr;gap:14px;padding:22px 0}
  .times{gap:8px}.times button{padding:10px;font-size:13px}.times span{font-size:19px}
  .split,.why,.eps{grid-template-columns:1fr;gap:32px}
  .split figure img{aspect-ratio:1}
  .beats li{grid-template-columns:1fr;gap:6px}
  .timing{margin-top:40px;font-size:11px}.timing div{padding:10px 4px;min-width:0}
  .share .tag{font-size:clamp(28px,8.6vw,54px)}
  footer{padding-bottom:104px}
  dialog{width:calc(100vw - 24px);max-height:90svh;padding:24px 20px}
  #intro .gate{padding:0 24px}#intro .gate h2{font-size:clamp(40px,12.5vw,60px)}
  #intro .gate p{font-size:18px}
  #intro .skip{right:16px;top:calc(14px + env(safe-area-inset-top))}
  .bookbar{position:fixed;left:0;right:0;bottom:0;z-index:25;background:#000;
    padding:10px 16px calc(10px + env(safe-area-inset-bottom));
    transform:translateY(100%);transition:transform .3s;visibility:hidden}
  .bookbar.show{transform:none;visibility:visible}.bookbar .btn{display:block;text-align:center;padding:13px}
  .split figure img{object-position:48% 50%}
}
"""

CTRL_CSS = """
.ctrl{position:fixed;right:24px;bottom:24px;z-index:30;display:flex;gap:8px;align-items:center}
.ctrl button{background:#000;color:#fff;border:1px solid #fff;padding:11px 18px;font-size:14px;cursor:pointer;font-family:'Inter',Arial,sans-serif}
.ctrl button:hover{background:#c8102e}
.ctrl button[aria-pressed=true]{background:#c8102e}
"""

CHAT_SECTION = f"""
<!-- ===== Chat UI ===== -->
<style>
#toTopBtn{{
  background:#000;color:#fff;border:1px solid #fff;
  padding:11px 18px;font-size:14px;cursor:pointer;
  font-family:'Inter',Arial,sans-serif;
}}
#toTopBtn:hover{{background:#c8102e}}
#askGuideBtn{{
  display:flex;align-items:center;gap:8px;
  background:#000;color:#fff;border:1px solid #fff;
  border-radius:999px;padding:8px 16px 8px 8px;
  font:600 14px/1 'Inter',Arial,sans-serif;
  cursor:pointer;box-shadow:0 6px 20px rgba(0,0,0,.35);
  flex-shrink:0;
}}
#askGuideBtn:hover{{background:#c8102e}}
#askGuideBtn i{{
  width:30px;height:30px;border-radius:50%;background:#c8102e;
  display:grid;place-items:center;
}}
#askGuideBtn:hover i{{background:#000}}
#askGuideBtn.hidden{{display:none}}

#chatPanel{{
  position:fixed;right:0;top:0;height:100vh;width:380px;
  background:#fff;transform:translateX(100%);
  transition:transform .35s cubic-bezier(.2,.7,.2,1);z-index:9999;
  box-shadow:-2px 0 16px rgba(0,0,0,.3);
  display:flex;flex-direction:column;
  font-family:'Inter',Helvetica,Arial,sans-serif;
}}
#chatPanel.open{{transform:translateX(0)}}
.chatClose{{
  background:none;border:none;font-size:22px;cursor:pointer;color:#fff;
  line-height:1;padding:4px 8px;flex-shrink:0;margin-left:auto;
}}
.chatClose:hover{{color:#c8102e}}
.chatHeader{{
  background:#000;color:#fff;padding:10px 14px;
  display:flex;align-items:center;gap:10px;flex-shrink:0;
}}
.chatHeader img{{width:34px;height:34px;border-radius:50%}}
.chatHeader b{{font-family:'Lora',Georgia,serif;font-size:1rem;display:block}}
.chatHeader span{{font-size:.72rem;color:#cfcac6}}
.chatBody{{
  flex:1;overflow-y:auto;padding:12px;background:#14090e;
}}
.chatMsg{{display:flex;gap:.55rem;align-items:flex-end;margin:.3rem 0}}
.chatMsg.user{{flex-direction:row-reverse}}
.chatMsg .avatar{{
  width:34px;height:34px;min-width:34px;border-radius:50%;
  overflow:hidden;background:#fff;
}}
.chatMsg .avatar img{{width:100%;height:100%;border-radius:50%;object-fit:cover}}
.chatMsg .bubble{{
  flex:0 1 auto;max-width:80%;background:#fff;color:#000;
  border-radius:14px 14px 14px 4px;padding:.6rem .8rem;
  box-shadow:0 1px 3px rgba(0,0,0,.35);font-size:.9rem;line-height:1.5;
}}
.chatMsg.user .bubble{{
  background:#c8102e;color:#fff;border-radius:14px 14px 4px 14px;
}}
.chatMsg.user .bubble *{{color:#fff}}
.chatMsg .bubble a{{color:#c8102e;text-decoration:underline}}
.chatMsg.user .bubble a{{color:#fff}}
.chatInputArea{{
  padding:10px 12px;border-top:1px solid #d6d3d0;background:#fff;flex-shrink:0;
}}
.chatInputRow{{display:flex;gap:8px}}
.chatInputRow input{{
  flex:1;padding:10px 12px;border:1px solid #000;border-radius:10px;
  font-size:.9rem;font-family:'Inter',sans-serif;
}}
.chatInputRow input:focus{{outline:none;border-color:#c8102e}}
.chatSendBtn{{
  background:#c8102e;color:#fff;border:none;border-radius:50%;
  width:40px;height:40px;cursor:pointer;font-size:18px;
  display:flex;align-items:center;justify-content:center;flex-shrink:0;
}}
.chatSendBtn:hover{{background:#000}}
.chatSendBtn:disabled{{opacity:.4;cursor:not-allowed}}
.chatTyping{{font-size:.8rem;color:#aaa;padding:.3rem .8rem;font-style:italic}}
@media(max-width:768px){{
  #chatPanel{{width:100vw}}
}}
</style>

<button id="toTopBtn">Top</button>
<button id="askGuideBtn"><i><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" stroke-linejoin="round"><path d="M4 5h16v11H9l-5 4z"/></svg></i>Ask the Guide</button>
<div id="chatPanel">
  <div class="chatHeader">
    <img src="data:image/png;base64,{BOT_B64}" alt="">
    <div><b>RBO Cinema Guide</b><span>AI assistant</span></div>
    <button class="chatClose" id="chatCloseBtn" aria-label="Close chat">&times;</button>
  </div>
  <div class="chatBody" id="chatBody">
    <div class="chatMsg assistant">
      <div class="avatar"><img src="data:image/png;base64,{BOT_B64}" alt=""></div>
      <div class="bubble">Hi, I'm the RBO Cinema Guide, an AI assistant that recommends productions showing in cinemas and finds screenings near you. I can't book tickets, but I'll link you to the cinema.<br><br>Try asking:<br>- Which production suits me? (first ballet, family outing, opera...)<br>- How long is it, or how does it differ from another?<br>- Where can I watch it? (your town, date and group size)</div>
    </div>
  </div>
  <div class="chatInputArea">
    <div class="chatInputRow">
      <input type="text" id="chatInput" placeholder="Ask about a production or screening">
      <button class="chatSendBtn" id="chatSendBtn">&#9658;</button>
    </div>
  </div>
</div>

<script>
(function(){{
  const BOT_AV="data:image/png;base64,{BOT_B64}";
  const USER_AV="data:image/png;base64,{USER_B64}";
  const panel=document.getElementById('chatPanel');
  const askBtn=document.getElementById('askGuideBtn');
  const closeBtn=document.getElementById('chatCloseBtn');
  const chatBody=document.getElementById('chatBody');
  const chatInput=document.getElementById('chatInput');
  const sendBtn=document.getElementById('chatSendBtn');

  var ctrl=document.querySelector('.ctrl');
  if(ctrl){{
    var toTopBtn=document.getElementById('toTopBtn');
    if(toTopBtn && toTopBtn.parentNode!==ctrl){{
      ctrl.appendChild(toTopBtn);
      toTopBtn.addEventListener('click',function(){{
        window.scrollTo({{top:0,behavior:'smooth'}});
      }});
    }}
    if(askBtn && askBtn.parentNode!==ctrl){{
      ctrl.appendChild(askBtn);
    }}
  }}

  askBtn.addEventListener('click',function(){{
    panel.classList.add('open');
    askBtn.classList.add('hidden');
    chatInput.focus();
  }});
  closeBtn.addEventListener('click',function(){{
    panel.classList.remove('open');
    askBtn.classList.remove('hidden');
  }});

  function addMsg(role,text){{
    const div=document.createElement('div');
    div.className='chatMsg '+role;
    const av=role==='user'?USER_AV:BOT_AV;
    div.innerHTML='<div class="avatar"><img src="'+av+'" alt=""></div>'
      +'<div class="bubble">'+text.replace(/\\n/g,'<br>')+'</div>';
    chatBody.appendChild(div);
    chatBody.scrollTop=chatBody.scrollHeight;
    return div;
  }}

  function sendToParent(inputLabel, value, btnLabel){{
    const pdoc=window.parent.document;
    const allInputs=pdoc.querySelectorAll('input[type="text"]');
    let hiddenInput=null;
    for(let inp of allInputs){{
      const wrapper=inp.closest('[data-testid="stTextInput"]');
      if(wrapper){{
        const lbl=wrapper.querySelector('label');
        if(lbl && lbl.textContent.trim()===inputLabel){{
          hiddenInput=inp;
          break;
        }}
      }}
    }}
    const allBtns=pdoc.querySelectorAll('button');
    let hiddenBtn=null;
    for(let b of allBtns){{
      if(b.textContent.trim()===btnLabel){{
        hiddenBtn=b;
        break;
      }}
    }}
    if(hiddenInput && hiddenBtn){{
      const setter=Object.getOwnPropertyDescriptor(
        window.HTMLInputElement.prototype,'value'
      ).set;
      setter.call(hiddenInput,value);
      hiddenInput.dispatchEvent(new Event('input',{{bubbles:true}}));
      setTimeout(function(){{hiddenBtn.click();}},100);
    }}
  }}

  function sendMessage(){{
    const text=chatInput.value.trim();
    if(!text) return;

    sendToParent('chat_msg_input', text, 'chat_msg_submit');

    addMsg('user',text);

    const typingDiv=document.createElement('div');
    typingDiv.className='chatMsg assistant';
    typingDiv.id='typingIndicator';
    typingDiv.innerHTML='<div class="avatar"><img src="'+BOT_AV+'" alt=""></div>'
      +'<div class="bubble"><span class="chatTyping">Checking the guide…</span></div>';
    chatBody.appendChild(typingDiv);
    chatBody.scrollTop=chatBody.scrollHeight;

    chatInput.value='';
  }}

  sendBtn.addEventListener('click',sendMessage);
  chatInput.addEventListener('keydown',function(e){{
    if(e.key==='Enter') sendMessage();
  }});

  let lastCount=0;
  setInterval(function(){{
    let msgs=[];
    try{{
      const pdoc=window.parent.document;
      const replyDiv=pdoc.getElementById('chat_reply_data');
      if(replyDiv && replyDiv.textContent){{
        msgs=JSON.parse(atob(replyDiv.textContent));
      }}
    }}catch(e){{}}

    if(msgs.length!==lastCount){{
      lastCount=msgs.length;
      const typing=document.getElementById('typingIndicator');
      if(typing) typing.remove();
      while(chatBody.children.length>1) chatBody.removeChild(chatBody.lastChild);
      for(let i=0;i<msgs.length;i++){{
        addMsg(msgs[i].role,msgs[i].text);
      }}
    }}
  }},500);
}})();
</script>
"""

NAV_FIX_JS = """
<script>
(function(){
  document.querySelectorAll('a[href^="#"]').forEach(function(a){
    a.addEventListener('click',function(e){
      var id=a.getAttribute('href').slice(1);
      var el=document.getElementById(id);
      if(el){e.preventDefault();el.scrollIntoView({behavior:'smooth',block:'start'});}
    });
  });
  document.querySelectorAll('a[data-storybook]').forEach(function(a){
    a.addEventListener('click',function(e){
      e.preventDefault();
      var ta=document.getElementById('storybook-content');
      if(!ta) return;
      var content=ta.value;
      var overlay=document.createElement('div');
      overlay.id='storybook-overlay';
      overlay.style.cssText='position:fixed;top:0;left:0;width:100%;height:100%;z-index:99999;background:#000;';
      var frame=document.createElement('iframe');
      frame.style.cssText='width:100%;height:100%;border:none;';
      frame.srcdoc=content;
      overlay.appendChild(frame);
      var backBtn=document.createElement('button');
      backBtn.innerHTML='&larr; Back to Guide';
      backBtn.style.cssText='position:fixed;top:12px;left:12px;z-index:100000;background:#c8102e;color:#fff;border:none;padding:8px 16px;font-size:14px;font-weight:600;cursor:pointer;border-radius:6px;font-family:Inter,Arial,sans-serif;box-shadow:0 2px 8px rgba(0,0,0,.3);';
      backBtn.onclick=function(){
        overlay.remove();
      };
      overlay.appendChild(backBtn);
      document.body.appendChild(overlay);
    });
  });
})();
</script>
"""

modified = desktop_html

modified = modified.replace("</style>", CTRL_CSS + MOBILE_CSS + "\n</style>", 1)

modified = re.sub(r'<style>\s*#aiFab\b[\s\S]*?</style>', '', modified)
modified = re.sub(r'<button id="aiFab"[\s\S]*?</aside>', '', modified)
modified = re.sub(r"<script>\(function\(\)\{var f=document\.getElementById\('aiFab'[\s\S]*?</script>", '', modified)

OLD_BODY_START = '<button id="music" aria-pressed="false" style="display:none"></button><button id="motion" aria-pressed="true" style="display:none"></button>\n<script>\ndocument.addEventListener(\'DOMContentLoaded\',function(){\n  document.querySelectorAll(\'a[href^="#"]\').forEach(function(a){\n    a.addEventListener(\'click\',function(e){\n      var id=this.getAttribute(\'href\').slice(1);\n      if(!id)return;\n      e.preventDefault();\n      var el=document.getElementById(id);\n      if(el)el.scrollIntoView({behavior:\'smooth\',block:\'start\'});\n    });\n  });\n  document.querySelectorAll(\'a[data-storybook]\').forEach(function(a){\n    a.addEventListener(\'click\',function(e){\n      e.preventDefault();\n      try{window.parent.postMessage({action:\'storybook\'},\'*\');}catch(err){}\n    });\n  });\n});\n</script>\n<script>\naddEventListener(\'message\',function(e){\n  if(!e.data||!e.data.action)return;\n  if(e.data.action===\'replay\'){try{show()}catch(err){}}\n  if(e.data.action===\'music\'){try{document.getElementById(\'music\')?document.getElementById(\'music\').click():null}catch(err){}}\n  if(e.data.action===\'motion\'){try{document.getElementById(\'motion\')?document.getElementById(\'motion\').click():null}catch(err){}}\n});\n</script>'

NEW_BODY_START = '<div class="ctrl"><button id="music" aria-pressed="false">Play music</button><button id="motion" aria-pressed="true">Effects on</button></div>\n' + NAV_FIX_JS

modified = modified.replace(OLD_BODY_START, NEW_BODY_START)

modified = modified.replace(
    'href="nutcracker-storybook.html"',
    'href="#" data-storybook="1"'
)
modified = modified.replace(
    'href="nutcracker-storybook.html#m"',
    'href="#" data-storybook="1"'
)

storybook_raw = STORYBOOK_SRC.read_text(encoding="utf-8")
storybook_escaped = storybook_raw.replace("</textarea>", "&lt;/textarea&gt;")
STORYBOOK_TEMPLATE = f'<textarea id="storybook-content" style="display:none">{storybook_escaped}</textarea>'

modified = modified.replace("</body>", CHAT_SECTION + STORYBOOK_TEMPLATE + "\n</body>", 1)
APP_PAGE.write_text(modified, encoding="utf-8")

st.iframe(APP_PAGE, height="stretch")

with st.form("chat_form", clear_on_submit=True):
    st.text_input("chat_msg_input", key="chat_msg_input")
    submitted = st.form_submit_button("chat_msg_submit")

messages_json = json.dumps(st.session_state.chat_messages, ensure_ascii=False)
messages_b64 = base64.b64encode(messages_json.encode()).decode()
st.markdown(f'<div id="chat_reply_data" style="display:none">{messages_b64}</div>',
            unsafe_allow_html=True)

st.markdown("""
<style>
.stApp{padding-top:0 !important;background:#000 !important}
.stApp > header, .stApp > footer, #MainMenu,
[data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stDecoration"], [data-testid="stSidebar"],
[data-testid="collapsedControl"] {
  display: none !important;
}
form[data-testid="stForm"] {
  position: fixed !important;
  bottom: -9999px !important;
  left: -9999px !important;
  width: 1px !important;
  height: 1px !important;
  opacity: 0 !important;
  overflow: hidden !important;
}
.stApp iframe {
  position: fixed !important;
  top: 0 !important; left: 0 !important;
  width: 100% !important;
  height: 100vh !important;
  border: none !important;
  z-index: 1 !important;
}
[data-testid="stSkeleton"]{display:none !important}
.stSpinner{display:none !important}
</style>
""", unsafe_allow_html=True)

if submitted:
    user_msg = st.session_state.get("chat_msg_input", "").strip()
    if user_msg and api_key:
        st.session_state.history.append({"role": "user", "content": user_msg})
        st.session_state.chat_messages.append({"role": "user", "text": user_msg})
        try:
            reply, trace = run_chat(st.session_state.history, api_key)
        except Exception as e:
            reply = f"(Backend error: {e}) Please try again."
        st.session_state.history.append({"role": "assistant", "content": reply})
        st.session_state.chat_messages.append({"role": "assistant", "text": reply})
        chat_storage.save_messages(st.session_state.current_session_id, st.session_state.history)
    elif user_msg and not api_key:
        st.session_state.chat_messages.append({"role": "user", "text": user_msg})
        st.session_state.chat_messages.append({"role": "assistant", "text": "(API key is not configured. Chat is unavailable.)"})
    st.rerun()