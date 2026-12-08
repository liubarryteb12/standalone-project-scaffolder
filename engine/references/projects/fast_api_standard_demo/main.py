"""
FastAPI 生产级微服务骨架范例 (references/projects/fast_api_standard_demo/main.py)
用于供 AI 编写接口时作为只读参考对齐。
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="FastAPI Standard Demo", version="1.0.0")

class HealthResponse(BaseModel):
    status: str
    code: int

@app.get("/health", response_model=HealthResponse)
def health_check():
    return {"status": "ok", "code": 200}
