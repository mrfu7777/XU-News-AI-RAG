# xu-ai-news-rag 使用说明书

本项目是一个轻量级的智能新闻采集与问答系统 (RAG)。它包含一个 Python Flask 后端（用于存储和向量检索）和一个 Vue 3 前端（用于管理和交互）。系统设计为配合 [n8n](https://n8n.io/) 使用，由 n8n 负责数据采集和 LLM 编排。

## 1. 环境准备

在开始之前，请确保您的机器上安装了以下软件：
*   **Python**: 3.9 或更高版本
*   **Node.js**: 16.0 或更高版本 (推荐使用 LTS)
*   **Git**

---

## 2. 安装与启动

### 2.1 启动后端 (Backend)

后端负责 SQLite 数据库存储和 FAISS 向量检索。

1.  进入后端目录：
    ```bash
    cd backend
    ```
2.  创建虚拟环境 (推荐，可选)：
    ```bash
    python -m venv venv
    source venv/bin/activate  # macOS/Linux
    # 或 venv\Scripts\activate # Windows
    ```
3.  安装依赖：
    ```bash
    pip install -r requirements.txt
    ```
    *注意：首次运行会下载 embedding 模型 (`all-MiniLM-L6-v2`)，大约 80MB，请保持网络通畅。*
4.  启动服务：
    ```bash
    python app.py
    ```
    服务将在 `http://0.0.0.0:5001` 启动。

### 2.2 启动前端 (Frontend)

前端提供管理界面和对话窗口。

1.  进入前端目录：
    ```bash
    cd frontend
    ```
2.  安装依赖：
    ```bash
    npm install
    ```
3.  启动开发服务器：
    ```bash
    npm run dev
    ```
    服务将在 `http://localhost:3000` 启动。

---

## 3. 功能使用指南

### 3.1 登录系统
打开浏览器访问 `http://localhost:3000`。
*   **默认账号**: `admin`
*   **默认密码**: `123456`

### 3.2 系统模块
登录后，您将看到控制台面板：
1.  **新闻管理 (News Management)**:
    *   查看已入库的新闻列表。
    *   点击 "Delete" 按钮删除新闻（同时会重建向量索引）。
2.  **数据统计 (Statistics)**:
    *   查看系统中的热门关键词统计（目前为模拟数据）。
3.  **智能问答 (AI Chat)**:
    *   与您的私有知识库进行对话。
    *   **重要**: 此功能依赖 n8n Webhook（见下文配置）。

---

## 4. n8n 集成配置 (核心)

本系统的核心逻辑依赖 n8n 进行串联。请按照以下步骤配置您的 n8n 工作流。

### 4.1 配置数据采集 (n8n -> Backend)
当 n8n 抓取到新闻后，需调用后端 API 进行入库。

*   **节点类型**: HTTP Request
*   **Method**: `POST`
*   **URL**: `http://<您的后端IP>:5001/api/news/insert`
*   **Authentication**: Generic Credential Type -> Header Auth
    *   Name: `Authorization`
    *   Value: `Bearer mock-token`
*   **Body Parameters (JSON)**:
    ```json
    {
      "title": "新闻标题",
      "content": "新闻正文内容...",
      "source": "来源(如 TechCrunch)"
    }
    ```

### 4.2 配置 AI 问答 (Frontend -> n8n)
前端聊天框会将问题发送给 n8n，由 n8n 处理 RAG 逻辑。

1.  **在 n8n 中**:
    *   创建一个 `Webhook` 节点 (Method: POST)。
    *   记录下该 Webhook 的 URL (默认已预设: `https://n8n.myaigc.top/webhook/chat`)。
    *   Webhook 接收的 Body 为 `{"body": {"question": "用户的问题"}}`。
    *   n8n 处理流程：Webhook -> HTTP Request (调用本系统 `/api/news/search`) -> IF (判断阈值 > 0.6) -> Ollama (生成回答) -> Respond to Webhook。
2.  **在前端系统中**:
    *   进入 **AI Chat** 标签页。
    *   点击输入框上方的 **Settings** 按钮。
    *   在 "N8N Webhook URL" 中填入上述 n8n 的 Webhook 地址。
    *   点击保存。

---

## 5. API 接口文档 (供 n8n 调用)

所有接口需在 Header 中携带 `Authorization: Bearer mock-token`。

| 方法 | 路径 | 描述 | 参数示例 |
| --- | --- | --- | --- |
| POST | `/api/news/insert` | 写入新闻并向量化 | `{"title": "...", "content": "...", "source": "..."}` |
| POST | `/api/news/search` | 向量检索 | `{"query": "搜索词"}` |
| POST | `/api/news/delete` | 删除新闻 | `{"id": 1}` |
| GET | `/api/news/list` | 获取列表 | 无 |

## 6. 常见问题

**Q: 启动后端时报错 `ModuleNotFoundError`?**
A: 请确保您已运行 `pip install -r requirements.txt` 并且处于虚拟环境中。

**Q: 聊天界面发送消息没反应？**
A: 请检查是否在前端 "Settings" 中配置了正确的 n8n Webhook URL。如果暂时没有 n8n，系统会自动调用本地 Search 接口作为兜底（仅返回搜索到的片段，不生成对话）。

**Q: 数据存在哪里？**
A: 所有数据存储在 `backend/data/` 目录下：
*   `news.db`: SQLite 数据库文件。
*   `faiss_index.bin`: 向量索引文件。
*   `id_map.pkl`: ID 映射文件。
如果要重置系统，可以删除该目录下的文件。
