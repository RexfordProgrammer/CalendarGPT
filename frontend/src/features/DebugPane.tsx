import React from "react";
import { Terminal, Trash2, X } from "lucide-react";

type DebugPaneProps = {
  logs: string[];
  onClear: () => void;
  onClose: () => void;
  isConnected: boolean;
};

export const DebugPane = ({ logs, onClear, onClose, isConnected }: DebugPaneProps) => {
  return (
    <div className="fixed bottom-20 right-6 w-96 h-[500px] bg-[#050505]/95 backdrop-blur-xl border border-white/10 rounded-2xl shadow-2xl z-50 flex flex-col font-mono overflow-hidden animate-in fade-in slide-in-from-bottom-4 duration-300">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 bg-white/5 border-b border-white/10">
        <div className="flex items-center gap-2">
          <Terminal size={14} className="text-purple-400" />
          <span className="text-[10px] font-bold tracking-widest text-white/70 uppercase">Rex Debugger</span>
        </div>
        <div className="flex items-center gap-3">
          <button onClick={onClear} className="text-white/30 hover:text-white transition-colors">
            <Trash2 size={14} />
          </button>
          <button onClick={onClose} className="text-white/30 hover:text-white transition-colors">
            <X size={16} />
          </button>
        </div>
      </div>

      {/* Connection Status */}
      <div className={`px-4 py-1 text-[9px] font-bold border-b border-white/5 ${isConnected ? 'text-green-500 bg-green-500/5' : 'text-red-500 bg-red-500/5'}`}>
        STATUS: {isConnected ? "SOCKET_CONNECTED" : "SOCKET_DISCONNECTED"}
      </div>

      {/* Log List */}
      <div className="flex-1 overflow-y-auto p-4 space-y-2 scrollbar-hide">
        {logs.map((log, i) => {
          const isOut = log.startsWith("OUT:");
          const isIn = log.startsWith("IN:");
          return (
            <div key={i} className="text-[11px] leading-relaxed break-all flex gap-2">
              <span className="text-white/20 shrink-0">{new Date().toLocaleTimeString().split(' ')[0]}</span>
              <span className={isOut ? "text-emerald-400" : isIn ? "text-blue-400" : "text-purple-400"}>
                {log}
              </span>
            </div>
          );
        })}
        {logs.length === 0 && (
          <div className="h-full flex flex-col items-center justify-center opacity-20 italic text-xs">
            No traffic detected...
          </div>
        )}
      </div>
    </div>
  );
};