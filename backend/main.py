from fastapi import FastAPI, HTTPException, Path
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv
from google.cloud import language_v2
import os

from text_sql import Text_SQL
from text_embed import TEXT_Embed

# 🔐 환경 설정
load_dotenv(".env")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError("❌ OpenAI API 키가 없습니다.")
client = OpenAI(api_key=OPENAI_API_KEY)

# Google NLP 환경 설정 (서비스 계정 경로 설정)


# 📦 클래스 인스턴스
db = Text_SQL()
embedder = TEXT_Embed()

# 🚀 FastAPI 초기화
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 📌 요청/응답 모델 정의
class ChatRequest(BaseModel):
    user_input: str
    system_prompt: str
    user_id: int

class ChatResponse(BaseModel):
    response: str
    intent: str | None = None
    sentiment: dict | None = None

# ✨ 감정 분석 함수
def analyze_sentiment(text: str) -> dict:
    try:
        client_nlp = language_v2.LanguageServiceClient()
        document = {
            "content": text,
            "type_": language_v2.Document.Type.PLAIN_TEXT,
        }
        response = client_nlp.analyze_sentiment(
            request={"document": document, "encoding_type": language_v2.EncodingType.UTF8}
        )
        return {
            "document_score": response.document_sentiment.score,
            "document_magnitude": response.document_sentiment.magnitude,
            "language": response.language_code,
            "sentences": [
                {
                    "text": s.text.content,
                    "score": s.sentiment.score,
                    "magnitude": s.sentiment.magnitude
                }
                for s in response.sentences
            ]
        }
    except Exception as e:
        print(f"⚠️ 감정 분석 실패: {e}")
        return None

# 💬 /chat 엔드포인트
@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    try:
        # 요약 및 이전 대화 가져오기
        summary = db.get_summary_by_user(request.user_id)
        recent_history = db.get_recent_messages_by_user(request.user_id, limit=10)
        formatted_history = "\n".join(f"{msg['speaker']}: {msg['content']}" for msg in recent_history)

        # 감정 분석 수행
        sentiment_result = analyze_sentiment(request.user_input)

        # GPT 메시지 구성
        messages = [
            {"role": "system", "content": request.system_prompt},
            {"role": "user",
             "content": f"이전 대화 요약: {summary}\n최근 대화:\n{formatted_history}\n\n이번 질문: {request.user_input}"}
        ]

        # GPT 응답 생성
        response = client.chat.completions.create(
            model="gpt-4.1-nano",
            messages=messages,
            temperature=1,
        )
        ai_response = response.choices[0].message.content.strip()
        intent = embedder.classify_intent(ai_response)

        # DB 저장 및 요약 관리
        db.save_message_and_manage_summary("user", request.user_input, request.user_id)
        db.save_message_and_manage_summary("assistant", ai_response, request.user_id)

        return {"response": ai_response, "intent": intent, "sentiment": sentiment_result}

    except Exception as e:
        print(f"❌ 오류 발생: {e}")
        return {"response": "서버 오류 발생", "intent": None, "sentiment": None}

# 📚 /history 엔드포인트
@app.get("/history/{user_id}")
def get_chat_history(user_id: int = Path(...)):
    try:
        messages = db.get_recent_messages_by_user(user_id)
        return {"messages": messages}
    except Exception as e:
        print(f"❌ 히스토리 조회 실패: {e}")
        raise HTTPException(status_code=500, detail="대화 기록 조회 오류")

# 🔐 로그인 및 회원가입 모델
class VerifyRequest(BaseModel):
    username: str
    password: str

@app.post("/verify")
def verify_user(data: VerifyRequest):
    user = db.get_user(data.username)
    if not user:
        return {"success": False, "reason": "not_found"}
    if db.verify_user(data.username, data.password):
        return {"success": True, "username": user.username, "user_id": user.id}
    return {"success": False, "reason": "wrong_password"}

class RegisterRequest(BaseModel):
    username: str
    password: str

@app.post("/register")
def register_user(request: RegisterRequest):
    try:
        exists = db.user_exists(request.username)
        if exists:
            raise HTTPException(status_code=400, detail="이미 존재하는 사용자입니다.")
        success = db.add_user(request.username, request.password)
        if success:
            return {"message": f"{request.username}님, 가입을 환영합니다!"}
        else:
            raise HTTPException(status_code=500, detail="가입 실패. 서버 에러.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
