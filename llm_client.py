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
