function LoadingState() {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex items-center gap-4">
        <div className="h-5 w-5 animate-spin rounded-full border-2 border-slate-300 border-t-slate-900" />

        <div>
          <p className="font-medium text-slate-800">
            Analyzing your question
          </p>

          <p className="mt-1 text-sm text-slate-500">
            Checking ambiguity, generating safe SQL, and querying PostgreSQL.
          </p>
        </div>
      </div>
    </div>
  );
}

export default LoadingState;