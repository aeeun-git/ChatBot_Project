from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv
import os

from text_sql import Text_SQL
from text_embed import TEXT_Embed

# 환경 설정
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError("❌ OpenAI API 키가 없습니다.")
client = OpenAI(api_key=OPENAI_API_KEY)

# 클래스 인스턴스
db = Text_SQL()
embedder = TEXT_Embed()

# FastAPI 초기화
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 요청/응답 모델
class ChatRequest(BaseModel):
    user_input: str

class ChatResponse(BaseModel):
    response: str
    intent: str | None = None

# 텍스트 파일 저장
def save_chat_to_file(user_input: str, ai_response: str):
    with open("chat_log.txt", "a", encoding="utf-8") as f:
        f.write(f"👤 사용자: {user_input}\n")
        f.write(f"🤖 AI: {ai_response}\n")
        f.write("=" * 40 + "\n")

# /chat 엔드포인트
@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    try:
        messages = [
            {"role": "system", "content": "너는 나의 친구야. 반말로 유쾌하게 대답해줘"},
            {"role": "user", "content": request.user_input}
        ]

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages,
            temperature=0.7,
        )
        ai_response = response.choices[0].message.content.strip()
        intent = embedder.classify_intent(ai_response)

        # 저장 (파일 + DB)
        save_chat_to_file(request.user_input, ai_response)
        db.save_message("user", request.user_input)
        db.save_message("assistant", ai_response)

        return {"response": ai_response, "intent": intent}
    except Exception as e:
        print(f"❌ 오류 발생: {e}")
        return {"response": "서버 오류 발생", "intent": None}

# /history 엔드포인트
@app.get("/history")
def get_chat_history():
    try:
        return db.get_all_messages()
    except Exception as e:
        print(f"❌ 히스토리 조회 실패: {e}")
        raise HTTPException(status_code=500, detail="대화 기록 조회 오류")
