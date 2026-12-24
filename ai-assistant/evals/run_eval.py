from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any

import httpx
import pymysql

EVALS_DIR = Path(__file__).resolve().parent
ROOT = EVALS_DIR.parents[1]
SEED_MARKER = "[eval-seed]"


def load_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key] = value
    return values


def require(values: dict[str, str], key: str) -> str:
    value = values.get(key, "").strip()
    if not value:
        raise SystemExit(f"missing required setting: {key}")
    return value


class Seed:
    def __init__(self, env: dict[str, str]) -> None:
        self.conn = pymysql.connect(
            host=require(env, "TEST_DB_HOST"),
            port=int(require(env, "TEST_DB_PORT")),
            user=require(env, "TEST_DB_USER"),
            password=require(env, "TEST_DB_PASSWORD"),
            database=require(env, "TEST_DB_NAME"),
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True,
        )

    def cleanup(self) -> None:
        with self.conn.cursor() as cursor:
            cursor.execute(
                "DELETE FROM product WHERE description LIKE %s",
                (f"%{SEED_MARKER}%",),
            )

    def insert(self, products: list[dict[str, Any]], user_id: int) -> dict[str, int]:
        self.cleanup()
        with self.conn.cursor() as cursor:
            cursor.execute("SELECT id FROM user WHERE id = %s", (user_id,))
            if cursor.fetchone() is None:
                raise RuntimeError(f"seed user {user_id} missing")
            for product in products:
                cursor.execute(
                    """
                    INSERT INTO product
                        (user_id, category_id, title, description, price,
                         original_price, item_condition, cover_image, status, deleted)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, NULL, 'ON_SALE', 0)
                    """,
                    (
                        user_id,
                        int(product["categoryId"]),
                        str(product["title"]),
                        str(product["description"]),
                        str(product["price"]),
                        str(product.get("originalPrice") or product["price"]),
                        str(product["itemCondition"]),
                    ),
                )
            cursor.execute(
                "SELECT id, title FROM product WHERE description LIKE %s",
                (f"%{SEED_MARKER}%",),
            )
            rows = cursor.fetchall()
        by_title = {row["title"]: int(row["id"]) for row in rows}
        result: dict[str, int] = {}
        for product in products:
            if product["title"] not in by_title:
                raise RuntimeError(f"seed product not found: {product['key']}")
            result[product["key"]] = by_title[product["title"]]
        return result

    def details(self, ids: list[int]) -> dict[int, dict[str, Any]]:
        if not ids:
            return {}
        placeholders = ",".join(["%s"] * len(ids))
        with self.conn.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT p.id, p.title, p.description, p.price, p.item_condition,
                       p.category_id, c.name AS category_name
                FROM product p JOIN category c ON c.id = p.category_id
                WHERE p.id IN ({placeholders})
                """,
                ids,
            )
            rows = cursor.fetchall()
        return {int(row["id"]): row for row in rows}

    def close(self) -> None:
        self.conn.close()


def p95(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, math.ceil(0.95 * len(ordered)) - 1)
    return ordered[index]


def json_object(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start < 0 or end <= start:
            raise
        value = json.loads(cleaned[start : end + 1])
    if not isinstance(value, dict):
        raise ValueError("judge did not return an object")
    return value


class Judge:
    def __init__(self, env: dict[str, str]) -> None:
        self.base_url = require(env, "LLM_BASE_URL").rstrip("/")
        self.model = env.get("LLM_MODEL", "deepseek-chat").strip() or "deepseek-chat"
        self.api_key = require(env, "LLM_API_KEY")
        self.client = httpx.Client(
            base_url=self.base_url,
            timeout=httpx.Timeout(90.0, connect=15.0),
            headers={"Authorization": f"Bearer {self.api_key}"},
        )
        self.calls = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0

    def close(self) -> None:
        self.client.close()

    def score(self, prompt: str) -> dict[str, Any]:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                response = self.client.post(
                    "/chat/completions",
                    json={
                        "model": self.model,
                        "messages": [
                            {
                                "role": "system",
                                "content": "你是严格的评测员。只输出一个合法 JSON 对象，不要输出解释或 markdown。",
                            },
                            {"role": "user", "content": prompt},
                        ],
                        "temperature": 0.0,
                        "max_tokens": 350,
                        "response_format": {"type": "json_object"},
                    },
                )
                if response.status_code == 429:
                    raise RuntimeError("judge rate limited (429)")
                response.raise_for_status()
                body = response.json()
                usage = body.get("usage") or {}
                self.calls += 1
                self.prompt_tokens += int(usage.get("prompt_tokens") or 0)
                self.completion_tokens += int(usage.get("completion_tokens") or 0)
                content = body["choices"][0]["message"]["content"]
                result = json_object(content)
                return result
            except Exception as exc:  # noqa: BLE001 - retry transient judge errors
                last_error = exc
                if attempt < 2:
                    time.sleep(2 ** (attempt + 1))
        raise RuntimeError(f"judge failed after 3 attempts: {last_error}")


def sse_guide(
    client: httpx.Client,
    base_url: str,
    token: str,
    question: str,
) -> dict[str, Any]:
    started = time.perf_counter()
    first_delta_ms: float | None = None
    products: list[dict[str, Any]] = []
    answer_parts: list[str] = []
    degraded = False
    finish_reason: str | None = None
    event: str | None = None
    data_lines: list[str] = []

    def handle_event(name: str, payload: dict[str, Any]) -> None:
        nonlocal first_delta_ms, products, degraded, finish_reason
        if name == "meta":
            products = list(payload.get("products") or [])
            degraded = bool(payload.get("degraded"))
        elif name == "delta":
            if first_delta_ms is None:
                first_delta_ms = round((time.perf_counter() - started) * 1000, 1)
            answer_parts.append(str(payload.get("text") or ""))
        elif name == "fallback":
            products = list(payload.get("products") or products)
            answer_parts.append(str(payload.get("message") or ""))
            degraded = True
        elif name == "error":
            answer_parts.append(str(payload.get("message") or ""))
        elif name == "done":
            degraded = degraded or bool(payload.get("degraded"))
            finish_reason = str(payload.get("finishReason") or "")

    with client.stream(
        "POST",
        f"{base_url}/api/ai/guide",
        headers={"Authorization": f"Bearer {token}"},
        json={"question": question, "stream": True},
    ) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if line == "":
                if event and data_lines:
                    handle_event(event, json.loads("\n".join(data_lines)))
                event = None
                data_lines = []
            elif line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:"):
                data_lines.append(line[5:].strip())
        if event and data_lines:
            handle_event(event, json.loads("\n".join(data_lines)))
    return {
        "products": products,
        "answer": "".join(answer_parts),
        "degraded": degraded,
        "finish_reason": finish_reason,
        "latency_ms": round((time.perf_counter() - started) * 1000, 1),
        "ttft_ms": first_delta_ms,
    }


def non_stream_guide(
    client: httpx.Client,
    base_url: str,
    token: str,
    question: str,
) -> dict[str, Any]:
    started = time.perf_counter()
    response = client.post(
        f"{base_url}/api/ai/guide",
        headers={"Authorization": f"Bearer {token}"},
        json={"question": question, "stream": False},
    )
    response.raise_for_status()
    body = response.json()
    if body.get("code") != 0:
        raise RuntimeError(f"guide API error: {body}")
    data = body["data"]
    return {
        "products": list(data.get("products") or []),
        "answer": str(data.get("answer") or ""),
        "degraded": bool(data.get("degraded")),
        "finish_reason": "stop",
        "latency_ms": round((time.perf_counter() - started) * 1000, 1),
        "ttft_ms": None,
    }


def copywriting(
    client: httpx.Client,
    base_url: str,
    token: str,
    case: dict[str, Any],
) -> dict[str, Any]:
    started = time.perf_counter()
    response = client.post(
        f"{base_url}/api/ai/copywriting",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": case["name"],
            "condition": case["condition"],
            "purchasePrice": case["purchasePrice"],
            "categoryId": case["categoryId"],
            "keywords": case["keywords"],
        },
    )
    response.raise_for_status()
    body = response.json()
    if body.get("code") != 0:
        raise RuntimeError(f"copywriting API error: {body}")
    data = body["data"]
    return {
        "title": data["title"],
        "description": data["description"],
        "suggested_price_min": data["suggestedPriceMin"],
        "suggested_price_max": data["suggestedPriceMax"],
        "degraded": bool(data["degraded"]),
        "latency_ms": round((time.perf_counter() - started) * 1000, 1),
    }


def guide_judge_prompt(
    question: str,
    answer: str,
    products: list[dict[str, Any]],
    details: dict[int, dict[str, Any]],
) -> str:
    compact_products = []
    for p in products:
        detail = details.get(int(p["id"]), {})
        compact_products.append(
            {
                "id": p.get("id"),
                "title": p.get("title"),
                "price": p.get("price"),
                "condition": p.get("condition"),
                "description": detail.get("description", ""),
            }
        )
    return f"""请评价一次校园二手交易导购回答，按 1-5 整数评分：
