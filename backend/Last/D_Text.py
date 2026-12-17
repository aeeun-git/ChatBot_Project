from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import openai
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from datetime import datetime
import shutil

# ✅ 환경 변수 로드
load_dotenv("env")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError("❌ OpenAI API 키가 설정되지 않았습니다.")

client = openai.OpenAI(api_key=OPENAI_API_KEY)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "rlaehdrjs0820")
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
MYSQL_DB = os.getenv("MYSQL_DB", "chat_db")

DATABASE_URL = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
engine = create_engine(DATABASE_URL, echo=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ChatSummary(Base):
    __tablename__ = "chat_summary"
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    summary = Column(Text, nullable=False)
    full_text_path = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

class ChatRequest(BaseModel):
    user_input: str

class ChatResponse(BaseModel):
    response: str

def save_chat_to_file(user_input: str, ai_response: str, log_path="chat_log_current.txt"):
    with open(log_path, "a", encoding="utf-8") as file:
        file.write(f"👤 사용자: {user_input}\n")
        file.write(f"🤖 AI: {ai_response}\n")
        file.write("=" * 40 + "\n")

def summarize_chat(content: str) -> str:
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "다음 대화를 짧고 핵심적으로 요약해줘."},
                {"role": "user", "content": content}
            ],
            temperature=0.5
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"❌ 요약 생성 오류: {e}")
        return "요약 생성 실패"

@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    try:
        log_path = "chat_log_current.txt"
        is_new_session = not os.path.exists(log_path) or os.stat(log_path).st_size == 0

        messages = [{"role": "system", "content": "귀엽고 깝찍한 캐릭터야~ 유쾌하게 대화해줘!"}]
        if not is_new_session: 
            with open(log_path, "r", encoding="utf-8") as file:
                previous_content = file.read()
            messages.append({"role": "user", "content": previous_content})
        messages.append({"role": "user", "content": request.user_input})

        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages,
            temperature=0.7
        )
        ai_response = response.choices[0].message.content

        save_chat_to_file(request.user_input, ai_response, log_path)

        if request.user_input.strip() in ["대화 끝", "종료", "bye", "끝"]:
            with open(log_path, "r", encoding="utf-8") as file:
                full_text = file.read()

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"chat_{timestamp}.txt"
            shutil.copy(log_path, backup_path)

            summary = summarize_chat(full_text)
            with SessionLocal() as db:
                db.add(ChatSummary(summary=summary, full_text_path=backup_path))
                db.commit()

            open(log_path, "w", encoding="utf-8").close()
            ai_response += f"\n\n💾 대화 요약이 저장되었고 로그가 `{backup_path}` 로 백업되었습니다."

        return {"response": ai_response}

    except Exception as e:
        print(f"❌ 에러 발생: {e}")
        return {"response": "오류 발생: 대화 처리 중 문제 발생"}

@app.get("/summaries")
def get_summaries():
    with SessionLocal() as db:
        summaries = db.query(ChatSummary).order_by(ChatSummary.created_at.desc()).all()
        return [
            {
                "id": s.id,
                "summary": s.summary,
                "log_file": s.full_text_path,
                "created_at": s.created_at.strftime("%Y-%m-%d %H:%M:%S")
            }
            for s in summaries
        ]

@app.get("/summary/{summary_id}")
def get_summary(summary_id: int):
    with SessionLocal() as db:
        summary = db.query(ChatSummary).filter(ChatSummary.id == summary_id).first()
        if not summary:
            raise HTTPException(status_code=404, detail="해당 요약이 존재하지 않습니다.")

        return {
            "id": summary.id,
            "summary": summary.summary,
            "log_file": summary.full_text_path,
            "created_at": summary.created_at.strftime("%Y-%m-%d %H:%M:%S")
        }

@app.get("/log/{filename}")
def get_log_content(filename: str):
    filepath = f"{filename}"
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="대화 로그 파일을 찾을 수 없습니다.")

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    return {"filename": filename, "content": content}
