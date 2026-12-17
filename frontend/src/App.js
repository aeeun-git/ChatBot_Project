import React, { useState } from "react";
import Login from "./Login";
import Chat from "./Chat";
import PersonaSelect from "./PersonaSelect";

function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [userName, setUserName] = useState("");
  const [userId, setUserId] = useState(null);
  const [systemPrompt, setSystemPrompt] = useState("");
  const [viewerPage, setViewerPage] = useState("viewer1.html");

  if (!isLoggedIn) {
    return (
      <Login
        onLoginSuccess={(name, id) => {
          setUserName(name);
          setUserId(id);
          setIsLoggedIn(true);
        }}
      />
    );
  }

  if (!systemPrompt) {
    return (
      <PersonaSelect
        onSelect={(prompt, viewer) => {
          setSystemPrompt(prompt);
          setViewerPage(viewer);
        }}
      />
    );
  }

  return (
    <Chat
      user={userName}
      userId={userId}
      systemPrompt={systemPrompt}
      viewerPage={viewerPage}
    />
  );
}

export default App;
