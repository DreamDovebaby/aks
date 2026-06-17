# 🏠 小智 · 智慧物业助手

基于大模型（DeepSeek）的智能物业客服系统，具备 RAG 知识库问答、意图识别、自动化工单生成、多业主个性化服务能力。

## 解决的核心痛点

| 痛点 | 传统方式 | 本系统方案 |
|------|---------|-----------|
| 重复咨询占用人力 | 人工接电话，80%是常见问题 | RAG 私有知识库自动回答 |
| 报修分类派单慢 | 人工听描述再手动填单 | AI 意图识别 + 自动生成工单号 |
| 个性化服务缺失 | 无法关联业主信息 | 多业主身份切换，注入个人数据 |
| 客服下班无人响应 | 仅工作时间 | 7×24 小时在线 |

## 核心功能

- **💬 智能问答**：基于物业服务手册的 RAG 检索增强生成，回答有据可查
- **🔧 自动报修**：识别报修意图，自动生成工单号并追加处理提示
- **📢 投诉安抚**：识别投诉意图，自动加入安抚话术并记录上报
- **👤 多业主切换**：支持游客模式 + 多个业主身份，查询个人账单与工单
- **🔄 持续对话**：保留最近 3 轮上下文，支持追问和连续交流
- **🎨 温馨界面**：暖色调移动端适配 UI，快捷按钮一键触发

## 技术架构

```
┌─────────────┐     HTTP/JSON      ┌──────────────┐     API Call     ┌─────────────┐
│  Streamlit  │ ──────────────────> │  FastAPI     │ ───────────────> │  DeepSeek   │
│  (前端 UI)  │ <────────────────── │  (后端服务)  │ <─────────────── │  (大模型)   │
└─────────────┘     ChatResponse    └──────┬───────┘                 └─────────────┘
                                           │
                                    ┌──────┴──────┐
                                    │  ChromaDB   │
                                    │  (向量库)   │
                                    └─────────────┘
```

| 层级 | 技术 | 说明 |
|------|------|------|
| **前端** | Streamlit 1.58 | Python 快速构建交互式 UI，移动端自适应 |
| **后端** | FastAPI 0.137 | 高性能异步 API 框架 |
| **模型** | DeepSeek Chat | 通过 OpenAI 兼容接口调用 |
| **向量库** | ChromaDB + sentence-transformers | 物业知识文档的向量检索 |
| **嵌入** | paraphrase-multilingual-MiniLM-L12-v2 | 多语言语义嵌入模型 |

## 项目结构

```
aks/
├── backend/
│   ├── main.py              # FastAPI 后端：API 路由 + RAG + 意图识别
│   └── knowledge_base.py    # 知识库模块：文档加载、向量化、检索
├── frontend/
│   └── streamlit_app.py     # Streamlit 前端：聊天 UI + 身份选择
├── data/
│   ├── docs/
│   │   └── 服务手册.txt     # 物业知识库原始文档
│   ├── users.json           # 业主数据（账单、工单、车位）
│   └── ticket_seq.txt       # 工单序号自增文件
├── chroma_db/               # 向量数据库（自动生成）
├── venv/                    # Python 虚拟环境
├── .env                     # API Key 配置（不提交 Git）
├── .env.example             # 环境变量模板
├── .gitignore
├── requirements.txt
└── README.md
```

## 快速开始

### 前置要求

- Python ≥ 3.9
- DeepSeek API Key（或其他 OpenAI 兼容 API）

### 安装与运行

```bash
# 1. 克隆项目
git clone <repo-url>
cd aks

# 2. 创建虚拟环境
python -m venv venv
source venv/bin/activate       # Linux/Mac
# venv\Scripts\activate        # Windows

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env，填入 API Key

# 5. 初始化向量知识库
python backend/knowledge_base.py

# 6. 启动后端
python backend/main.py

# 7. 新终端，启动前端
streamlit run frontend/streamlit_app.py
```

访问 `http://localhost:8501` 即可使用。

## API 接口

### POST /api/chat

智能问答接口，支持对话历史和用户身份注入。

**请求体：**
```json
{
  "question": "我欠了多少物业费",
  "user_id": "3-1-501",
  "history": [
    {"role": "user", "content": "你好"},
    {"role": "assistant", "content": "您好！我是小智，..."}
  ]
}
```

**响应：**
```json
{
  "answer": "您好，张先生。您目前物业费欠费为1260.0元。",
  "sources": ["XX小区物业服务手册..."],
  "ticket_id": ""
}
```

### GET /health

健康检查：`{"status": "ok"}`

## 业主数据（示例）

系统内置 3 个测试账户（`data/users.json`）：

| 账号 | 业主 | 房号 | 物业费欠费 |
|------|------|------|-----------|
| 3-1-501 | 张三 | 3号楼1单元501 | ¥1,260.00 |
| 5-2-1203 | 李阿姨 | 5号楼2单元1203 | ¥0（已缴清） |
| 8-1-702 | 王先生 | 8号楼1单元702 | ¥2,520.00 |

## 工单系统

- 报修意图自动识别 → 生成工单号 `REP-YYYYMMDD-XXX`
- 序号自增存储在 `data/ticket_seq.txt`
- 前端显示橙色工单卡片
- 投诉意图自动加入安抚话术

## 技术细节

### RAG 流程
1. 用户输入 → ChromaDB 相似检索（top-3）
2. 检索片段 + 业主信息 → 拼入 Prompt
3. DeepSeek 生成带引用的回答

### 持续对话
- 前端维护 `st.session_state.messages` 显示完整历史
- 请求时截取最近 3 轮（6 条）发往后端
- 后端拼入 messages 数组，模型感知上下文

### 意图识别
- 独立调用 DeepSeek（temperature=0），返回结构化 JSON
- 三种意图：`咨询` / `报修` / `投诉`
- 报修自动生成工单，投诉前置安抚话术

## License

MIT
