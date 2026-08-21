import {
  Bot,
  MessageSquare,
  RotateCcw,
} from "lucide-react";

function ConversationHistory({
  history,
  onNewConversation,
}) {
  return (
    <aside className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm transition-colors dark:border-slate-800 dark:bg-slate-900">
      <div className="mb-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <MessageSquare
            size={17}
            className="text-slate-700 dark:text-slate-300"
          />

          <h2 className="font-semibold text-slate-900 dark:text-white">
            Conversation
          </h2>
        </div>

        <button
          onClick={onNewConversation}
          title="Start new conversation"
          className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-white"
        >
          <RotateCcw size={16} />
        </button>
      </div>

      {history.length === 0 ? (
        <p className="px-2 py-5 text-sm leading-6 text-slate-400 dark:text-slate-500">
          Your questions and database responses will appear here.
        </p>
      ) : (
        <div className="max-h-130 space-y-3 overflow-y-auto pr-1">
          {history.map((item, index) => (
            <div
              key={index}
              className="rounded-xl border border-slate-100 bg-slate-50 p-3 transition-colors dark:border-slate-800 dark:bg-slate-950"
            >
              <div className="flex gap-2">
                <div className="mt-0.5">
                  {item.type === "user" ? (
                    <MessageSquare
                      size={14}
                      className="text-slate-500 dark:text-slate-400"
                    />
                  ) : (
                    <Bot
                      size={14}
                      className="text-violet-600 dark:text-violet-400"
                    />
                  )}
                </div>

                <p className="text-sm leading-5 text-slate-700 dark:text-slate-300">
                  {item.text}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </aside>
  );
}

export default ConversationHistory;