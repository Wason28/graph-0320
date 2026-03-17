import { useState } from "react";

export interface ConfirmDialogProps {
  message: string;
  themeColor: string;
  status: "inProgress" | "executing" | "complete";
  respond?: (response: string) => void;
}

export function ConfirmDialog({ message, themeColor, status, respond }: ConfirmDialogProps) {
  const [decision, setDecision] = useState<"confirmed" | "cancelled" | null>(null);

  const handleConfirm = () => {
    setDecision("confirmed");
    respond?.("confirmed");
  };

  const handleCancel = () => {
    setDecision("cancelled");
    respond?.("cancelled");
  };

  return (
    <div
      style={{ backgroundColor: themeColor }}
      className="rounded-2xl shadow-xl max-w-md w-full mt-6"
    >
      <div className="bg-white/20 backdrop-blur-md p-8 w-full rounded-2xl">
        {decision === "confirmed" ? (
          <div className="text-center">
            <div className="text-7xl mb-4">✅</div>
            <h2 className="text-2xl font-bold text-white mb-2">操作已确认</h2>
            <p className="text-white/90">正在执行操作...</p>
          </div>
        ) : decision === "cancelled" ? (
          <div className="text-center">
            <div className="text-7xl mb-4">❌</div>
            <h2 className="text-2xl font-bold text-white mb-2">操作已取消</h2>
            <p className="text-white/90">操作不会执行</p>
          </div>
        ) : (
          <>
            <div className="text-center mb-6">
              <div className="text-7xl mb-4">⚠️</div>
              <h2 className="text-2xl font-bold text-white mb-2">确认操作</h2>
              <p className="text-white/90">{message}</p>
            </div>
            
            {status === "executing" && (
              <div className="flex gap-3">
                <button
                  onClick={handleConfirm}
                  className="flex-1 px-6 py-4 rounded-xl bg-white text-black font-bold 
                    shadow-lg hover:shadow-xl transition-all 
                    hover:scale-105 active:scale-95"
                >
                  ✅ 确认
                </button>
                <button
                  onClick={handleCancel}
                  className="flex-1 px-6 py-4 rounded-xl bg-black/20 text-white font-bold 
                    border-2 border-white/30 shadow-lg
                    transition-all hover:scale-105 active:scale-95
                    hover:bg-black/30"
                >
                  ❌ 取消
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
