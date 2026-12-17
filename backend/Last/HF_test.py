from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForCausalLM
import torch
import os

# FastAPI 앱 생성
app = FastAPI()

# CORS 설정 (React 등 외부 접근 허용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ 모델 경로 설정 (로컬 모델 폴더 기준)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
model_path = os.path.join(BASE_DIR, "models")  # EEVE 모델 폴더 위치

# ✅ 디바이스 설정
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# ✅ 모델 및 토크나이저 로드
print("🚀 EEVE 모델을 GPU에 로드 중입니다...")
tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
model = AutoModelForCausalLM.from_pretrained(
    model_path,
    torch_dtype=torch.float16,
    device_map="auto",
    local_files_only=True
)
print("✅ 모델 로드 완료!")

# ✅ 프롬프트 템플릿 (EEVE 사용 예시 기반)
PROMPT_TEMPLATE = (
    "A chat between a curious user and an artificial intelligence assistant. "
    "The assistant gives helpful, detailed, and polite answers to the user's questions.\n"
    "Human: {prompt}\nAssistant:\n"
)

# ✅ 요청/응답 스키마 정의
class ChatRequest(BaseModel):
    user_input: str

class ChatResponse(BaseModel):
    response: str

# ✅ 채팅 API 엔드포인트
@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    try:
        print(f"👤 사용자 입력: {request.user_input}")

        # 프롬프트 구성 및 토큰화
        prompt = PROMPT_TEMPLATE.format(prompt=request.user_input)
        inputs = tokenizer(prompt, return_tensors="pt").to(device)

        # 모델 응답 생성
        outputs = model.generate(
            **inputs,
            max_new_tokens=64,
            do_sample=True,
            temperature=0.7,
            top_k=50,
            top_p=0.95
        )

        # 결과 디코딩
        result = tokenizer.batch_decode(outputs, skip_special_tokens=True)[0]
        print(f"🤖 모델 응답: {result}")

        # 실제 답변 부분만 추출 (프롬프트 제거)
        assistant_index = result.find("Assistant:")
        final_response = result[assistant_index + len("Assistant:"):].strip() if assistant_index != -1 else result

        return {"response": final_response}

    except Exception as e:
        print(f"❌ 모델 오류: {e}")
        return {"response": "오류 발생: 모델 응답 생성 실패"}