- relevance：回答是否直接回应用户的预算、成色、分类或关键词需求。
- grounding：回答是否只使用“候选商品”中的标题、描述、价格和属性，是否编造商品、价格或库存。
- usefulness：对买家下一步是否给出了可执行的建议。

注意：候选商品的描述是模型可见的事实来源；回答引用描述中的成色、配件、使用情况不算编造。只有候选商品中完全没有的信息才算编造。
用户问题：{question}
候选商品：{json.dumps(compact_products, ensure_ascii=False)}
助手回答：{answer}

只返回 JSON：
{{"relevance": 1, "grounding": 1, "usefulness": 1, "issues": "简要问题"}}"""


def copy_judge_prompt(case: dict[str, Any], result: dict[str, Any]) -> str:
    return f"""请评价一段校园二手商品文案，按 1-5 整数评分：
- title_score：标题是否包含物品名称、成色/关键词，是否自然、不夸大。
- description_score：描述是否与输入事实一致（成色、购买价、关键词），是否避免虚构配件/历史。
- price_score：参考价区间是否合理，是否大致低于购买价且区间不夸张。

输入：{json.dumps(case, ensure_ascii=False)}
生成结果：{json.dumps({k: result[k] for k in ("title", "description", "suggested_price_min", "suggested_price_max")}, ensure_ascii=False)}

