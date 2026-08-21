import { Send } from "lucide-react";

function QueryInput({
  question,
  setQuestion,
  loading,
  onSubmit,
  clarificationMode,
}) {
  function handleKeyDown(event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();

      if (!loading && question.trim()) {
        onSubmit(event);
      }
    }
  }

  return (
    <form
      onSubmit={onSubmit}
      className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition-colors dark:border-slate-800 dark:bg-slate-900"
    >
      <label className="mb-3 block text-sm font-semibold text-slate-800 dark:text-slate-100">
        {clarificationMode
          ? "Provide clarification"
          : "Ask your database"}
      </label>

      <textarea
        value={question}
        onChange={(event) =>
          setQuestion(event.target.value)
        }
        onKeyDown={handleKeyDown}
        placeholder={
          clarificationMode
            ? "Example: By highest total spending"
            : "Example: Which customer has spent the most money?"
        }
        className="min-h-28 w-full resize-none rounded-xl border border-slate-200 bg-slate-50 p-4 text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-slate-400 focus:bg-white focus:ring-4 focus:ring-slate-100 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100 dark:placeholder:text-slate-500 dark:focus:border-slate-600 dark:focus:bg-slate-950 dark:focus:ring-slate-800"
      />

      <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <span className="text-xs text-slate-400 dark:text-slate-500">
          Enter to submit · Shift + Enter for new line
        </span>

        <button
          type="submit"
          disabled={loading || !question.trim()}
          className="flex items-center justify-center gap-2 rounded-xl bg-slate-900 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-40 dark:bg-violet-600 dark:hover:bg-violet-500"
        >
          <Send size={16} />

          {loading
            ? "Analyzing..."
            : clarificationMode
              ? "Continue"
              : "Ask Database"}
        </button>
      </div>
    </form>
  );
}

export default QueryInput;