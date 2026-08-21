import { Sparkles } from "lucide-react";

function AnswerCard({ answer, rowCount }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Sparkles size={18} className="text-violet-600" />

          <h2 className="font-semibold text-slate-900">
            Answer
          </h2>
        </div>

        {rowCount !== null && rowCount !== undefined && (
          <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600">
            {rowCount} {rowCount === 1 ? "row" : "rows"}
          </span>
        )}
      </div>

      <p className="leading-7 text-slate-700">
        {answer}
      </p>
    </div>
  );
}

export default AnswerCard;