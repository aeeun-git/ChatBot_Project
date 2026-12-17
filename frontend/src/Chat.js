import React, { useState, useEffect, useRef } from "react";
import "./message.css";

function Chat({ user, userId, systemPrompt, viewerPage }) {
  const [userInput, setUserInput] = useState("");
  const [chatHistory, setChatHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const chatBoxRef = useRef(null);
  const [currentIntent, setCurrentIntent] = useState(null);

  useEffect(() => {
    fetch(`http://localhost:8000/history/${userId}`)
      .then((res) => res.json())
      .then((data) => {
        const formatted = data.messages.map((msg) => ({
          role: msg.speaker === "user" ? "user" : "bot",
          text: msg.content,
        }));
        setChatHistory(formatted);
      })
      .catch((err) => console.error("📛 이전 대화 불러오기 실패:", err));
  }, [userId]);

  useEffect(() => {
    if (chatBoxRef.current) {
      chatBoxRef.current.scrollTop = chatBoxRef.current.scrollHeight;
    }
  }, [chatHistory]);

  useEffect(() => {
    if (currentIntent === "인사" || currentIntent === "작별") {
      const iframe = document.getElementById("modelIframe");
      if (iframe && iframe.contentWindow) {
        iframe.contentWindow.postMessage(currentIntent, "*");
      }
    }
  }, [currentIntent]);

  const handleSend = async () => {
    if (!userInput.trim() || loading) return;
    setLoading(true);

    try {
      const res = await fetch("http://localhost:8000/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          user_input: userInput,
          system_prompt: systemPrompt,
          user_id: userId,
        }),
      });

      const data = await res.json();
      setCurrentIntent(data.intent);

      setChatHistory((prev) => [
        ...prev,
        { role: "user", text: userInput },
        {
          role: "bot",
          text: data.response,
          intent: data.intent || null,
          sentiment: data.sentiment || null,
        },
      ]);

      setUserInput("");
    } catch (error) {
      console.error("❌ 서버 연결 실패:", error);
      setChatHistory((prev) => [
        ...prev,
        {
          role: "bot",
          text: "서버와 연결할 수 없습니다.",
          isError: true,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter") handleSend();
  };

  const renderSentiment = (sentiment) => {
    if (!sentiment || sentiment.document_score === undefined) return null;
    const score = sentiment.document_score;
    const label =
      score > 0.25 ? "긍정" : score < -0.25 ? "부정" : "중립";
    return (
      <p style={styles.actionText}>
        💡 감정 점수: {score.toFixed(2)} ({label})
      </p>
    );
  };

  return (
    <div style={styles.wrapper}>
      <div style={styles.viewer}>
        <iframe
          id="modelIframe"
          src={`/${viewerPage}`}
          title="3D 캐릭터 뷰어"
          width="100%"
          height="100%"
          style={{ border: "none" }}
        ></iframe>
      </div>

      <div style={styles.chatArea}>
        <div style={styles.header}>
          <span>LivelyAIChatbot - {user}님</span>
          <button
            style={styles.exitButton}
            onClick={() => window.location.reload()}
          >
            종료
          </button>
        </div>

        <div style={styles.chatBox} ref={chatBoxRef}>
          {chatHistory.length === 0 ? (
            <p style={styles.placeholder}>대화를 시작하세요!</p>
          ) : (
            chatHistory.map((msg, i) => (
              <div
                key={i}
                className={
                  msg.isError
                    ? "errorMessage"
                    : msg.role === "user"
                    ? "userMessage"
                    : "botMessage"
                }
              >
                {msg.text}
                {msg.role === "bot" && msg.intent && (
                  <div style={{ marginTop: "8px" }}>
                    <p style={styles.actionText}>
                      📌 의도 분류: {msg.intent}
                    </p>
                  </div>
                )}
                {msg.role === "bot" && msg.sentiment && (
                  <div style={{ marginTop: "4px" }}>
                    {renderSentiment(msg.sentiment)}
                  </div>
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
            onKeyDown={handleKeyDown}
          />
          <button
            onClick={handleSend}
            disabled={loading}
            style={styles.button}
          >
            {loading ? "생각 중..." : "➤"}
          </button>
        </div>
      </div>
    </div>
  );
}

const styles = {
  wrapper: {
    display: "flex",
    height: "100vh",
    fontFamily: "Arial, sans-serif",
  },
  viewer: {
    width: "50%",
    height: "100%",
    backgroundColor: "#f0f0f0",
  },
  chatArea: {
    width: "50%",
    display: "flex",
    flexDirection: "column",
    justifyContent: "flex-end",
    backgroundColor: "#f5f5f5",
    padding: "20px",
  },
  header: {
    fontSize: "20px",
    fontWeight: "bold",
    marginBottom: "10px",
    color: "#FF6666",
  },
  chatBox: {
    flex: 1,
    overflowY: "auto",
    padding: "10px",
    backgroundColor: "#fff",
    borderRadius: "10px",
  },
  placeholder: {
    color: "#999",
    textAlign: "center",
    marginTop: "40%",
  },
  actionText: {
    fontSize: "12px",
    color: "#555",
    marginTop: "5px",
  },
  inputContainer: {
    display: "flex",
    marginTop: "10px",
  },
  input: {
    flex: 1,
    padding: "10px",
    borderRadius: "20px",
    border: "1px solid #ccc",
  },
  button: {
    padding: "10px 15px",
    marginLeft: "10px",
    borderRadius: "20px",
    border: "none",
    backgroundColor: "#FF6666",
    color: "white",
    cursor: "pointer",
  },
  exitButton: {
    marginLeft: "auto",
    padding: "6px 12px",
    fontSize: "14px",
    backgroundColor: "gray",
    color: "white",
    border: "none",
    borderRadius: "10px",
    cursor: "pointer",
  },
};

export default Chat;
