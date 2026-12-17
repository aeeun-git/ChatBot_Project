import React, { useState } from "react";

function App() {
  const [userInput, setUserInput] = useState("");
  const [chatHistory, setChatHistory] = useState([]); // 채팅 기록 저장
  const [loading, setLoading] = useState(false); // 로딩 상태

  // ✅ 3D 챗봇의 동작 변경 함수
  const handleActionChange = (action) => {
    console.log(`🎭 감정 분석 결과: ${action}`);
    // 여기서 3D 챗봇의 동작을 업데이트하는 코드를 추가하면 돼!
    // 예시) "기쁨" -> 웃는 표정, "슬픔" -> 슬픈 표정
  };

  const handleSend = async () => {
    if (!userInput.trim()) return; // 빈 입력 방지
    setLoading(true);

    try {
      const res = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ user_input: userInput }),
      });

      const data = await res.json();

      // ✅ 감정(action) 값이 있다면 처리
      handleActionChange(data.action);

      // 새로운 채팅 기록 추가
      setChatHistory([
        ...chatHistory,
        { role: "user", text: userInput },
        { role: "bot", text: data.response, action: data.action },
      ]);
      setUserInput(""); // 입력창 초기화
    } catch (error) {
      console.error("❌ 서버 연결 실패:", error);
      setChatHistory([
        ...chatHistory,
        { role: "bot", text: "서버와 연결할 수 없습니다.", action: "오류" },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={styles.container}>
      <h1 style={styles.title}>🧠 로컬 LLM 챗봇</h1>

      <div style={styles.chatBox}>
        {chatHistory.length === 0 ? (
          <p style={styles.placeholder}>대화를 시작하세요!</p>
        ) : (
          chatHistory.map((msg, index) => (
            <div
              key={index}
              style={msg.role === "user" ? styles.userMessage : styles.botMessage}
            >
              <strong>
                {msg.role === "user" ? "👤 사용자" : "🤖 챗봇"}:
              </strong>{" "}
              {msg.text}
              {msg.action && msg.role === "bot" && (
                <p style={styles.actionText}>🎭 감정: {msg.action}</p>
              )}
            </div>
          ))
        )}
      </div>

      <div style={styles.inputContainer}>
        <input
          type="text"
          value={userInput}
          onChange={(e) => setUserInput(e.target.value)}
          placeholder="메시지를 입력하세요..."
          style={styles.input}
        />
        <button onClick={handleSend} disabled={loading} style={styles.button}>
          {loading ? "생각 중..." : "전송"}
        </button>
      </div>
    </div>
  );
}

// 스타일 정의
const styles = {
  container: {
    display: "flex",
    flexDirection: "column",
    alignItems: "center", // 중앙 정렬
    justifyContent: "center",
    height: "100vh",
    backgroundColor: "#f5f5f5",
    fontFamily: "Arial, sans-serif",
  },
  title: {
    fontSize: "24px",
    marginBottom: "20px",
  },
  chatBox: {
    width: "400px",
    height: "400px",
    overflowY: "auto",
    border: "1px solid #ccc",
    backgroundColor: "#fff",
    borderRadius: "10px",
    padding: "10px",
    marginBottom: "20px",
  },
  placeholder: {
    textAlign: "center",
    color: "#999",
  },
  userMessage: {
    textAlign: "right",
    backgroundColor: "#d1e7fd",
    padding: "8px",
    borderRadius: "10px",
    margin: "5px 0",
  },
  botMessage: {
    textAlign: "left",
    backgroundColor: "#e2e2e2",
    padding: "8px",
    borderRadius: "10px",
    margin: "5px 0",
  },
  actionText: {
    fontSize: "12px",
    color: "#555",
    marginTop: "5px",
  },
  inputContainer: {
    display: "flex",
    justifyContent: "center",
    gap: "10px",
  },
  input: {
    width: "300px",
    padding: "10px",
    borderRadius: "5px",
    border: "1px solid #ccc",
  },
  button: {
    padding: "10px 15px",
    borderRadius: "5px",
    border: "none",
    backgroundColor: "#007bff",
    color: "white",
    cursor: "pointer",
  },
};

export default App;
