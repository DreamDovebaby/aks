from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv
import os
import json
import datetime

from knowledge_base import get_vectorstore

load_dotenv()

app = FastAPI(title="物业客服助手API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_BASE_URL")
)

vectorstore = get_vectorstore()

TICKET_SEQ_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "ticket_seq.txt")
USERS_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "users.json")

# 加载用户数据
with open(USERS_FILE, "r", encoding="utf-8") as f:
    USERS = json.load(f)


def get_next_ticket_id() -> str:
    today = datetime.date.today().strftime("%Y%m%d")
    seq = 1
    if os.path.exists(TICKET_SEQ_FILE):
        with open(TICKET_SEQ_FILE, "r") as f:
            content = f.read().strip()
            if content:
                seq = int(content) + 1
    with open(TICKET_SEQ_FILE, "w") as f:
        f.write(str(seq))
    return f"REP-{today}-{seq:03d}"


def classify_intent(question: str) -> dict:
    prompt = (
        "请分析以下业主消息的意图，只返回JSON格式："
        "{\"intent\": \"咨询/报修/投诉\", \"detail\": \"简要说明（10字内）\"}\n"
        f"业主消息：{question}"
    )
    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        max_tokens=80
    )
    raw = resp.choices[0].message.content.strip()
    if "{" in raw and "}" in raw:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        raw = raw[start:end]
    return json.loads(raw)


def get_user_info(user_id: str) -> dict:
    """获取用户信息，如果user_id不存在返回None"""
    return USERS.get(user_id)


def format_user_info(user: dict) -> str:
    """将用户字典格式化为文本"""
    if not user:
        return "未登录（游客）"
    tickets_str = "无"
    if user.get("recent_tickets"):
        tickets_str = ", ".join([f"{t['id']}({t['desc']}, {t['status']})" for t in user["recent_tickets"]])
    parking = user.get("parking_spot") or "无车位"
    return (
        f"姓名：{user['name']}，房号：{user['room']}\n"
        f"物业费欠费：{user['property_fee_due']}元，水费欠费：{user['water_fee_due']}元，电费欠费：{user['electric_fee_due']}元\n"
        f"车位：{parking}，车位费欠费：{user['parking_fee_due']}元\n"
        f"最近工单：{tickets_str}\n"
        f"入住日期：{user.get('move_in_date', '未知')}"
    )


class ChatRequest(BaseModel):
    question: str
    user_id: str = ""  # 可选，空字符串表示未登录
    history: list[dict] = []  # 对话历史，格式 [{"role": "user"/"assistant", "content": "..."}]


class ChatResponse(BaseModel):
    answer: str
    sources: list[str] = []
    ticket_id: str = ""


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    answer = ""
    sources = []
    ticket_id = ""

    try:
        # 1. 意图识别
        intent_data = classify_intent(request.question)
        intent = intent_data.get("intent", "咨询")

        # 2. 检索知识库
        docs = vectorstore.similarity_search(request.question, k=3)
        sources = [doc.page_content for doc in docs]
        context = "\n\n".join(sources)

        # 3. 获取用户信息
        user = get_user_info(request.user_id) if request.user_id else None
        user_info_text = format_user_info(user)

        # 4. 构建消息（含对话历史）
        system_prompt = (
            "你是XX小区的物业客服助手，名字叫小智。"
            "请根据以下提供的参考资料和当前业主信息回答业主的问题。"
            "如果资料中没有相关信息，请如实告知，不要编造。"
            "回答需亲切、专业、简洁。"
            "注意：涉及费用、工单等个人问题时请以「当前业主信息」为准。"
        )
        user_prompt = (
            f"【当前业主信息】\n{user_info_text}\n\n"
            f"【参考资料】\n{context}\n\n"
            f"【业主问题】\n{request.question}"
        )

        messages = [{"role": "system", "content": system_prompt}]
        for h in request.history[-6:]:  # 最多保留最近3轮对话
            messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": user_prompt})

        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=messages,
            temperature=0.3,
            max_tokens=600
        )
        answer = resp.choices[0].message.content

        # 5. 意图后处理
        if intent == "报修":
            ticket_id = get_next_ticket_id()
            answer += f"\n\n🔧 系统已自动生成报修工单，工单号：{ticket_id}。我们的维修人员会尽快联系您，请保持电话畅通。"
        elif intent == "投诉":
            answer = "非常抱歉给您带来不好的体验，您的问题已记录并将上报给相关负责人，我们会在3个工作日内回复您。\n\n" + answer

    except Exception as e:
        answer = f"抱歉，AI 服务暂时不可用：{str(e)}"
        sources = []

    return ChatResponse(answer=answer, sources=sources, ticket_id=ticket_id)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
