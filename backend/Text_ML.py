import pandas as pd
import matplotlib.pyplot as plt
from datasets import Dataset, DatasetDict
from transformers import (
    XLMRobertaTokenizer,
    XLMRobertaForSequenceClassification,
    Trainer,
    TrainingArguments,
    pipeline
)
from sklearn.model_selection import train_test_split
from transformers.trainer_callback import TrainerCallback
from sklearn.metrics import classification_report, confusion_matrix
import seaborn as sns
import torch

# ✅ 시각화 한글 폰트 설정
plt.rcParams['font.family'] = 'Malgun Gothic'

# ✅ 데이터 불러오기
df = pd.read_csv("intent_dataset_varied_1000.csv")

# ✅ 라벨 인코딩
label_list = sorted(df["label"].unique().tolist())
label_map = {label: i for i, label in enumerate(label_list)}
inv_label_map = {i: label for label, i in label_map.items()}
df["labels"] = df["label"].map(label_map)

# ✅ 훈련/검증 나누기
train_df, val_df = train_test_split(df, test_size=0.2, stratify=df["labels"], random_state=42)
ds = DatasetDict({
    "train": Dataset.from_pandas(train_df[["sentence", "labels"]]),
    "validation": Dataset.from_pandas(val_df[["sentence", "labels"]])
})

# ✅ 토크나이저 및 모델
tokenizer = XLMRobertaTokenizer.from_pretrained("xlm-roberta-base")
model = XLMRobertaForSequenceClassification.from_pretrained(
    "xlm-roberta-base",
    num_labels=len(label_list)
)

# ✅ 전처리 함수
def preprocess(example):
    return tokenizer(example["sentence"], truncation=True, padding="max_length", max_length=64)

ds = ds.map(preprocess, batched=True)

# ✅ 손실 기록용 콜백
train_losses = []
eval_losses = []

class LossCallback(TrainerCallback):
    def on_log(self, args, state, control, logs=None, **kwargs):
        if "loss" in logs:
            train_losses.append(logs["loss"])
        if "eval_loss" in logs:
            eval_losses.append(logs["eval_loss"])

# ✅ 학습 설정 (GPU 자동 적용)
training_args = TrainingArguments(
    output_dir="./trained_intent_model_extended",
    per_device_train_batch_size=16,
    per_device_eval_batch_size=16,
    num_train_epochs=10,
    learning_rate=2e-5,
    logging_steps=50,
    save_strategy="epoch",
    evaluation_strategy="epoch",
    load_best_model_at_end=True,
    metric_for_best_model="eval_loss",
    fp16=torch.cuda.is_available()  # GPU 사용 시 mixed precision 적용
)

# ✅ Trainer 생성
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=ds["train"],
    eval_dataset=ds["validation"],
    callbacks=[LossCallback()],
)

# ✅ 학습 실행
trainer.train()

# ✅ 모델 저장
model.save_pretrained("./trained_intent_model_extended")
tokenizer.save_pretrained("./trained_intent_model_extended")

# ✅ 손실 시각화
plt.plot(train_losses, label="Train Loss")
plt.plot(eval_losses, label="Validation Loss")
plt.xlabel("Logging Steps")
plt.ylabel("Loss")
plt.legend()
plt.title("Training & Validation Loss (확장 데이터셋)")
plt.grid()
plt.tight_layout()
plt.savefig("training_loss_plot_extended.png")

# ✅ 성능 평가
clf = pipeline("text-classification", model="./trained_intent_model_extended", tokenizer="./trained_intent_model_extended", top_k=1, device=0 if torch.cuda.is_available() else -1)

val_texts = val_df["sentence"].tolist()
true_labels = val_df["labels"].tolist()
pred_labels = []

for text in val_texts:
    pred = clf(text)[0][0]
    label_str = pred["label"]
    score = pred["score"]

    if score < 0.6:
        pred_labels.append(-1)
    else:
        label_num = int(label_str.split("_")[-1])
        pred_labels.append(label_num)

# ✅ 평가 결과 출력
filtered_true = [l for l, p in zip(true_labels, pred_labels) if p != -1]
filtered_pred = [p for p in pred_labels if p != -1]

print("\n📊 Classification Report:")
print(classification_report(filtered_true, filtered_pred, target_names=label_list))

# ✅ 혼동 행렬 저장
cm = confusion_matrix(filtered_true, filtered_pred)
plt.figure(figsize=(10, 8))
sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", xticklabels=label_list, yticklabels=label_list)
plt.xlabel("Predicted")
plt.ylabel("Actual")
plt.title("Confusion Matrix (Confidence ≥ 0.6)")
plt.tight_layout()
plt.savefig("confusion_matrix_extended.png")
