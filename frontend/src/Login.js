import React, { useState } from "react";
import "./login.css";

function Login({ onLoginSuccess }) {
  const [step, setStep] = useState("welcome");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [loginError, setLoginError] = useState(null);

  const handleFirstTimeClick = () => {
    setStep("newUserName");
  };

  const handleNewUserNameSubmit = () => {
    if (name.trim() === "") return;
    setStep("newUserPassword");
  };

  const handleExistingUserNameSubmit = () => {
    if (name.trim() === "") return;
    setStep("checkPassword");
  };

  const handlePasswordSubmit = async () => {
    setLoginError(null);

    if (name.trim() === "" || password.trim() === "") {
      setLoginError("❗ 이름과 비밀번호를 모두 입력해주세요.");
      return;
    }

    if (step === "newUserPassword") {
      // 신규 유저 회원가입 + 자동 로그인
      try {
        const res = await fetch("http://localhost:8000/register", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ username: name, password }),
        });

        if (!res.ok) {
          const err = await res.json();
          setLoginError(`❌ 회원가입 실패: ${err.detail}`);
          return;
        }

        // 자동 로그인
        const loginRes = await fetch("http://localhost:8000/verify", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ username: name, password }),
        });

        const data = await loginRes.json();
        if (data.success) {
          onLoginSuccess(data.username, data.user_id);
        } else {
          setLoginError("❌ 자동 로그인 실패");
        }
      } catch (err) {
        setLoginError("❌ 서버 오류 발생");
      }
      return;
    }

    // 기존 유저 로그인
    try {
      const res = await fetch("http://localhost:8000/verify", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: name, password }),
      });

      const data = await res.json();
      if (data.success) {
        onLoginSuccess(data.username, data.user_id);
      } else {
        setLoginError(
          data.reason === "wrong_password"
            ? "❌ 비밀번호가 틀렸어요."
            : "❌ 사용자 없음"
        );
      }
    } catch (err) {
      setLoginError("❌ 서버 오류 발생");
    }
  };

  const renderContent = () => {
    switch (step) {
      case "welcome":
        return (
          <>
            <p>안녕하세요!<br />반가워요!</p>
            <p>처음 오셨으면 저를 눌러주세요!</p>
            <button onClick={handleFirstTimeClick}>👋 처음이에요</button>
            <p>다시 오시나요?<br />이름을 알려주세요!</p>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="이름 입력"
            />
            <button onClick={handleExistingUserNameSubmit}>다음</button>
          </>
        );

      case "newUserName":
        return (
          <>
            <p>우리 처음 만나네요!<br />반가워요!!</p>
            <p>이름을 알려주시겠어요?</p>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="새 이름 입력"
            />
            <button onClick={handleNewUserNameSubmit}>다음</button>
          </>
        );

      case "newUserPassword":
        return (
          <>
            <p>{name}님 환영해요!</p>
            <p>비밀번호를 설정해주세요!</p>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="비밀번호 설정"
            />
            <button onClick={handlePasswordSubmit}>확인</button>
            {loginError && <p style={{ color: "red" }}>{loginError}</p>}
          </>
        );

      case "checkPassword":
        return (
          <>
            <p>{name}님 반가워요!</p>
            <p>비밀번호는요?</p>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="비밀번호 입력"
            />
            <button onClick={handlePasswordSubmit}>확인</button>
            {loginError && <p style={{ color: "red" }}>{loginError}</p>}
          </>
        );

      default:
        return <p>⚠️ 오류 발생</p>;
    }
  };

  return (
    <div className="login-wrapper">
      <div className="login-box">{renderContent()}</div>
    </div>
  );
}

export default Login;