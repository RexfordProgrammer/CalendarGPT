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

  if (msg.role === "system") return null;

  return (
    <div className={`flex mb-4 ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[85%] rounded-2xl px-5 py-3 text-sm shadow-md transition-all ${
          isUser
            ? "bg-purple-600 text-white rounded-br-none"
            : "bg-white/10 text-gray-100 border border-white/10 rounded-bl-none backdrop-blur-sm"
        } leading-relaxed`} 
      >
        {msg.markdown ? (
          <div className="markdown-content">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {msg.content}
            </ReactMarkdown>
          </div>
        ) : (
          /* Only apply pre-wrap to non-markdown text */
          <div className="whitespace-pre-wrap">{msg.content}</div>
        )}
      </div>
    </div>
  );
};