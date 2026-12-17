from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from gpt4all import GPT4All
from transformers import pipeline
import torch

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# GPT4All 모델 로드
MODEL_PATH = "D:/chatbot_API/backend/ggml-model-Q5_K_M.gguf"
try:
    model = GPT4All(model_name=MODEL_PATH, device="gpu", n_threads=8)
    print("✅ GPT4All 모델 로드 완료!")
except Exception as e:
    print(f"❌ GPT4All 로드 실패: {e}")
    model = None

# 의도 분류기 로드
try:
    clf = pipeline(
        "text-classification",
        model="./trained_intent_model",
        tokenizer="./trained_intent_model",
        top_k=1,
        device=0 if torch.cuda.is_available() else -1
    )
    print("✅ 의도 분류기 로드 완료!")
except Exception as e:
    print(f"❌ 분류기 로드 실패: {e}")
    clf = None

# ✅ 한글 라벨 매핑
label_map = {
    "LABEL_0": "감사",
    "LABEL_1": "슬픔",
    "LABEL_2": "인사",
    "LABEL_3": "작별",
    "LABEL_4": "칭찬"
}

# 요청/응답 데이터
class ChatRequest(BaseModel):
    user_input: str

class ChatResponse(BaseModel):
    response: str
    intent: str | None = None

# ✅ /chat API
@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    if model is None:
        return {"response": "모델이 로드되지 않았습니다.", "intent": None}

    try:
        print(f"👤 사용자 입력: {request.user_input}")

        with model.chat_session() as session:
            ai_response = session.generate(request.user_input)

        print(f"🤖 모델 응답: {ai_response}")

        # 의도 분류
        intent_label = None
        if clf is not None:
            prediction = clf(ai_response)[0][0]["label"]  # ex) LABEL_2
            intent_label = label_map.get(prediction, "알 수 없음")

        return {
            "response": ai_response,
            "intent": intent_label
        }

    except Exception as e:
        print(f"❌ 오류: {e}")
        return {"response": "모델 응답 생성 실패", "intent": None}
