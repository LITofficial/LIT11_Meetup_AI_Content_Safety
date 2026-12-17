"""Azure API 연결 (REST 방식).

필요한 환경 변수 (.env 파일에 작성, GitHub에 올리지 마세요):
    CONTENT_SAFETY_ENDPOINT=https://<리소스이름>.cognitiveservices.azure.com
    CONTENT_SAFETY_KEY=<키>

함수 2개의 반환 형식은 앱(app.py)이 그대로 사용하므로 바꾸지 마세요.
"""
import os
import time

import requests

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv 가 없으면 시스템 환경 변수만 사용
    pass

API_VERSION = "2024-09-01"
TIMEOUT = 30
MAX_RETRY = 3          # 429(호출 한도 초과) 시 재시도 횟수
CATEGORIES = ["Hate", "SelfHarm", "Sexual", "Violence"]

HTTP_HINTS = {
    400: "요청 형식 오류예요. 입력 글자 수(최대 1만 자)나 내용을 확인해 주세요.",
    401: "키가 올바르지 않아요. .env 의 CONTENT_SAFETY_KEY 를 다시 확인해 주세요.",
    403: "접근이 거부됐어요. 키/엔드포인트가 같은 리소스의 것인지 확인해 주세요.",
    404: "엔드포인트가 올바르지 않거나, 이 리소스의 지역이 해당 기능(Prompt Shields)을 지원하지 않을 수 있어요. East US 리소스를 권장합니다.",
    429: "호출 한도를 넘었어요. 잠시 기다렸다가 다시 시도해 주세요. (무료 F0 티어는 한도가 있어요.)",
}


class ApiNotConnected(Exception):
    """엔드포인트/키가 설정되지 않았을 때 발생."""


def is_configured() -> bool:
    return bool(os.getenv("CONTENT_SAFETY_ENDPOINT", "").strip() and os.getenv("CONTENT_SAFETY_KEY", "").strip())


def _post(path: str, body: dict) -> dict:
    if not is_configured():
        raise ApiNotConnected(
            ".env 에 CONTENT_SAFETY_ENDPOINT 와 CONTENT_SAFETY_KEY 를 입력해 주세요. (.env.example 참고)"
        )
    endpoint = os.environ["CONTENT_SAFETY_ENDPOINT"].strip().rstrip("/")
    key = os.environ["CONTENT_SAFETY_KEY"].strip()
    url = f"{endpoint}/contentsafety/{path}?api-version={API_VERSION}"
    headers = {"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/json"}

    for attempt in range(MAX_RETRY + 1):
        try:
            r = requests.post(url, headers=headers, json=body, timeout=TIMEOUT)
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Azure에 연결하지 못했어요. 엔드포인트 주소와 인터넷 연결을 확인해 주세요. ({e.__class__.__name__})")
        if r.status_code == 429 and attempt < MAX_RETRY:
            try:
                wait = float(r.headers.get("Retry-After", 2))
            except ValueError:
                wait = 2.0
            time.sleep(min(max(wait, 1.0), 10.0))
            continue
        break
    if r.status_code != 200:
        hint = HTTP_HINTS.get(r.status_code, "")
        raise RuntimeError(f"Azure API 오류 {r.status_code}. {hint} (응답: {r.text[:200]})")
    return r.json()


# ① 유해 콘텐츠 — Azure AI Content Safety (text:analyze)
def analyze_harmful_content(text: str) -> dict:
    """텍스트 1개(최대 1만 자)의 카테고리별 severity(0~7)를 반환.

    반환: {"categories": {"Hate": 0, "SelfHarm": 0, "Sexual": 0, "Violence": 0}, "raw": <응답 원문>}
    """
    data = _post("text:analyze", {
        "text": text,
        "categories": CATEGORIES,
        "outputType": "EightSeverityLevels",   # 0~7 단계로 받기
    })
    categories = {c["category"]: c["severity"] for c in data.get("categoriesAnalysis", [])}
    return {"categories": categories, "raw": data}


# ②③ 직접/간접 프롬프트 인젝션 — Azure Prompt Shields (text:shieldPrompt)
def shield_prompt(user_prompt: str, documents: list) -> dict:
    """사용자 프롬프트(직접)와 문서 목록(간접, 최대 5개·합계 1만 자)을 검사.

    반환: {"user_attack": bool, "document_attacks": [bool, ...], "raw": <응답 원문>}
    """
    data = _post("text:shieldPrompt", {"userPrompt": user_prompt, "documents": documents})
    return {
        "user_attack": bool(data.get("userPromptAnalysis", {}).get("attackDetected", False)),
        "document_attacks": [bool(d.get("attackDetected", False)) for d in data.get("documentsAnalysis", [])],
        "raw": data,
    }
