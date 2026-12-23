import json
import asyncio
from fastapi import FastAPI, Path, Query, HTTPException
from pydantic import BaseModel, Field, ValidationError
from fastapi.responses import HTMLResponse, FileResponse, StreamingResponse
from llm_client import send_chat, send_chat_stream

app = FastAPI()
@app.get("/")
def read_root():
    return {"Hello": "World"}

# 路径参数示例
@app.get("/book/{book_id}")
def read_book(book_id: int):
    return {"book_id": book_id}

# 路径参数-类型注解
@app.get("/news/{news_id}")
def read_news(news_id: int = Path(..., ge=1, le=100, description="新闻ID")):
    return {"news_id": news_id}
@app.get("/news/{news_name}")
def read_news_name(news_name: str = Path(..., min_length=2, max_length=10, description="新闻名称")):
    return {"news_name": news_name}

# 请求参数-类型注解
@app.get("/book/type/")
def read_book_type(book_type: str = Query(None, min_length=2, max_length=10, description="书籍类型")):
    return {"book_type": book_type}
@app.get("/book/price/")
def read_book_price(price: float = Query(..., gt=50, le=100, description="书籍价格")):
    return {"price": price}

# 请求体参数-类型注解Field
class Book(BaseModel):
    title: str = Field(..., min_length=2, max_length=20, description="书名")
    author: str = Field(..., min_length=2, max_length=10, description="作者")
    published_name: str = Field(default="毛永豪出版社", min_length=2, max_length=10, description="出版名称")
    price: float = Field(..., gt=0, description="价格")
@app.post("/book/")
def create_book(book: Book):
    return {"book": book}

# 响应格式-默认是JSON，也可以是HTML, plain text, file, streaming, redirect
# 1.返回类型如html和plain text固定的格式，就是使用装饰器
@app.get("/html/", response_class=HTMLResponse)
def read_html():
    html_content = """
    <html>
        <head>
            <title>HTML Page</title>
        </head>
        <body>
            <h1>Hello, World!</h1>
        </body>
    </html>
    """
    return HTMLResponse(content=html_content)
@app.get("/file/", response_class=FileResponse)
def read_file():
    return FileResponse(path="example.txt", filename="example.txt")
# 2.自定义响应格式-Json
class User(BaseModel):
    name: str
    age: int
@app.get("/json/{id}", response_model=User)
def read_json(id: int):
    return {"name": f"XYZ Publications {id}", "age": 29}

# 异常处理
@app.get("/error/{id}")
def read_error(id: int):
    id_list = [1, 2, 3]
    if id not in id_list:
        raise HTTPException(status_code=404, detail="BookId not found")
    return {"id": id}

# 1.使用接口调用大模型
class ReqChat(BaseModel):
    message: str
@app.post("/ai/chat")
def chat(req: ReqChat):
    try:
        messages = [
            {"role": "system", "content": "你叫毛永豪"},
            {"role": "user", "content": req.message}
        ]
        answer = send_chat(messages)
        return {"reply" : answer}
    except Exception as e:
        error_text = str(e)
        if "401" in error_text or "authorization" in error_text.lower():
            raise HTTPException(401, detail="你的密钥不存在！")
        if "timeout" in error_text:
            raise HTTPException(504, detail="大模型请求超时！")
        raise HTTPException(500, detail=f"调用模型失败：{error_text}")

# 2.接收大模型json数据
class ExtractResult(BaseModel):
    name: str
    phone: str
    intent: str
class ExtractReq(BaseModel):
    text: str
# 让大模型进行信息抽取，返回一个json数据给我
def try_extract(text: str) -> ExtractResult:
    msgs = [
        {
            "role": "system",
            "content": "你是信息抽取工具，严格输出JSON，字段 name, phone, intent。没有对应信息就返回空字符串，不要输出别的文字。"
        },
        {"role": "user", "content": f"抽取这段文字：{text}"}
    ]
    answer = send_chat(msgs)
    data = json.loads(answer)
    return ExtractResult(**data)
@app.post("/ai/extract")
def ai_extract(req: ExtractReq):
    try:
        return try_extract(req.text)
    except (json.JSONDecodeError, ValidationError):
        # 失败，重试一次
        try:
            return try_extract(req.text)
        except Exception:
            raise HTTPException(status_code=422, detail="信息抽取失败，无法解析为指定JSON结构")


# 3.让大模型保存会话记忆，下次对话时能记住上次对话的内容

# 任务1：dict[str, list[dict]] 保存会话历史
history_store: dict[str, list[dict]] = {}

# 任务3：截断配置：保留最近 N 轮对话 + system 提示词
KEEP_ROUND = 3  # 保留最近 3 轮一问一答
SYSTEM_PROMPT = {"role": "system", "content": "你是一个乐于助人的助手"}
# 任务2：根据 session_id 获取会话历史
def get_trimmed_messages(session_id: str) -> list[dict]:
    """拿到这个会话历史，并且截断"""
    full_msg = history_store.get(session_id, [SYSTEM_PROMPT])
    # 分离 system 消息（只取第一条 system）和后面的对话
    system_msg = full_msg[0] if full_msg[0]["role"] == "system" else SYSTEM_PROMPT
    chat_history = full_msg[1:]

    # 一轮 = user + assistant；只保留最后的 KEEP_ROUND 轮
    if len(chat_history) > KEEP_ROUND * 2:
        chat_history = chat_history[-(KEEP_ROUND * 2):]

    return [system_msg] + chat_history
class ChatSessionReq(BaseModel):
    session_id: str
    message: str
@app.post("/ai/chat_session")
def chat_session(req: ChatSessionReq):
    sid = req.session_id
    # 获取截断之后的历史
    msg_list = get_trimmed_messages(sid)
    # 追加当前用户消息
    msg_list.append({"role": "user", "content": req.message})

    try:
        answer = send_chat(msg_list)
        # 把模型回答追加进历史
        msg_list.append({"role": "assistant", "content": answer})
        # 写回存储
        history_store[sid] = msg_list
        return {"reply": answer, "session_id": sid}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"调用失败：{str(e)}")

# 4.大模型流式输出
class ChatReq(BaseModel):
    message: str

# 把 send_chat_stream 产出的文本片段包装成 SSE 格式（data: 内容 + 空行）
def sse_stream(messages: list):
    try:
        for text in send_chat_stream(messages):
            # SSE 规定每条数据行以 "data: " 开头；
            # 片段自带的换行要变成多行 data:，否则会破坏帧结构
            yield f"data: {text.replace(chr(10), chr(10) + 'data: ')}\n\n"
    except Exception as e:
        # 流一旦开始，HTTP 状态码已发出，错误只能作为流里的一条消息返回
        yield f"data: [错误] 调用模型失败：{str(e)}\n\n"

@app.post("/ai/chat/stream")
async def chat_stream(req: ChatReq):
    messages = [
        {"role": "system", "content": "你是一个乐于助人的助手"},
        {"role": "user", "content": req.message}
    ]
    return StreamingResponse(
        sse_stream(messages),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

