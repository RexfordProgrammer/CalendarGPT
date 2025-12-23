import React, { useState } from "react";
import { Lock, User, ArrowRight, Sparkles } from "lucide-react";

/* -------------------------
   API helpers (Same logic, cleaner code)
   ------------------------- */
const API_BASE = "https://api.rexdorchester.com";

async function authRequest(endpoint: "login" | "signup", data: any) {
  const res = await fetch(`${API_BASE}/${endpoint}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error(`${endpoint} failed`);
  return res.json();
}

/* -------------------------
   Component
   ------------------------- */
export function AuthPanel({ onAuth }: { onAuth: (token: string) => void }) {
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      if (mode === "signup") {
        await authRequest("signup", { username, password });
      }
      const data = await authRequest("login", { username, password });
      onAuth(data.token);
    } catch (err) {
      setError("Invalid credentials. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="w-full max-w-[400px] animate-in fade-in zoom-in duration-300">
      <div className="bg-white/5 backdrop-blur-2xl border border-white/10 rounded-3xl p-8 shadow-2xl">
        {/* Icon & Title */}
        <div className="text-center mb-8">
          <div className="inline-flex p-3 bg-purple-500/20 rounded-2xl mb-4">
            <Sparkles className="text-purple-400" size={28} />
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-white">
            {mode === "login" ? "Welcome Back" : "Create Account"}
          </h2>
          <p className="text-white/50 text-sm mt-2">
            {mode === "login"
              ? "Enter your details to access REX AI"
              : "Join the next generation of AI chat"}
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Username Input */}
          <div className="relative">
            <User
              className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30"
              size={18}
            />
            <input
              required
              className="custom-input w-full pl-10"
              placeholder="     Username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />
          </div>

          {/* Password Input */}
          <div className="relative">
            <Lock
              className="absolute left-3 top-1/2 -translate-y-1/2 text-white/30"
              size={18}
            />
            <input
              required
              type="password"
              className="custom-input w-full pl-10"
              placeholder="     Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>

          {error && (
            <div className="bg-red-500/10 border border-red-500/20 text-red-400 text-xs p-3 rounded-lg animate-shake">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="btn-primary w-full flex items-center justify-center gap-2 group mt-2"
          >
            {loading ? (
              <div className="h-5 w-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            ) : (
              <>
                {mode === "login" ? "Sign In" : "Register"}
                <ArrowRight
                  size={18}
                  className="group-hover:translate-x-1 transition-transform"
                />
              </>
            )}
          </button>
        </form>

        <div className="mt-8 pt-6 border-t border-white/5 text-center">
          <button
            type="button"
            className="text-xs text-white/40 hover:text-purple-400 transition-colors"
            onClick={() => setMode(mode === "login" ? "signup" : "login")}
          >
            {mode === "login"
              ? "Don't have an account? Sign up"
              : "Already a member? Log in"}
          </button>
          &nbsp;&nbsp;
          <a
            href="/privacy.html"
            className="text-[10px] uppercase tracking-widest text-white/40 hover:text-purple-400 transition"
          >
            Privacy Policy
          </a>
        </div>
      </div>
    </div>
  );
}
