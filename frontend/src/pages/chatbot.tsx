import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { Virtuoso } from "react-virtuoso";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import "@/styles/style.css";

/* =========================
   Config
   ========================= */
const WS_URL = import.meta.env.VITE_WS_URL;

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

/* =========================
   Types
   ========================= */
type Message = {
  id: string;
  role: "user" | "bot" | "system";
  content: string;
  markdown: boolean;
};

/* =========================
   Message bubble
   ========================= */
const ChatMessage = React.memo(({ msg }: { msg: Message }) => {
  const isUser = msg.role === "user";

  return (
    <div className={`flex w-full mb-2 ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[75%] rounded-xl px-4 py-2 text-sm leading-relaxed
          ${isUser ? "usr-bg text-white" : "bg-gray-200 text-black"}`}
      >
        {msg.markdown ? (
          <div className="prose prose-sm max-w-none whitespace-pre-wrap">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {msg.content}
            </ReactMarkdown>
          </div>
        ) : (
          msg.content
        )}
      </div>
    </div>
  );
});
ChatMessage.displayName = "ChatMessage";

/* =========================
   App
   ========================= */
function App() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [connected, setConnected] = useState(false);

  const [debugMessages, setDebugMessages] = useState<string[]>([]);
  const [debugOpen, setDebugOpen] = useState(false);

  const socketRef = useRef<WebSocket | null>(null);
  const virtuosoRef = useRef<any>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const appendMessage = (msg: Omit<Message, "id">) => {
    setMessages((prev) => [...prev, { ...msg, id: crypto.randomUUID() }]);
  };

  const appendDebug = (text: string) => {
    setDebugMessages((prev) => [...prev, text]);
  };

  /* =========================
     WebSocket lifecycle
     ========================= */
  useEffect(() => {
    const token = getDevToken();
    const wsUrl = `${WS_URL}/?token=${encodeURIComponent(token)}`;

    const socket = new WebSocket(wsUrl);
    socketRef.current = socket;

    socket.onopen = () => setConnected(true);

    socket.onmessage = (event) => {
      try {
        const parsed = JSON.parse(event.data);

        if (parsed?.type === "bedrock_reply") {
          if (parsed.channel === "debug") {
            appendDebug(parsed.reply);
            return;
          }

          if (parsed.channel === "chat") {
            appendMessage({
              role: "bot",
              content: parsed.reply,
              markdown: true,
            });
            return;
          }
        }
      } catch {
        // fallthrough
      }

      appendMessage({
        role: "system",
        content: event.data,
        markdown: false,
      });
    };

    socket.onclose = () => setConnected(false);
    socket.onerror = (err) => console.error("WebSocket error:", err);

    return () => socket.close();
  }, []);

  /* =========================
     Send / Upload
     ========================= */
  const sendMessage = () => {
    if (!socketRef.current || !connected) return;

    const text = input.trim();
    if (!text) return;

    socketRef.current.send(
      JSON.stringify({ action: "send_message", body: text })
    );

    appendMessage({
      role: "user",
      content: text,
      markdown: false,
    });

    setInput("");
  };

  const sendOauthRequest = async () => {
    window.location.href = "https://api.rexdorchester.com/oauth/start";
  };


  const uploadFile = async (file: File) => {
    if (!socketRef.current || !connected) return;

    const base64 = await new Promise<string>((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => {
        const [, data] = (reader.result as string).split(",");
        resolve(data);
      };
      reader.onerror = () => reject(reader.error);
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
  };

  /* =========================
     Auto-scroll
     ========================= */
  useEffect(() => {
    virtuosoRef.current?.scrollToIndex({
      index: messages.length - 1,
      align: "end",
      behavior: "smooth",
    });
  }, [messages.length]);

  return (
<div className="futuristic-bg flex min-h-screen w-full">
        {/* Chat column */}
      <div className="flex flex-1 items-center justify-center">
        <section className="card futuristic-card w-full max-w-4xl h-[85vh] flex flex-col">
          {/* Header */}
          <div className="flex items-center justify-between mb-2">
            <h1 className="glow text-center flex-1">Rexford Dorchester's Admin Assistant</h1>
            <button
              onClick={() => setDebugOpen((v) => !v)}
              className="text-xs px-2 py-1 rounded border border-gray-400 text-gray-500 hover:text-gray-800 hover:border-gray-600 transition"
            >
              Debug
            </button>
            <button
              onClick={() => sendOauthRequest()}
              className="text-xs px-2 py-1 rounded border border-gray-400 text-gray-500 hover:text-gray-800 hover:border-gray-600 transition"
            >
              Authenticate
            </button>
          </div>

          {/* Chat */}
          <div className="flex-1 overflow-hidden border rounded">
            <Virtuoso
              ref={virtuosoRef}
              data={messages}
              itemContent={(_, msg) => <ChatMessage msg={msg} />}
            />
          </div>

          {/* Input */}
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

            <button className="btn" onClick={sendMessage} disabled={!connected}>
              Send
            </button>

            <input
              ref={fileInputRef}
              type="file"
              hidden
              onChange={async (e) => {
                const file = e.target.files?.[0];
                if (!file) return;
                await uploadFile(file);
                e.target.value = "";
              }}
            />

            <button
              className="btn"
              onClick={() => fileInputRef.current?.click()}
              disabled={!connected}
            >
              Upload
            </button>
          </div>
        </section>
      </div>

      {/* Debug pane */}
      {debugOpen && (
        <aside className="w-[40%] max-w-[600px] border-l bg-black text-green-400 text-xs flex flex-col">
          <div className="px-3 py-2 border-b flex justify-between items-center">
            <span className="font-mono">Debug</span>
            <button onClick={() => setDebugOpen(false)}>×</button>
          </div>

          <div className="flex-1 overflow-auto p-2 font-mono whitespace-pre-wrap">
            {debugMessages.map((m, i) => (
              <div key={i} className="mb-2">
                {m}
              </div>
            ))}
          </div>
        </aside>
      )}
    </div>
  );
}

/* =========================
   Mount
   ========================= */
createRoot(document.getElementById("app")!).render(<App />);
export default App;
