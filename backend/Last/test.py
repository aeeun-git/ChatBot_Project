from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import openai
import os
from dotenv import load_dotenv
from gpt4all import GPT4All

# .env 파일 로드
load_dotenv()

# OpenAI API 키 설정
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    raise RuntimeError("❌ OpenAI API 키가 설정되지 않았습니다. .env 파일을 확인하세요.")

# OpenAI 클라이언트 초기화
client = openai.OpenAI(api_key=OPENAI_API_KEY)

# 로컬 LLM 모델 로드
MODEL_PATH = "F:/Chat_bot/backend/ggml-model-Q5_K_M.gguf"

print("🚀 모델을 로드 중입니다...")
try:
    local_model = GPT4All(model_name=MODEL_PATH, device="cpu")  # CPU 모드 강제 실행
    print("✅ 로컬 모델 로드 완료!")
except Exception as e:
    print(f"❌ 로컬 모델 로드 실패: {e}")
    local_model = None  # 모델 로드 실패 시 예외 처리

# FastAPI 앱 생성
app = FastAPI()

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ **대화 기록 저장 (전역 변수)**
chat_history = []

# 요청 데이터 모델
class ChatRequest(BaseModel):
    user_input: str

# 응답 데이터 모델
class ChatResponse(BaseModel):
    response: str
    action: str  # 감정 분석 결과

# OpenAI API와 로컬 LLM을 연동하는 엔드포인트
@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    if not OPENAI_API_KEY:
        raise HTTPException(status_code=500, detail="OpenAI API 키가 설정되지 않았습니다.")

    try:
        print(f"👤 사용자 입력: {request.user_input}")

        # ✅ **이전 대화 기록을 포함하여 메시지 구성**
        messages = [{"role": "system", "content": "귀엽고 깝찍한 캐릭터야, 유쾌하고 재미있게 대화해줘"}]
        messages.extend(chat_history)  # 이전 대화 기록 추가
        messages.append({"role": "user", "content": request.user_input})  # 새로운 입력 추가

        # OpenAI API 호출 (최신 방식)
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages,
            temperature=0.7
        )

        ai_response = response.choices[0].message.content
        print(f"🤖 OpenAI 응답: {ai_response}")

        # ✅ **로컬 LLM을 사용하여 감정 분석**
        action = "알 수 없음"
        if local_model:
            try:
                with local_model.chat_session() as session:
                    action = session.generate(f"다음 문장의 감정을 분석해줘: {ai_response}")
                    print(f"🎭 감정 분석 결과: {action}")
            except Exception as e:
                print(f"❌ 로컬 모델 오류: {e}")

        # ✅ **대화 기록 저장**
        chat_history.append({"role": "user", "content": request.user_input})
        chat_history.append({"role": "assistant", "content": ai_response})

        return {"response": ai_response, "action": action}

    except Exception as e:
        print(f"❌ OpenAI API 호출 오류: {e}")
        return {"response": "오류 발생: OpenAI API를 사용할 수 없습니다.", "action": "오류"}

