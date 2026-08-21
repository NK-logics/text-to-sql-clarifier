import { SearchX } from "lucide-react";

function EmptyState() {
  return (
    <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center">
      <SearchX
        size={32}
        className="mx-auto text-slate-400"
      />

      <h3 className="mt-4 font-semibold text-slate-800">
        No matching records
      </h3>

      <p className="mt-2 text-sm text-slate-500">
        The query executed successfully, but no rows matched your request.
      </p>
    </div>
  );
}

export default EmptyState;