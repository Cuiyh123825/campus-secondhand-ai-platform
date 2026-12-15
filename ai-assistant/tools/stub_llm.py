from __future__ import annotations

import asyncio
import json
import os
import re
import time
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse


def _copywriting_reply(messages: list[dict[str, Any]]) -> str:
    prompt = ""
    for message in reversed(messages):
        if message.get("role") == "user":
            prompt = str(message.get("content", ""))
            break
    name_match = re.search(r"物品名称：(.+)", prompt)
    range_match = re.search(r"平台参考价：\s*([0-9.]+)\s*-\s*([0-9.]+)\s*元", prompt)
    name = name_match.group(1).strip() if name_match else "闲置物品"
    if range_match:
        low, high = float(range_match.group(1)), float(range_match.group(2))
    else:
        low, high = 100.0, 150.0
    return json.dumps(
        {
            "title": f"九成新 {name}",
            "description": f"出一件{name}，成色良好，功能正常，支持校内面交。",
            "suggestedPriceMin": low,
            "suggestedPriceMax": high,
        },
        ensure_ascii=False,
    )


def _guide_reply() -> str:
    return "根据在售商品和预算条件，建议优先查看下面这些匹配商品，具体成色和价格请以商品页为准。"


_MODES = {"normal", "slow", "error", "bad_json", "disconnect"}


def _mode(request: Request, default: str) -> str:
    return request.headers.get("X-Stub-Mode", default)


def _delay(request: Request, default: float = 0.0) -> float:
    raw = request.headers.get("X-Stub-Delay", str(default))
    try:
        return max(0.0, float(raw))
    except ValueError:
        return 0.0


def create_app(default_mode: str | None = None) -> FastAPI:
    fallback_mode = default_mode or os.getenv("STUB_MODE", "normal")
    try:
        initial_delay = max(0.0, float(os.getenv("STUB_DELAY", "0")))
    except ValueError:
        initial_delay = 0.0
    state = {"mode": fallback_mode, "delay": initial_delay}
    app = FastAPI(title="Campus Market LLM Stub", version="0.1.0")

    @app.get("/health")
    async def health() -> dict:
        return {"status": "UP", "mode": state["mode"]}

    @app.get("/__stub/control")
    async def get_control() -> dict:
        return {"mode": state["mode"], "delay": state["delay"]}

    @app.post("/__stub/control")
    async def set_control(request: Request) -> Any:
        payload = await request.json()
        mode = str(payload.get("mode", state["mode"]))
        if mode not in _MODES:
            return JSONResponse(
                status_code=400,
                content={"error": f"unsupported stub mode: {mode}"},
            )
        try:
            delay = max(0.0, float(payload.get("delay", state["delay"])))
        except (TypeError, ValueError):
            return JSONResponse(
                status_code=400,
                content={"error": "delay must be a non-negative number"},
            )
        state["mode"] = mode
        state["delay"] = delay
        return {"mode": state["mode"], "delay": state["delay"]}

    @app.post("/chat/completions")
    @app.post("/v1/chat/completions")
    async def chat_completions(request: Request) -> Any:
        payload = await request.json()
        mode = _mode(request, state["mode"])
        delay = _delay(request, state["delay"])
        if mode == "slow" and delay <= 0:
            delay = 1.0
        messages = payload.get("messages") or []
        system_text = "\n".join(
            str(message.get("content", ""))
            for message in messages
            if message.get("role") == "system"
        )
        is_copywriting = "只输出一个 JSON" in system_text or "商品文案助手" in system_text
        content = _copywriting_reply(messages) if is_copywriting else _guide_reply()
        stream = bool(payload.get("stream"))

        if mode == "error":
            return JSONResponse(
                status_code=500,
                content={"error": {"message": "stub error", "type": "server_error"}},
            )

        if stream:
            async def events():
                if delay:
                    await asyncio.sleep(delay)
                if mode == "disconnect":
                    chunk = content[: max(1, len(content) // 2)]
                    yield f"data: {json.dumps({'choices': [{'index': 0, 'delta': {'content': chunk}}]}, ensure_ascii=False)}\n\n"
                    return
                chunks = [content[index : index + 12] for index in range(0, len(content), 12)] or [content]
                for chunk in chunks:
                    yield f"data: {json.dumps({'choices': [{'index': 0, 'delta': {'content': chunk}, 'finish_reason': None}]}, ensure_ascii=False)}\n\n"
                    if delay:
                        await asyncio.sleep(delay)
                yield f"data: {json.dumps({'choices': [{'index': 0, 'delta': {}, 'finish_reason': 'stop'}]}, ensure_ascii=False)}\n\n"
                yield "data: [DONE]\n\n"

            return StreamingResponse(
                events(),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache"},
            )

        if mode == "bad_json":
            content = "这不是一个 JSON 对象"
        if delay:
            await asyncio.sleep(delay)
        return {
            "id": "chatcmpl-stub",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": "stub",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
        }

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("STUB_PORT", "9000"))
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
