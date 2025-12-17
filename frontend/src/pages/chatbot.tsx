import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "@/styles/style.css";

const WS_HOST = "localhost";
const WS_PORT = 8765;

const DEV_TOKEN_STORAGE_KEY = "dev_ws_token";
const DEV_TOKEN_OVERRIDE: string | null = null;

function getDevToken(): string {
  if (DEV_TOKEN_OVERRIDE) return DEV_TOKEN_OVERRIDE;

  let token = localStorage.getItem(DEV_TOKEN_STORAGE_KEY);
  if (!token) {
    token = crypto.randomUUID();
    localStorage.setItem(DEV_TOKEN_STORAGE_KEY, token);
  }
  return token;
}

function App() {
  const [messages, setMessages] = useState<string[]>([]);
  const [input, setInput] = useState("");
  const [connected, setConnected] = useState(false);

  const socketRef = useRef<WebSocket | null>(null);
  const chatRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = chatRef.current;
    if (!el) return;

    // One scroll per render, no animation restarts
    el.scrollTop = el.scrollHeight;
  }, [messages]);

  /* =========================
     WebSocket lifecycle
     ========================= */
  useEffect(() => {
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    const token = getDevToken();

    const wsUrl = `${protocol}://${WS_HOST}:${WS_PORT}/?token=${encodeURIComponent(
      token
    )}`;

    const socket = new WebSocket(wsUrl);
    socketRef.current = socket;

    socket.onopen = () => {
      setConnected(true);
      setMessages((prev) => [...prev, `Connected (${wsUrl})`]);
    };

    socket.onmessage = (event) => {
      try {
        const parsed = JSON.parse(event.data);
        setMessages((prev) => [
          ...prev,
          parsed?.reply ? `Bot: ${parsed.reply}` : `Server: ${event.data}`,
        ]);
      } catch {
        setMessages((prev) => [...prev, `Server: ${event.data}`]);
      }
    };

    socket.onclose = () => {
      setConnected(false);
      setMessages((prev) => [...prev, "....Disconnected"]);
    };

    socket.onerror = (err) => {
      console.error("WebSocket error:", err);
    };

    return () => socket.close();
  }, []);

  const sendMessage = () => {
    if (!socketRef.current || !connected) return;

    const text = input.trim();
    if (!text) return;

    socketRef.current.send(
      JSON.stringify({ action: "send_message", body: text })
    );

    setMessages((prev) => [...prev, `User: ${text}`]);
    setInput("");
  };

  return (
      <div className="futuristic-bg flex min-h-screen min-w-screen items-center justify-center">
        <section className="card futuristic-card">
          <h1 className="glow">Rex's Personal AI Assistant</h1>
          <div
            ref={chatRef}
            className="chat-window border rounded text-left text-black"
          >
            {messages.map((msg, i) => (
              <div key={i} className="mb-1">
                {msg}
              </div>
            ))}
          </div>

          <div className="flex mt-2 gap-2">
            <input
              className="input flex-1"
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && sendMessage()}
              placeholder={connected ? "Type your message…" : "Not connected"}
              disabled={!connected}
            />
            <button
              className="btn"
              type="button"
              onClick={sendMessage}
              disabled={!connected}
            >
              Send
            </button>
          </div>
        </section>
      </div>
  );
}

createRoot(document.getElementById("app")!).render(<App />);
export default App;
