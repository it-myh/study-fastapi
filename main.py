from fastapi import FastAPI, Path, Query, HTTPException
from pydantic import BaseModel, Field
from fastapi.responses import HTMLResponse, FileResponse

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

#异常处理
@app.get("/error/{id}")
def read_error(id: int):
    id_list = [1, 2, 3]
    if id not in id_list:
        raise HTTPException(status_code=404, detail="BookId not found")
    return {"id": id}

