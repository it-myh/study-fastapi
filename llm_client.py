# llm_client.py
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # 加载 .env 文件

client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY"),
)
model_name = os.getenv("MODEL")

# 这是非流式请求的函数
def send_chat(messages: list):
    """
    messages: 标准对话列表，例如 [{"role":"user","content":"hello"}]
    返回模型回答文本
    """
    resp = client.chat.completions.create(
        model=model_name,
        messages=messages,
        stream=False,
        #response_format={"type": "json_object"}
    )
    return resp.choices[0].message.content
# 这是流式请求的函数
def send_chat_stream(messages: list):
    """
    messages: 标准对话列表，例如 [{"role":"user","content":"hello"}]
    这是一个生成器：每收到模型的一小段增量文本就 yield 一次
    """
    resp = client.chat.completions.create(
        model=model_name,
        messages=messages,
        stream=True,
        #response_format={"type": "json_object"}
    )
    for chunk in resp:
        if not chunk.choices:  # 个别分片（如最后带 usage 的块）可能没有 choices，跳过
            continue
        content = chunk.choices[0].delta.content
        if content:
            yield content
