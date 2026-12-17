from transformers import pipeline
import torch

class TEXT_Embed:
    def __init__(self):
        try:
            self.clf = pipeline(
                "text-classification",
                model="./trained_intent_model_extended",
                tokenizer="./trained_intent_model_extended",
                top_k=1,
                device=0 if torch.cuda.is_available() else -1
            )
            print("✅ 확장 의도 분류기 로드 완료!")
        except Exception as e:
            print(f"❌ 분류기 로드 실패: {e}")
            self.clf = None

        self.label_map = {
            "LABEL_0": "감사",
            "LABEL_1": "슬픔",
            "LABEL_2": "인사",
            "LABEL_3": "작별",
            "LABEL_4": "칭찬",
            "LABEL_5": "질문",
            "LABEL_6": "요청",
            "LABEL_7": "사과",
            "LABEL_8": "화남",
            "LABEL_9": "중립",
            "LABEL_10": "농담",
            "LABEL_11": "정보제공"
        }

    def classify_intent(self, text):
        if self.clf is None:
            return None
        try:
            result = self.clf(text)[0][0]
            label = result["label"]
            score = result["score"]

            if score < 0.6:
                return "알 수 없음"

            return self.label_map.get(label, "알 수 없음")
        except Exception as e:
            print(f"❌ 예측 실패: {e}")
            return "알 수 없음"
