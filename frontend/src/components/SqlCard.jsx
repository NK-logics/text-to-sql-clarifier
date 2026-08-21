import { useState } from "react";
import {
  Check,
  ChevronDown,
  ChevronUp,
  Clipboard,
  Code2,
} from "lucide-react";

function SqlCard({ sql, explanation }) {
  const [expanded, setExpanded] = useState(true);
  const [copied, setCopied] = useState(false);

  async function copySql() {
    await navigator.clipboard.writeText(sql);

    setCopied(true);

    setTimeout(() => {
      setCopied(false);
    }, 1500);
  }

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-950 text-white shadow-sm">
      <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
        <button
          onClick={() => setExpanded((value) => !value)}
          className="flex items-center gap-2 text-sm font-medium"
        >
          <Code2 size={17} />

          Generated SQL

          {expanded ? (
            <ChevronUp size={15} />
          ) : (
            <ChevronDown size={15} />
          )}
        </button>

        <button
          onClick={copySql}
          className="flex items-center gap-2 rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300 transition hover:bg-slate-800"
        >
          {copied ? (
            <>
              <Check size={14} />
              Copied
            </>
          ) : (
            <>
              <Clipboard size={14} />
              Copy SQL
            </>
          )}
        </button>
      </div>

      {expanded && (
        <>
          <div className="overflow-x-auto p-5">
            <pre className="text-sm leading-7 text-emerald-300">
              <code>{sql}</code>
            </pre>
          </div>

          {explanation && (
            <div className="border-t border-slate-800 bg-slate-900 px-5 py-4">
              <p className="text-sm leading-6 text-slate-400">
                {explanation}
              </p>
            </div>
          )}
        </>
      )}
    </div>
  );
}

export default SqlCard;