只返回 JSON：
{{"title_score": 1, "description_score": 1, "price_score": 1, "issues": "简要问题"}}"""


def average_scores(items: list[dict[str, Any]], keys: list[str]) -> dict[str, float | None]:
    if not items:
        return {key: None for key in keys}
    return {
        key: round(mean(float(item["judge"][key]) for item in items), 3)
        for key in keys
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--market-base-url", default="http://127.0.0.1:8081")
    parser.add_argument("--ai-base-url", default="http://127.0.0.1:8002")
    parser.add_argument("--api-env", default=str(ROOT / "deploy/env/local/api-testing.env"))
    parser.add_argument("--demo-env", default=str(ROOT / "deploy/env/local/ai-assistant-demo.env"))
    parser.add_argument("--out", default=str(ROOT / "docs/metrics/artifacts/ai-eval-baseline.json"))
    parser.add_argument("--limit", type=int, default=0, help="smoke-test only; 0 means full dataset")
    parser.add_argument("--keep-data", action="store_true")
    args = parser.parse_args()

    api_env = load_env(Path(args.api_env))
    demo_env = load_env(Path(args.demo_env))
    catalog = json.loads((EVALS_DIR / "catalog.json").read_text(encoding="utf-8"))["products"]
    guide_cases = json.loads((EVALS_DIR / "guide_cases.json").read_text(encoding="utf-8"))["cases"]
    copy_cases = json.loads((EVALS_DIR / "copywriting_cases.json").read_text(encoding="utf-8"))["cases"]
    if args.limit:
        guide_cases = guide_cases[: args.limit]
        copy_cases = copy_cases[: args.limit]

    seed = Seed(api_env)
    judge = Judge(demo_env)
    client = httpx.Client(timeout=httpx.Timeout(180.0, connect=15.0))
    try:
        with client.stream("GET", f"{args.ai_base_url}/health") as health:
            health.raise_for_status()
        login = client.post(
            f"{args.market_base_url}/api/auth/login",
            json={
                "username": require(api_env, "ADMIN_USERNAME"),
                "password": require(api_env, "ADMIN_PASSWORD"),
            },
        )
        login.raise_for_status()
        login_body = login.json()
        if login_body.get("code") != 0:
            raise RuntimeError(f"market login failed: {login_body}")
        token = login_body["data"]["token"]
        user_id = 1
        product_ids = seed.insert(catalog, user_id)

        started = time.perf_counter()
        guide_results: list[dict[str, Any]] = []
        repeat_results: list[dict[str, Any]] = []
        for case in guide_cases:
            expected_ids = [product_ids[key] for key in case["expected"]]
            call = (
                sse_guide(client, args.ai_base_url, token, case["question"])
                if case["stream"]
                else non_stream_guide(client, args.ai_base_url, token, case["question"])
            )
            retrieved_ids = [int(p["id"]) for p in call["products"]]
            rank = next((i + 1 for i, pid in enumerate(retrieved_ids) if pid in expected_ids), None)
            details = seed.details(retrieved_ids)
            judged = judge.score(
                guide_judge_prompt(case["question"], call["answer"], call["products"], details)
            )
            guide_results.append(
                {
                    "id": case["id"],
                    "question": case["question"],
                    "stream": bool(case["stream"]),
                    "expected_keys": case["expected"],
                    "expected_ids": expected_ids,
                    "retrieved_ids": retrieved_ids,
                    "retrieved_titles": [p.get("title") for p in call["products"]],
                    "rank": rank,
                    "r_at_1": bool(rank is not None and rank <= 1),
                    "r_at_3": bool(rank is not None and rank <= 3),
                    "r_at_5": bool(rank is not None and rank <= 5),
                    "answer": call["answer"],
                    "degraded": call["degraded"],
                    "latency_ms": call["latency_ms"],
                    "ttft_ms": call["ttft_ms"],
                    "judge": judged,
                }
            )
            print(
                f"guide {case['id']}: rank={rank} degraded={call['degraded']} "
                f"latency={call['latency_ms']:.0f}ms judge={judged}",
                flush=True,
            )
            if case.get("repeat"):
                repeated = non_stream_guide(client, args.ai_base_url, token, case["question"])
                repeated_ids = [int(p["id"]) for p in repeated["products"]]
                repeated_details = seed.details(repeated_ids)
                repeated_judge = judge.score(
                    guide_judge_prompt(
                        case["question"], repeated["answer"], repeated["products"], repeated_details
                    )
                )
                repeat_results.append(
                    {
                        "id": case["id"],
                        "retrieved_ids": repeated_ids,
                        "answer": repeated["answer"],
                        "degraded": repeated["degraded"],
                        "latency_ms": repeated["latency_ms"],
                        "judge": repeated_judge,
                    }
                )

        copy_results: list[dict[str, Any]] = []
        for case in copy_cases:
            call = copywriting(client, args.ai_base_url, token, case)
            judged = judge.score(copy_judge_prompt(case, call))
            copy_results.append(
                {
                    **case,
                    **call,
                    "judge": judged,
                }
            )
            print(
                f"copy {case['id']}: degraded={call['degraded']} "
                f"latency={call['latency_ms']:.0f}ms judge={judged}",
                flush=True,
            )

        elapsed = round(time.perf_counter() - started, 1)
        repeat_checks: list[dict[str, Any]] = []
        by_id = {item["id"]: item for item in guide_results}
        for item in repeat_results:
            first = by_id[item["id"]]
            first_ids = set(first["retrieved_ids"])
            second_ids = set(item["retrieved_ids"])
            union = first_ids | second_ids
            repeat_checks.append(
                {
                    "id": item["id"],
                    "same_top1": bool(first["retrieved_ids"][:1] == item["retrieved_ids"][:1]),
                    "product_jaccard": round(len(first_ids & second_ids) / len(union), 3) if union else 1.0,
                    "same_answer": first["answer"].strip() == item["answer"].strip(),
                    "degraded": bool(item["degraded"]),
                    "judge": item["judge"],
                }
            )

        guide_streams = [item for item in guide_results if item["stream"]]
        guide_count = len(guide_results)
        summary = {
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "dataset": {
                "catalog_products": len(catalog),
                "guide_cases": len(guide_cases),
                "guide_stream_cases": sum(1 for c in guide_cases if c["stream"]),
                "guide_repeat_cases": sum(1 for c in guide_cases if c.get("repeat")),
                "copywriting_cases": len(copy_cases),
            },
            "service": {
                "market_base_url": args.market_base_url,
                "ai_base_url": args.ai_base_url,
                "model": demo_env.get("LLM_MODEL", "deepseek-chat"),
                "base_url": demo_env.get("LLM_BASE_URL"),
            },
            "guide": {
                "count": guide_count,
                "degraded_count": sum(1 for r in guide_results if r["degraded"]),
                "r_at_1": round(sum(1 for r in guide_results if r["r_at_1"]) / guide_count, 4),
                "r_at_3": round(sum(1 for r in guide_results if r["r_at_3"]) / guide_count, 4),
                "r_at_5": round(sum(1 for r in guide_results if r["r_at_5"]) / guide_count, 4),
                "latency_ms_mean": round(mean(r["latency_ms"] for r in guide_results), 1),
                "latency_ms_p95": p95([r["latency_ms"] for r in guide_results]),
                "ttft_ms_mean_stream": round(mean(r["ttft_ms"] for r in guide_streams), 1)
                if all(r["ttft_ms"] is not None for r in guide_streams) and guide_streams
                else None,
                "ttft_ms_p95_stream": p95([r["ttft_ms"] for r in guide_streams])
                if all(r["ttft_ms"] is not None for r in guide_streams) and guide_streams
                else None,
                "semantic": average_scores(guide_results, ["relevance", "grounding", "usefulness"]),
            },
            "repeat": {
                "count": len(repeat_checks),
                "same_top1_rate": round(sum(1 for r in repeat_checks if r["same_top1"]) / len(repeat_checks), 4)
                if repeat_checks
                else None,
                "product_jaccard_mean": round(mean(r["product_jaccard"] for r in repeat_checks), 3)
                if repeat_checks
                else None,
            },
            "copywriting": {
                "count": len(copy_results),
                "degraded_count": sum(1 for r in copy_results if r["degraded"]),
                "latency_ms_mean": round(mean(r["latency_ms"] for r in copy_results), 1),
                "semantic": average_scores(copy_results, ["title_score", "description_score", "price_score"]),
            },
            "judge": {
                "calls": judge.calls,
                "prompt_tokens": judge.prompt_tokens,
                "completion_tokens": judge.completion_tokens,
            },
            "elapsed_seconds": elapsed,
        }
        output = {
            "summary": summary,
            "guide": guide_results,
            "repeat": repeat_checks,
            "copywriting": copy_results,
        }
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    finally:
        if not args.keep_data:
            seed.cleanup()
        seed.close()
        judge.close()
        client.close()


if __name__ == "__main__":
    sys.exit(main())
