import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "@/styles/style.css";

const WS_HOST = "localhost";
const WS_PORT = 8765;

// Optional: stable dev token you can override
const DEV_TOKEN_STORAGE_KEY = "dev_ws_token";
const DEV_TOKEN_OVERRIDE: string | null = null; // <-- set a token string here if you want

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
      const raw = event.data;

      // If server sends JSON: {"type":"bedrock_reply","reply":"..."}
      try {
        const parsed = JSON.parse(raw);
        if (parsed?.reply) {
          setMessages((prev) => [...prev, "Bot: " + String(parsed.reply)]);
        } else {
          setMessages((prev) => [...prev, "Server: " + raw]);
        }
      } catch {
        // Non-JSON message
        setMessages((prev) => [...prev, "Server: " + String(raw)]);
      }
    };

    socket.onclose = () => {
      setConnected(false);
      setMessages((prev) => [...prev, "....Disconnected"]);
    };

    socket.onerror = (err) => {
      setMessages((prev) => [...prev, "...WebSocket error"]);
      console.error("WebSocket error:", err);
    };

    return () => {
      socket.close();
    };
  }, []);

  const sendMessage = () => {
    if (!socketRef.current || !connected) return;
    const text = input.trim();
    if (!text) return;

    const payload = JSON.stringify({
      action: "send_message",
      body: text,
    });

    socketRef.current.send(payload);
    setMessages((prev) => [...prev, "User: " + text]);
    setInput("");
  };

  return (
    <>
      <div className="flex min-h-screen min-w-screen items-center justify-center">
      <div className="futuristic-bg" aria-hidden="true" />
      <section className="card futuristic-card ">
        <h1 className="glow">Rex's Personal AI Assistant</h1>
        <div className="chat-window border rounded text-left text-black">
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
      <div className="divider" role="separator" aria-hidden="true" />
    </div>
    </>
  );
}

createRoot(document.getElementById("app")!).render(<App />);
export default App;
