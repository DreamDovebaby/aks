import streamlit as st
import requests

# ==================== 页面配置 ====================
st.set_page_config(
    page_title="小智 · 智慧物业助手",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ==================== 自定义 CSS ====================
st.markdown("""
<style>
    .stApp { background: linear-gradient(to bottom, #FFF5EC, #FFFBF7); }
    .main > div { max-width: 520px; margin: 0 auto; padding: 6px 12px; }
    #MainMenu, footer, header { visibility: hidden; }

    .welcome-card {
        background: linear-gradient(135deg, #FFF0E0, #FFE4CC);
        border-radius: 20px; padding: 14px 20px; margin-bottom: 10px;
        text-align: center; border: 1px solid #FDD9B5;
        box-shadow: 0 2px 12px rgba(180, 100, 40, 0.08);
    }
    .welcome-card .icon-row { font-size: 32px; margin-bottom: 4px; }
    .welcome-card h2 { font-size: 18px; color: #C25A1F; margin: 0 0 2px; font-weight: 700; }
    .welcome-card .subtitle { font-size: 12px; color: #B08060; margin: 0; }

    .chat-area {
        background: rgba(255,255,255,0.7); backdrop-filter: blur(10px);
        border-radius: 20px; padding: 12px 8px; margin-bottom: 10px;
        min-height: 120px; border: 1px solid #F5E6D8;
        box-shadow: 0 2px 16px rgba(150, 100, 50, 0.05);
    }

    .quick-section { margin-bottom: 8px; }
    .quick-section .section-label { font-size: 12px; color: #B09070; margin-bottom: 4px; padding-left: 4px; font-weight: 500; }

    .stChatInput > div {
        border-radius: 28px !important; border: 1.5px solid #F0DCC8 !important;
        background: white !important; box-shadow: 0 2px 10px rgba(180,120,60,0.06);
    }
    .stChatInput > div:focus-within {
        border-color: #E8A86C !important;
        box-shadow: 0 0 0 3px rgba(232,168,108,0.12) !important;
    }

    .quick-section button {
        transition: all 0.15s ease !important;
        border-radius: 10px !important; font-size: 13px !important;
        padding: 4px 8px !important; background: white !important;
        border: 1px solid #F0DCC8 !important; color: #7A5A40 !important;
        box-shadow: 0 1px 4px rgba(180, 120, 60, 0.06) !important;
    }
    .quick-section button:hover {
        background: #FFF5EC !important; border-color: #E8A86C !important;
        box-shadow: 0 2px 8px rgba(232, 168, 108, 0.2) !important;
        transform: translateY(-1px);
    }
    .quick-section button:active {
        transform: scale(0.95) !important;
        background: #FDEBD0 !important; border-color: #D4782F !important;
    }

    .repair-card {
        background: #FFF8F0; border: 1.5px solid #F5C78A;
        border-radius: 14px; padding: 12px 14px; margin-top: 8px;
    }
    .repair-card .repair-label { font-size: 12px; color: #C08050; }
    .repair-card .repair-id { font-size: 18px; font-weight: 700; color: #D4782F; letter-spacing: 1px; }

    .user-badge {
        display: inline-block;
        background: #FFF3E0; color: #D4782F;
        padding: 4px 12px; border-radius: 12px;
        font-size: 12px; font-weight: 500; margin-bottom: 8px;
    }
    .identity-row {
        margin-bottom: 10px;
    }
    .identity-row .stSelectbox label {
        font-size: 12px !important; color: #B08060 !important;
    }
</style>
""", unsafe_allow_html=True)

# ==================== 初始化 ====================
if "messages" not in st.session_state:
    st.session_state.messages = []
if "tickets" not in st.session_state:
    st.session_state.tickets = []
if "pending_question" not in st.session_state:
    st.session_state.pending_question = None
if "user_id" not in st.session_state:
    st.session_state.user_id = ""

# ==================== 欢迎卡片 ====================
st.markdown("""
<div class="welcome-card">
    <div class="icon-row">🏠☕</div>
    <h2>小智 · 智慧物业助手</h2>
    <p class="subtitle">您的专属物业管家 · 随时为您提供温暖服务</p>
</div>
""", unsafe_allow_html=True)

# ==================== 身份选择 ====================
user_options = {
    "": "👤 游客模式",
    "3-1-501": "🙋 张三（3-1-501）",
    "5-2-1203": "👵 李阿姨（5-2-1203）",
    "8-1-702": "🧔 王先生（8-1-702）"
}

st.markdown('<div class="identity-row">', unsafe_allow_html=True)
selected = st.selectbox(
    "选择身份",
    options=list(user_options.keys()),
    format_func=lambda x: user_options[x],
    key="user_select",
    label_visibility="collapsed"
)
st.markdown('</div>', unsafe_allow_html=True)

if selected != st.session_state.user_id:
    st.session_state.user_id = selected
    st.session_state.messages = []
    st.rerun()

if st.session_state.user_id:
    st.markdown(
        f'<div class="user-badge">🏠 {user_options[st.session_state.user_id]}</div>',
        unsafe_allow_html=True
    )

# ==================== 快捷按钮 ====================
st.markdown('<div class="quick-section"><div class="section-label">✨ 快捷服务</div></div>', unsafe_allow_html=True)

def quick_callback(label):
    st.toast(f"正在为您处理「{label}」...", icon="⏳")
    st.session_state.pending_question = label

cols = st.columns(4)
quick_items = [
    ("🔧", "水管报修"),
    ("💰", "物业缴费"),
    ("🚗", "车位管理"),
    ("📋", "投诉建议")
]
for i, (icon, label) in enumerate(quick_items):
    with cols[i]:
        st.button(f"{icon} {label}", use_container_width=True, key=f"q_{i}",
                  on_click=quick_callback, args=(label,))

# ==================== 聊天区域 ====================
st.markdown('<div class="chat-area">', unsafe_allow_html=True)

for msg in st.session_state.messages:
    if msg["role"] == "user":
        with st.chat_message("user", avatar="👤"):
            st.markdown(msg["content"])
    else:
        with st.chat_message("assistant", avatar="🏠"):
            st.markdown(msg["content"])
            if msg.get("ticket_id"):
                st.markdown(f"""
                <div class="repair-card">
                    <div class="repair-label">🔧 已生成报修工单</div>
                    <div class="repair-id">📋 {msg["ticket_id"]}</div>
                    <div style="font-size:12px;color:#B09070;margin-top:4px;">维修人员将尽快联系您</div>
                </div>
                """, unsafe_allow_html=True)
            if msg.get("sources"):
                with st.expander("📎 参考来源"):
                    for s in msg["sources"]:
                        st.caption(f"• {s[:120]}...")

st.markdown('</div>', unsafe_allow_html=True)

# ==================== 输入处理 ====================
prompt = st.chat_input("💬 请描述您遇到的问题...")
if st.session_state.pending_question:
    prompt = st.session_state.pending_question
    st.session_state.pending_question = None

if prompt:
    st.session_state.messages.append({
        "role": "user", "content": prompt,
        "sources": [], "ticket_id": "", "intent": ""
    })

    with st.spinner("小智正在为您查询..."):
        try:
            # 提取纯文本历史（最近3轮）
            chat_history = [
                {"role": m["role"], "content": m["content"]}
                for m in st.session_state.messages[-6:]
                if m["role"] in ("user", "assistant")
            ]
            resp = requests.post(
                "http://127.0.0.1:8000/api/chat",
                json={
                    "question": prompt,
                    "user_id": st.session_state.user_id,
                    "history": chat_history
                },
                timeout=30
            )
            if resp.status_code == 200:
                data = resp.json()
                answer = data.get("answer", "")
                sources = data.get("sources", [])
                ticket_id = data.get("ticket_id", "")
            else:
                answer = f"抱歉，服务出错了（{resp.status_code}）"
                sources = []; ticket_id = ""
        except Exception as e:
            answer = f"连接失败：{str(e)}"
            sources = []; ticket_id = ""

    intent_label = "咨询"
    if ticket_id:
        intent_label = "报修"
        st.session_state.tickets.append(ticket_id)
    elif "抱歉给您带来不好的体验" in answer:
        intent_label = "投诉"

    st.session_state.messages.append({
        "role": "assistant", "content": answer,
        "sources": sources, "ticket_id": ticket_id, "intent": intent_label
    })
    st.rerun()
