from fastapi import FastAPI

from app.config import settings

app = FastAPI(
    title="二手交易 AI 智能导购与商品文案助手",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict:
    return {
        "code": 0,
        "message": "ok",
        "data": {
            "status": "UP",
            "service": "ai-assistant",
            "model": settings.llm_model,
        },
    }
