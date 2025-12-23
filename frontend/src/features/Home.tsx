// src/pages/Home.tsx
import { Zap, Calendar, Shield } from "lucide-react";

export default function Home() {
  return (
    <div className="min-h-screen flex items-center justify-center p-6 bg-[#0b0d12] text-white">
      <div className="max-w-2xl space-y-8 text-center">
        <div className="flex justify-center">
          <div className="p-3 bg-purple-500/20 rounded-xl">
            <Zap className="text-purple-400" size={32} />
          </div>
        </div>

        <h1 className="text-4xl font-bold tracking-tight glow">
          RexAI
        </h1>

        <p className="text-white/80 text-lg">
          RexAI is an AI-powered assistant that helps users reason, plan, and
          interact with information in a conversational interface.
        </p>

        <div className="space-y-3 text-sm text-white/70">
          <div className="flex items-center justify-center gap-2">
            <Calendar size={16} className="text-purple-400" />
            <span>
              Optional Google Calendar access is used to provide scheduling-
              aware and time-based features when explicitly enabled by the user.
            </span>
          </div>

          <div className="flex items-center justify-center gap-2">
            <Shield size={16} className="text-purple-400" />
            <span>
              Data is processed securely using AWS Bedrock and is not sold,
              shared for advertising, or used to train proprietary models.
            </span>
          </div>
        </div>

        <div className="flex justify-center gap-4 pt-4">
          <a
            href="/app"
            className="btn-primary px-6 py-3"
          >
            Launch App
          </a>

          <a
            href="/privacy"
            className="text-sm text-purple-400 hover:underline"
          >
            Privacy Policy
          </a>
        </div>
      </div>
    </div>
  );
}
