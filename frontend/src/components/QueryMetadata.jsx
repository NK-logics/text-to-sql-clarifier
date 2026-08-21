import {
  Clock3,
  Database,
  MessageSquareText,
} from "lucide-react";

function QueryMetadata({
  rowCount,
  latencyMs,
  status,
}) {
  return (
    <div className="grid gap-3 sm:grid-cols-3">
      <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-slate-400">
          <Database size={14} />
          Rows
        </div>

        <p className="mt-2 text-xl font-semibold text-slate-900 dark:text-white">
          {rowCount ?? "—"}
        </p>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-slate-400">
          <Clock3 size={14} />
          Latency
        </div>

        <p className="mt-2 text-xl font-semibold text-slate-900 dark:text-white">
          {latencyMs
            ? `${(latencyMs / 1000).toFixed(2)}s`
            : "—"}
        </p>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-slate-400">
          <MessageSquareText size={14} />
          Status
        </div>

        <p className="mt-2 text-sm font-semibold capitalize text-slate-900 dark:text-white">
          {status?.replaceAll("_", " ") || "—"}
        </p>
      </div>
    </div>
  );
}

export default QueryMetadata;