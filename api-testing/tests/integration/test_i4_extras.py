"""I4：图片上传、请求追踪与 AI 文案入口的接口回归。"""

from __future__ import annotations

import base64
import re
import uuid

import pytest

pytestmark = pytest.mark.integration

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "YAAAAAYAAjCB0C8AAAAASUVORK5CYII="
)


def _upload(
    user,
    config,
    *,
    filename: str,
    content: bytes,
    content_type: str,
    endpoint: str = "/api/files",
):
    return user.client.session.post(
        f"{config.market_base_url}{endpoint}",
        files={"file": (filename, content, content_type)},
        headers={"Authorization": f"Bearer {user.token}"},
        timeout=30,
    )


def test_request_id_is_echoed_by_market_and_ai(market_client, ai_client):
    request_id = f"itm4-{uuid.uuid4().hex[:20]}"

    market = market_client.get("/api/health", headers={"X-Request-Id": request_id})
    assert market.status_code == 200, market.text
    assert market.header("X-Request-Id") == request_id

    ai = ai_client.get("/health", headers={"X-Request-Id": request_id})
    assert ai.status_code == 200, ai.text
    assert ai.header("X-Request-Id") == request_id


def test_image_upload_and_product_cover(user_factory, product_factory, market_client, config):
    user = user_factory("i4")
    uploaded = _upload(
        user,
        config,
        filename="cover.png",
        content=PNG_1X1,
        content_type="image/png",
    )
    assert uploaded.status_code == 200, uploaded.text
    body = uploaded.json()
    assert body["code"] == 0, body
    image_url = body["data"]["url"]
    assert image_url.startswith("/api/files/")
    assert body["data"]["contentType"] == "image/png"

    image = market_client.session.get(f"{config.market_base_url}{image_url}", timeout=30)
    assert image.status_code == 200
    assert image.headers["Content-Type"].startswith("image/png")
    assert image.content.startswith(b"\x89PNG")

    product = product_factory(user, coverImage=image_url)
    detail = user.client.get(f"/api/products/{product['id']}")
    assert detail.status_code == 200, detail.text
    assert detail.data["coverImage"] == image_url


def test_image_upload_rejects_non_image(user_factory, config):
    user = user_factory("i4")
    uploaded = _upload(
        user,
        config,
        filename="notes.txt",
        content=b"not an image",
        content_type="text/plain",
    )
    assert uploaded.status_code == 400, uploaded.text
    assert uploaded.json()["code"] == 40000


def test_image_upload_requires_auth(market_client, config):
    uploaded = market_client.session.post(
        f"{config.market_base_url}/api/files",
        files={"file": ("cover.png", PNG_1X1, "image/png")},
        timeout=30,
    )
    assert uploaded.status_code == 401, uploaded.text
    assert uploaded.json()["code"] == 40100


def test_image_upload_images_alias(user_factory, config):
    user = user_factory("i4")
    uploaded = _upload(
        user,
        config,
        filename="alias.png",
        content=PNG_1X1,
        content_type="image/png",
        endpoint="/api/files/images",
    )
    assert uploaded.status_code == 200, uploaded.text
    assert uploaded.json()["data"]["url"].startswith("/api/files/")


def test_image_upload_rejects_empty_file(user_factory, config):
    user = user_factory("i4")
    uploaded = _upload(
        user,
        config,
        filename="empty.png",
        content=b"",
        content_type="image/png",
    )
    assert uploaded.status_code == 400, uploaded.text
    assert uploaded.json()["code"] == 40000


def test_image_upload_rejects_oversize_file(user_factory, config):
    user = user_factory("i4")
    uploaded = _upload(
        user,
        config,
        filename="huge.png",
        content=PNG_1X1 + b"\x00" * (3 * 1024 * 1024),
        content_type="image/png",
    )
    assert uploaded.status_code == 400, uploaded.text
    assert uploaded.json()["code"] == 40000


def test_image_upload_rejects_spoofed_mime(user_factory, config):
    user = user_factory("i4")
    uploaded = _upload(
        user,
        config,
        filename="fake.png",
        content=b"not an image at all",
        content_type="image/png",
    )
    assert uploaded.status_code == 400, uploaded.text
    assert uploaded.json()["code"] == 40000


def test_image_upload_neutralises_traversal_filename(user_factory, config):
    user = user_factory("i4")
    uploaded = _upload(
        user,
        config,
        filename="../../outside.png",
        content=PNG_1X1,
        content_type="image/png",
    )
    assert uploaded.status_code == 200, uploaded.text
    data = uploaded.json()["data"]
    assert re.fullmatch(r"/api/files/[a-f0-9]{32}\.png", data["url"]), data
    assert data["originalName"] == "outside.png"
    assert ".." not in data["url"]
