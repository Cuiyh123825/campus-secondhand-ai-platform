from __future__ import annotations

import logging
import re
import time
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse

from app.auth import AuthenticatedUser, JwtAuthenticator
from app.config import Settings
from app.context import ConversationContext
from app.copywriting import CopywritingService
from app.db import Database
from app.errors import ApiError, DatabaseUnavailable, envelope
from app.guide import GuideService
from app.llm import LLMClient
from app.negotiation import NegotiationService
from app.price_advice import PriceAdviceService
from app.rate_limit import RequestLimiter
from app.schemas import (
    CopywritingRequest,
    GuideRequest,
    NegotiationRequest,
    PriceAdviceRequest,
)
from app.sensitive import SensitiveWordService

logger = logging.getLogger(__name__)
SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$")
REQUEST_ID_HEADER = "X-Request-Id"


@dataclass
class Services:
    settings: Settings
    db: Any
    sensitive: Any
    context: Any
    llm: Any
    auth: Any
    limiter: Any

    async def start(self) -> None:
        await self.sensitive.start()

    async def stop(self) -> None:
        await self.sensitive.stop()
        await self.context.close()
        await self.limiter.close()


def build_services(settings: Settings | None = None) -> Services:
    settings = settings or Settings()
    db = Database(settings)
    return Services(
        settings=settings,
        db=db,
        sensitive=SensitiveWordService(db, settings.sensitive_refresh_seconds),
        context=ConversationContext(settings.redis_url),
        llm=LLMClient(settings),
        auth=JwtAuthenticator(settings),
        limiter=RequestLimiter(settings),
    )


def get_services(request: Request) -> Services:
    return request.app.state.services


async def require_ai_user(
    request: Request,
    services: Services = Depends(get_services),
) -> AuthenticatedUser:
    user = services.auth.authenticate(request.headers.get("authorization"))
    await services.limiter.consume(user.user_id)
    return user


def success(data: object) -> dict:
    return envelope(0, "ok", data)


def create_app(services: Services | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        active_services = services or build_services()
        await active_services.start()
        app.state.services = active_services
        try:
            yield
        finally:
            await active_services.stop()

    app = FastAPI(
        title="校园二手交易 AI 导购与文案助手",
        version="0.4.0",
        description="基于二手交易业务的 AI 文案、价格建议、议价话术与规则检索导购服务",
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        incoming = request.headers.get(REQUEST_ID_HEADER)
        request_id = incoming if incoming and SAFE_REQUEST_ID.match(incoming) else uuid.uuid4().hex
        request.state.request_id = request_id
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception(
                "请求异常 request_id=%s method=%s path=%s",
                request_id,
                request.method,
                request.url.path,
            )
            raise
        response.headers[REQUEST_ID_HEADER] = request_id
        logger.info(
            "request_id=%s method=%s path=%s status=%s duration_ms=%.1f",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            (time.perf_counter() - started) * 1000,
        )
        return response

    @app.exception_handler(ApiError)
    async def api_error_handler(_: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.http_status,
            content=envelope(exc.code, exc.message, exc.data),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors = exc.errors()
        first = errors[0] if errors else {}
        location = ".".join(
            str(part)
            for part in first.get("loc", [])
            if part not in {"body", "query", "path"}
        )
        message = "参数校验失败"
        if location:
            message += f"：{location}"
        detail = first.get("msg")
        if detail:
            message += f" {detail}"
        return JSONResponse(status_code=400, content=envelope(40000, message))

    @app.exception_handler(DatabaseUnavailable)
    async def database_error_handler(_: Request, __: DatabaseUnavailable) -> JSONResponse:
        logger.warning("数据库不可用，P2 请求返回 50300")
        return JSONResponse(
            status_code=503,
            content=envelope(50300, "数据库暂不可用"),
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("AI 服务未处理异常: %s", type(exc).__name__)
        return JSONResponse(status_code=500, content=envelope(50000, "服务内部错误"))

    @app.get("/health")
    async def health(services: Services = Depends(get_services)) -> dict:
        return success(
            {
                "status": "UP",
                "service": "ai-assistant",
                "model": services.settings.llm_model,
            }
        )

    @app.post("/api/ai/copywriting")
    async def copywriting(
        payload: CopywritingRequest,
        _user: AuthenticatedUser = Depends(require_ai_user),
        services: Services = Depends(get_services),
    ) -> dict:
        result = await CopywritingService(
            db=services.db,
            llm=services.llm,
            sensitive=services.sensitive,
            settings=services.settings,
        ).generate(payload)
        return success(result.model_dump(mode="json", by_alias=True))

    @app.post("/api/ai/price-advice")
    async def price_advice(
        payload: PriceAdviceRequest,
        _user: AuthenticatedUser = Depends(require_ai_user),
        services: Services = Depends(get_services),
    ) -> dict:
        result = await PriceAdviceService(
            db=services.db,
            llm=services.llm,
            sensitive=services.sensitive,
            settings=services.settings,
        ).advise(payload)
        return success(result.model_dump(mode="json", by_alias=True))

    @app.post("/api/ai/negotiate")
    async def negotiate(
        payload: NegotiationRequest,
        user: AuthenticatedUser = Depends(require_ai_user),
        services: Services = Depends(get_services),
    ) -> dict:
        result = await NegotiationService(
            db=services.db,
            llm=services.llm,
            sensitive=services.sensitive,
            settings=services.settings,
        ).advise(payload, user_id=user.user_id)
        return success(result.model_dump(mode="json", by_alias=True))

    @app.post("/api/ai/guide")
    async def guide(
        payload: GuideRequest,
        user: AuthenticatedUser = Depends(require_ai_user),
        services: Services = Depends(get_services),
    ):
        service = GuideService(
            db=services.db,
            llm=services.llm,
            sensitive=services.sensitive,
            context=services.context,
            settings=services.settings,
        )
        plan = await service.prepare(payload, user_id=user.user_id)
        if payload.stream:
            return StreamingResponse(
                service.stream_events(plan),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
            )
        result = await service.non_stream(plan)
        return success(result.model_dump(mode="json", by_alias=True))

    return app


app = create_app()
