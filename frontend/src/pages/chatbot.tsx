import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { Virtuoso } from "react-virtuoso";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Send, Paperclip } from "lucide-react";
import "@/styles/style.css";

/* =========================
   Config
   ========================= */
const WS_URL = import.meta.env.VITE_WS_URL;
const API_BASE = "https://api.rexdorchester.com";

/* =========================
   Types
   ========================= */
type Message = {
  id: string;
  role: "user" | "bot" | "system";
  content: string;
  markdown: boolean;
};

type AuthState = {
  token: string;
};

/* =========================
   API helpers
   ========================= */
async function signup(username: string, password: string) {
  const res = await fetch(`${API_BASE}/signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });

  if (!res.ok) {
    throw new Error("Signup failed");
  }
}

async function login(username: string, password: string): Promise<string> {
  const res = await fetch(`${API_BASE}/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });

  if (!res.ok) {
    throw new Error("Login failed");
  }

  const data = await res.json();
  return data.token;
}

/* =========================
   Auth UI
   ========================= */
function AuthPanel({ onAuth }: { onAuth: (token: string) => void }) {
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    try {
      setError(null);
      if (mode === "signup") {
        await signup(username, password);
      }
      const token = await login(username, password);
      onAuth(token);
    } catch (e) {
      setError("Authentication failed");
    }
  }

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center">
      <div className="bg-white rounded-xl p-6 w-80">
        <h2 className="font-bold mb-4">
          {mode === "login" ? "Login" : "Create account"}
        </h2>

        <input
          className="w-full mb-2 border p-2 rounded"
          placeholder="Username"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
        />

        <input
          type="password"
          className="w-full mb-3 border p-2 rounded"
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />

        {error && <div className="text-red-600 text-sm mb-2">{error}</div>}

        <button
          className="w-full bg-blue-600 text-white py-2 rounded"
          onClick={submit}
        >
          Continue
        </button>

        <button
          className="mt-2 text-xs text-gray-500 w-full"
          onClick={() => setMode(mode === "login" ? "signup" : "login")}
        >
          {mode === "login"
            ? "Create account"
            : "Already have an account?"}
        </button>
      </div>
    </div>
  );
}

/* =========================
   Chat Message
   ========================= */
const ChatMessage = ({ msg }: { msg: Message }) => {
  const isUser = msg.role === "user";

  return (
    <div className={`flex mb-3 ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[80%] rounded-xl px-4 py-2 text-sm ${
          isUser
            ? "bg-blue-600 text-white"
            : "bg-white border text-gray-900"
        }`}
      >
        {msg.markdown ? (
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {msg.content}
          </ReactMarkdown>
        ) : (
          msg.content
        )}
      </div>
    </div>
  );
};

/* =========================
   Main App
   ========================= */
function App() {
  const [auth, setAuth] = useState<AuthState | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [connected, setConnected] = useState(false);

  const socketRef = useRef<WebSocket | null>(null);
  const virtuosoRef = useRef<any>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const appendMessage = (msg: Omit<Message, "id">) => {
    setMessages((prev) => [...prev, { ...msg, id: crypto.randomUUID() }]);
  };

  /* -------------------------
     WebSocket lifecycle
     ------------------------- */
  useEffect(() => {
    if (!auth?.token) return;

    const ws = new WebSocket(
      `${WS_URL}/?token=${encodeURIComponent(auth.token)}`
    );
    socketRef.current = ws;

    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);

    ws.onmessage = (event) => {
      try {
        const parsed = JSON.parse(event.data);
        if (parsed?.type === "bedrock_reply") {
          appendMessage({
            role: "bot",
            content: parsed.reply,
            markdown: true,
          });
          return;
        }
      } catch {}
      appendMessage({
        role: "system",
        content: event.data,
        markdown: false,
      });
    };

    return () => ws.close();
  }, [auth]);

  /* -------------------------
     Send message
     ------------------------- */
  function sendMessage() {
    if (!socketRef.current || !connected || !input.trim()) return;

    socketRef.current.send(
      JSON.stringify({ action: "send_message", body: input })
    );

    appendMessage({ role: "user", content: input, markdown: false });
    setInput("");
  }

  /* -------------------------
     Upload file
     ------------------------- */
  async function uploadFile(file: File) {
    if (!socketRef.current || !connected) return;

    const base64 = await new Promise<string>((resolve) => {
      const reader = new FileReader();
      reader.onload = () =>
        resolve((reader.result as string).split(",")[1]);
      reader.readAsDataURL(file);
    });

    socketRef.current.send(
      JSON.stringify({
        action: "upload_file",
        file_name: file.name,
        file_type: file.type,
        file_base64: base64,
      })
    );

    appendMessage({
      role: "user",
      content: `Uploaded: ${file.name}`,
      markdown: false,
    });
  }

  /* -------------------------
     Gate by auth
     ------------------------- */
  if (!auth) {
    return <AuthPanel onAuth={(token) => setAuth({ token })} />;
  }

  return (
    <div className="flex flex-col h-screen bg-slate-50">
      {/* Header */}
      <header className="h-14 bg-white border-b px-4 flex items-center">
        <span className="font-bold">
          {connected ? "Connected" : "Connecting…"}
        </span>
      </header>

      {/* Chat */}
      <main className="flex-1 overflow-hidden">
        <Virtuoso
          ref={virtuosoRef}
          data={messages}
          itemContent={(_, msg) => <ChatMessage msg={msg} />}
        />
      </main>

      {/* Input */}
      <footer className="border-t bg-white p-2 flex gap-2">
        <button
          onClick={() => fileInputRef.current?.click()}
          disabled={!connected}
        >
          <Paperclip />
        </button>

        <input
          className="flex-1 border rounded px-3"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") sendMessage();
          }}
          disabled={!connected}
        />

        <button onClick={sendMessage} disabled={!connected}>
          <Send />
        </button>
      </footer>

      <input
        ref={fileInputRef}
        type="file"
        hidden
        onChange={(e) => {
          if (e.target.files?.[0]) uploadFile(e.target.files[0]);
          e.target.value = "";
        }}
      />
    </div>
  );
}

createRoot(document.getElementById("app")!).render(<App />);
export default App;
