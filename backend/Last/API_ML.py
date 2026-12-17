from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from transformers import pipeline
import torch
import os
from openai import OpenAI
from dotenv import load_dotenv

# ▶ .env에서 API 키 로드
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    raise ValueError("❌ .env 파일에 OPENAI_API_KEY가 없습니다.")

# ▶ OpenAI 클라이언트 생성 (v1 방식)
client = OpenAI(api_key=OPENAI_API_KEY)

# ▶ FastAPI 앱 생성
app = FastAPI()

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ▶ 의도 분류기 로드
try:
    clf = pipeline(
        "text-classification",
        model="./trained_intent_model",  # 의도 분류기 모델
        tokenizer="./trained_intent_model",  # 의도 분류기 토크나이저
        top_k=1,
        device=0 if torch.cuda.is_available() else -1
    )
    print("✅ 의도 분류기 로드 완료!")
except Exception as e:
    print(f"❌ 분류기 로드 실패: {e}")
    clf = None

# ▶ 한글 라벨 매핑
label_map = {
    "LABEL_0": "감사",
    "LABEL_1": "슬픔",
    "LABEL_2": "인사",
    "LABEL_3": "작별",
    "LABEL_4": "칭찬"
}

# ▶ 요청/응답 데이터 모델 정의
class ChatRequest(BaseModel):
    user_input: str

class ChatResponse(BaseModel):
    response: str
    intent: str | None = None

# ✅ /chat API 엔드포인트
@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    try:
        print(f"👤 사용자 입력: {request.user_input}")

        # ✅ 최신 openai 패키지 방식 (1.0.0 이상)
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{
                "role": "system", "content": "당신은 친절하고 유쾌한 한국어 AI입니다."
            },
            {"role": "user", "content": request.user_input}],
            temperature=0.7,
        )

        ai_response = response.choices[0].message.content.strip()
        print(f"🤖 OpenAI 응답: {ai_response}")

        # ▶ 의도 분류
        intent_label = None
        if clf is not None:
            prediction = clf(ai_response)[0][0]["label"]
            intent_label = label_map.get(prediction, "알 수 없음")

        return {
            "response": ai_response,
            "intent": intent_label
        }

    except Exception as e:
        print(f"❌ 오류 발생: {e}")
        return {"response": "오류 발생: OpenAI API 응답 실패", "intent": None}
