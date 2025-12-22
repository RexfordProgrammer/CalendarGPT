// src/features/Chat.tsx
import React from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

type Message = {
  id: string;
  role: "user" | "bot" | "system";
  content: string;
  markdown: boolean;
};

export const ChatMessage = ({ msg }: { msg: Message }) => {
  const isUser = msg.role === "user";

  // Hide raw system messages if they slip through the filter
  if (msg.role === "system") return null;

  return (
    <div className={`flex mb-4 ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[85%] rounded-2xl px-5 py-3 text-sm shadow-md transition-all ${
          isUser
            ? "bg-purple-600 text-white rounded-br-none"
            : "bg-white/10 text-gray-100 border border-white/10 rounded-bl-none backdrop-blur-sm"
        } whitespace-pre-wrap leading-relaxed`} 
      >
        {/* ^^^ whitespace-pre-wrap is the key fix here ^^^ */}

        {msg.markdown ? (
          <div className="markdown-content">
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
};