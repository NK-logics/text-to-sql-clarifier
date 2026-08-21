import {
  Braces,
  DatabaseZap,
  ShieldCheck,
} from "lucide-react";

function WelcomeCard() {
  return (
    <div className="rounded-3xl border border-slate-200 bg-linear-to-br from-white to-violet-50 p-8 dark:border-slate-800 dark:from-slate-900 dark:to-violet-950/30">
      <p className="text-sm font-semibold uppercase tracking-wider text-violet-600 dark:text-violet-400">
        AI-powered database interface
      </p>

      <h2 className="mt-3 max-w-2xl text-2xl font-bold tracking-tight text-slate-950 dark:text-white md:text-3xl">
        Query PostgreSQL safely using natural language.
      </h2>

      <p className="mt-4 max-w-2xl leading-7 text-slate-600 dark:text-slate-400">
        The system detects ambiguity, generates schema-grounded SQL,
        validates it using AST guardrails, and executes it with read-only
        database permissions.
      </p>

      <div className="mt-7 grid gap-3 sm:grid-cols-3">
        <div className="rounded-xl bg-white p-4 dark:bg-slate-900">
          <Braces size={19} className="text-violet-600" />
          <p className="mt-3 text-sm font-semibold dark:text-white">
            Structured SQL
          </p>
        </div>

        <div className="rounded-xl bg-white p-4 dark:bg-slate-900">
          <ShieldCheck size={19} className="text-emerald-600" />
          <p className="mt-3 text-sm font-semibold dark:text-white">
            Guarded execution
          </p>
        </div>

        <div className="rounded-xl bg-white p-4 dark:bg-slate-900">
          <DatabaseZap size={19} className="text-blue-600" />
          <p className="mt-3 text-sm font-semibold dark:text-white">
            PostgreSQL
          </p>
        </div>
      </div>
    </div>
  );
}

export default WelcomeCard;