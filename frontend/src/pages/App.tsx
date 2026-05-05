import React, { useEffect, useRef, useState } from "react";
import { Virtuoso } from "react-virtuoso";
import { Send, Paperclip, Zap, Loader2, Terminal, Calendar } from "lucide-react";

import { AuthPanel } from "../features/AuthPanel";
import { ChatMessage } from "../features/Chat";
import { DebugPane } from "../features/DebugPane";

const WS_URL = import.meta.env.VITE_WS_URL;
const AUTH_STORAGE_KEY = "rex_auth_token";

function decodeJwtExp(token: string): number | null {
  try {
    const payload = token.split(".")[1];
    const decoded = JSON.parse(atob(payload.replace(/-/g, "+").replace(/_/g, "/")));
    return typeof decoded.exp === "number" ? decoded.exp : null;
  } catch {
    return null;
  }
}

export default function App() {
  const [auth, setAuth] = useState<{ token: string } | null>(() => {
    const savedToken = localStorage.getItem(AUTH_STORAGE_KEY);
    if (!savedToken) return null;
    const exp = decodeJwtExp(savedToken);
    if (exp && exp * 1000 <= Date.now()) {
      localStorage.removeItem(AUTH_STORAGE_KEY);
      return null;
    }
    return { token: savedToken };
  });
  const startCalendarAuth = () => {
    const token = localStorage.getItem("rex_auth_token");
    console.log(`https://api.rexai.info/oauth/start?token=${encodeURIComponent(token)}`);
    window.location.href = `https://api.rexai.info/oauth/start?token=${encodeURIComponent(token)}`;
  };

  const [messages, setMessages] = useState<any[]>([]);
  const [input, setInput] = useState("");
  const [connected, setConnected] = useState(false);
  const [logs, setLogs] = useState<string[]>([]);
  const [showDebug, setShowDebug] = useState(false);

  const socketRef = useRef<WebSocket | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const expiryTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  /* -------------------------
      Auth Helpers
     ------------------------- */
  const handleLogin = (token: string) => {
    localStorage.setItem(AUTH_STORAGE_KEY, token);
    setAuth({ token });
  };

  const handleLogout = () => {
    localStorage.removeItem(AUTH_STORAGE_KEY);
    if (expiryTimerRef.current) {
      clearTimeout(expiryTimerRef.current);
      expiryTimerRef.current = null;
    }
    setAuth(null);
    setMessages([]);
    if (socketRef.current) {
      socketRef.current.close();
    }
  };

  /* -------------------------
      Token Expiry Timer
     ------------------------- */
  useEffect(() => {
    if (expiryTimerRef.current) {
      clearTimeout(expiryTimerRef.current);
      expiryTimerRef.current = null;
    }
    if (!auth?.token) return;

    const exp = decodeJwtExp(auth.token);
    if (!exp) return;

    const msUntilExpiry = exp * 1000 - Date.now();
    if (msUntilExpiry <= 0) {
      handleLogout();
      return;
    }

    expiryTimerRef.current = setTimeout(() => {
      handleLogout();
    }, msUntilExpiry);

    return () => {
      if (expiryTimerRef.current) {
        clearTimeout(expiryTimerRef.current);
        expiryTimerRef.current = null;
      }
    };
  }, [auth?.token]);

  /* -------------------------
      Logger Helper
     ------------------------- */
  const addLog = (dir: "IN" | "OUT" | "SYS", data: any) => {
    const message = typeof data === "string" ? data : JSON.stringify(data);
    setLogs((prev) => [`${dir}: ${message}`, ...prev].slice(0, 100));
  };

  /* -------------------------
      WebSocket Management
     ------------------------- */
  useEffect(() => {
    if (!auth?.token) return;

    const ws = new WebSocket(
      `${WS_URL}/?token=${encodeURIComponent(auth.token)}`
    );
    socketRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      addLog("SYS", "WebSocket Connection Established");
    };

    ws.onmessage = (event) => {
      addLog("IN", event.data);
      try {
        const data = JSON.parse(event.data);
        if (data.type === "bedrock_reply") {
          appendMessage("bot", data.reply, true);
        }
      } catch (e) {
        // Ignore non-JSON
      }
    };

    ws.onclose = (event) => {
      setConnected(false);
      addLog("SYS", `WebSocket Connection Closed (Code: ${event.code})`);

      if (event.code === 4003 || event.code === 1008) {
        handleLogout();
      } else if (auth?.token) {
        const exp = decodeJwtExp(auth.token);
        if (exp && exp * 1000 <= Date.now()) {
          handleLogout();
        }
      }
    };

    return () => ws.close();
  }, [auth]);

  const appendMessage = (role: string, content: string, markdown: boolean) => {
    setMessages((prev) => [
      ...prev,
      { id: crypto.randomUUID(), role, content, markdown },
    ]);
  };

  const sendMessage = () => {
    if (!socketRef.current || !connected || !input.trim()) return;

    const payload = { action: "send_message", body: input };
    socketRef.current.send(JSON.stringify(payload));
    addLog("OUT", payload);

    appendMessage("user", input, false);
    setInput("");
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !socketRef.current) return;

    const reader = new FileReader();
    reader.onload = () => {
      const base64 = (reader.result as string).split(",")[1];
      const payload = {
        action: "upload_file",
        file_name: file.name,
        file_type: file.type,
        file_base64: base64,
      };
      socketRef.current?.send(JSON.stringify(payload));
      addLog("OUT", `File Upload: ${file.name}`);
      appendMessage("user", `Sent file: ${file.name}`, false);
    };
    reader.readAsDataURL(file);
    e.target.value = "";
  };

  /* -------------------------
      Render Logic
     ------------------------- */
  if (!auth) {
    return (
      <div className="min-h-screen flex items-center justify-center p-4 bg-[#0b0d12]">
        <AuthPanel onAuth={handleLogin} />
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col items-center justify-center p-4 relative overflow-hidden">
      {/* Background Decor */}
      <div className="fixed inset-0 -z-10 bg-[#0b0d12]">
        <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] bg-purple-600/10 blur-[120px] rounded-full" />
        <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-blue-600/10 blur-[120px] rounded-full" />
      </div>

      <div className="futuristic-card relative z-10">
        {/* Header */}
        <header className="flex items-center justify-between px-2 mb-4 shrink-0 p-1.5">
          <div className="flex items-center gap-2">
            <div className="p-2 bg-purple-500/20 rounded-lg">
              <Zap size={20} className="text-purple-400 fill-purple-400" />
            </div>
            <h1 className="glow font-bold text-xl tracking-tighter text-white">
              REX AI
            </h1>
          </div>
          
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2 px-3 py-1 bg-white/5 rounded-full border border-white/10">
              <div
                className={`h-2 w-2 rounded-full ${
                  connected
                    ? "bg-green-400 animate-pulse shadow-[0_0_8px_rgba(74,222,128,0.5)]"
                    : "bg-red-500"
                }`}
              />
              <span className="text-[10px] font-bold uppercase tracking-widest text-white/70">
                {connected ? "Active" : "Offline"}
              </span>
            </div>
            <button
              onClick={startCalendarAuth}
              className="flex items-center gap-2 px-3 py-1 bg-white/5 hover:bg-white/10 border border-white/10 rounded-full transition-all group"
            >
              <Calendar size={14} className="text-purple-400" />
              <span className="text-[10px] font-bold uppercase tracking-widest text-white/50 group-hover:text-white/80">
                Sync Calendar
              </span>
            </button>
            <button
              onClick={handleLogout}
              className="text-[10px] font-bold uppercase tracking-widest text-white/30 hover:text-red-400 transition-colors"
            >
              Logout
            </button>
            
          </div>
        </header>

        {/* Chat Window */}
        <main className="chat-window">
          <Virtuoso
            data={messages}
            initialTopMostItemIndex={
              messages.length > 0 ? messages.length - 1 : 0
            }
            followOutput="auto"
            itemContent={(_, msg) => <ChatMessage msg={msg} />}
            components={{
              Footer: () => <div className="h-4" />,
            }}
          />
        </main>

        {/* Input Footer */}
        <footer className="flex gap-2 items-center shrink-0 pt-2">
          <button
            onClick={() => fileInputRef.current?.click()}
            className="p-3 text-white/40 hover:text-purple-400 transition-colors"
          >
            <Paperclip size={20} />
          </button>

          <input
            type="file"
            ref={fileInputRef}
            hidden
            onChange={handleFileUpload}
          />

          <input
            className="custom-input flex-1"
            placeholder={connected ? "Type a message..." : "Connecting..."}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && sendMessage()}
            disabled={!connected}
          />

          <button
            onClick={sendMessage}
            disabled={!connected || !input.trim()}
            className="btn-primary flex items-center justify-center min-w-[50px]"
          >
            {connected ? (
              <Send size={18} />
            ) : (
              <Loader2 size={18} className="animate-spin" />
            )}
          </button>
        </footer>
      </div>

      {/* Footer Branding */}
      <footer className="mt-6 opacity-30 text-[10px] tracking-[0.2em] uppercase text-white shrink-0">
        © {new Date().getFullYear()} Rexford Dorchester
      </footer>

      {/* Debug Controls */}
      <button
        onClick={() => setShowDebug(!showDebug)}
        className="hidden md:flex fixed bottom-6 right-6 p-3 bg-white/5 border border-white/10 rounded-full hover:bg-white/10 transition-all z-50 text-white/50"
        title="Toggle Debug Console"
      >
        <Terminal size={20} />
      </button>

      {showDebug && (
        <DebugPane
          logs={logs}
          onClear={() => setLogs([])}
          onClose={() => setShowDebug(false)}
          isConnected={connected}
        />
      )}
    </div>
  );
}