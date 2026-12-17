from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import sessionmaker, declarative_base
from datetime import datetime
from passlib.hash import bcrypt
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(".env")

MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "root")
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
MYSQL_DB = os.getenv("MYSQL_DB", "chat_db")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

DATABASE_URL = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
Base = declarative_base()
client = OpenAI(api_key=OPENAI_API_KEY)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(30), nullable=False, unique=True)
    password = Column(String(100), nullable=False)

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    sequence = Column(Integer, primary_key=True, autoincrement=True)
    speaker = Column(String(10), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

class Summary(Base):
    __tablename__ = "summary"
    user_id = Column(Integer, ForeignKey('users.id'), primary_key=True)
    summary = Column(Text)
    msg_count = Column(Integer, default=0)

class Text_SQL:
    def __init__(self):
        self.engine = create_engine(DATABASE_URL, echo=True)
        self.SessionLocal = sessionmaker(bind=self.engine)
        Base.metadata.create_all(bind=self.engine)

    def save_message_and_manage_summary(self, speaker, content, user_id):
        with self.SessionLocal() as session:
            session.add(ChatMessage(speaker=speaker, content=content, user_id=user_id))
            session.commit()

            summary_entry = session.query(Summary).filter(Summary.user_id == user_id).first()
            if not summary_entry:
                summary_entry = Summary(user_id=user_id, summary="", msg_count=1)
                session.add(summary_entry)
            else:
                summary_entry.msg_count += 1

            if summary_entry.msg_count >= 6:
                recent_msgs = self.get_recent_messages_by_user(user_id, limit=50)
                new_summary = self.gpt_summary_func(recent_msgs)
                summary_entry.summary = new_summary
                summary_entry.msg_count = 0  # 리셋

            session.commit()

    def gpt_summary_func(self, messages):
        history_text = "\n".join(f"{msg['speaker']}: {msg['content']}" for msg in messages)
        try:
            response = client.chat.completions.create(
                model="o4-mini",
                messages=[
                    {"role": "system", "content": "다음 대화 내용을 핵심을 정확하게 기록해서 요약해줘."},
                    {"role": "user", "content": history_text}
                ],
                temperature=0.5,
                max_tokens=200
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"❌ GPT 요약 실패: {e}")
            return "요약 실패"

    def get_recent_messages_by_user(self, user_id: int, limit=50):
        with self.SessionLocal() as session:
            messages = (
                session.query(ChatMessage)
                .filter(ChatMessage.user_id == user_id)
                .order_by(ChatMessage.sequence.desc())
                .limit(limit)
                .all()
            )
            return [{"speaker": msg.speaker, "content": msg.content} for msg in reversed(messages)]

    def get_summary_by_user(self, user_id: int):
        with self.SessionLocal() as session:
            summary_entry = session.query(Summary).filter(Summary.user_id == user_id).first()
            return summary_entry.summary if summary_entry else ""

    def add_user(self, username: str, password: str):
        hashed_pw = bcrypt.hash(password)
        with self.SessionLocal() as session:
            try:
                new_user = User(username=username, password=hashed_pw)
                session.add(new_user)
                session.commit()
                session.add(Summary(user_id=new_user.id, summary="", msg_count=0))
                session.commit()
                return True
            except Exception as e:
                print("❌ 회원가입 오류:", e)
                session.rollback()
                return False

    def user_exists(self, username: str) -> bool:
        with self.SessionLocal() as session:
            return session.query(User).filter(User.username == username).first() is not None

    def get_user(self, username: str):
        with self.SessionLocal() as session:
            return session.query(User).filter(User.username == username).first()

    def verify_user(self, username: str, password: str) -> bool:
        user = self.get_user(username)
        if user and bcrypt.verify(password, user.password):
            return True
        return False