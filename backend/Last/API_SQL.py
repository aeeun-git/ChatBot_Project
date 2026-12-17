from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from transformers import pipeline
import torch
import os
from openai import OpenAI
from dotenv import load_dotenv
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import sessionmaker, declarative_base
from datetime import datetime

# ▶ 환경변수 로드
load_dotenv()

# ▶ OpenAI 설정
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError("❌ OpenAI API 키가 없습니다.")
client = OpenAI(api_key=OPENAI_API_KEY)

# ▶ MySQL 설정
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "password")
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
MYSQL_DB = os.getenv("MYSQL_DB", "chat_db")

DATABASE_URL = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
engine = create_engine(DATABASE_URL, echo=True)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

# ▶ 메시지 테이블 정의
class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    speaker = Column(String(10), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

# ▶ FastAPI 앱 생성
app = FastAPI()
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
        model="./trained_intent_model",
        tokenizer="./trained_intent_model",
        top_k=1,
        device=0 if torch.cuda.is_available() else -1
    )
    print("✅ 의도 분류기 로드 완료!")
except Exception as e:
    print(f"❌ 분류기 로드 실패: {e}")
    clf = None

# ▶ 라벨 맵
label_map = {
    "LABEL_0": "감사",
    "LABEL_1": "슬픔",
    "LABEL_2": "인사",
    "LABEL_3": "작별",
    "LABEL_4": "칭찬"
}

# ▶ 요청/응답 모델
class ChatRequest(BaseModel):
    user_input: str

class ChatResponse(BaseModel):
    response: str
    intent: str | None = None

# ▶ 파일로 로그 저장
def save_chat_to_file(user_input: str, ai_response: str):
    with open("chat_log.txt", "a", encoding="utf-8") as f:
        f.write(f"👤 사용자: {user_input}\n")
        f.write(f"🤖 AI: {ai_response}\n")
        f.write("=" * 40 + "\n")

# ▶ /chat 엔드포인트
@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    try:
        print(f"👤 사용자 입력: {request.user_input}")

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "너는 나의 친구야. 반말로 유쾌하게 대답해줘"},
                {"role": "user", "content": request.user_input}
            ],
            temperature=0.7,
        )
        ai_response = response.choices[0].message.content.strip()
        print(f"🤖 OpenAI 응답: {ai_response}")

        # ▶ 의도 분류
        intent_label = None
        if clf is not None:
            prediction = clf(ai_response)[0][0]["label"]
            intent_label = label_map.get(prediction, "알 수 없음")

        # ▶ 로그 저장 (파일 + DB)
        save_chat_to_file(request.user_input, ai_response)

        with SessionLocal() as db:
            db.add(ChatMessage(speaker="user", content=request.user_input))
            db.add(ChatMessage(speaker="assistant", content=ai_response))
            db.commit()

        return {
            "response": ai_response,
            "intent": intent_label
        }

    except Exception as e:
        print(f"❌ 오류 발생: {e}")
        return {"response": "오류 발생: OpenAI API 응답 실패", "intent": None}

# ▶ /history 엔드포인트
@app.get("/history")
def get_chat_history():
    try:
        with SessionLocal() as db:
            messages = db.query(ChatMessage).order_by(ChatMessage.created_at.asc()).all()
            return [
                {
                    "speaker": msg.speaker,
                    "content": msg.content,
                    "created_at": msg.created_at.strftime("%Y-%m-%d %H:%M:%S")
                }
                for msg in messages
            ]
    except Exception as e:
        print(f"❌ 히스토리 로딩 실패: {e}")
        raise HTTPException(status_code=500, detail="대화 기록을 불러오는 중 오류 발생")
