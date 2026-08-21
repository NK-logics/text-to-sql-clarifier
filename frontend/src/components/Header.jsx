import { Database, ShieldCheck } from "lucide-react";
import ThemeToggle from "./ThemeToggle";

function Header({ darkMode, setDarkMode }) {
  return (
    <header className="mb-8 flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
      <div>
        <div className="mb-3 flex items-center gap-3">
          <div className="rounded-2xl bg-slate-950 p-2.5 text-white dark:bg-white dark:text-slate-950">
            <Database size={24} />
          </div>

          <div>
            <h1 className="text-3xl font-bold tracking-tight text-slate-950 dark:text-white md:text-4xl">
              Text-to-SQL Clarifier
            </h1>

            <p className="mt-1 text-sm font-medium text-violet-600 dark:text-violet-400">
              Natural language → safe SQL → PostgreSQL
            </p>
          </div>
        </div>

        <p className="max-w-2xl text-slate-600 dark:text-slate-400">
          Ask questions about your database in plain English. Ambiguous
          requests are clarified before SQL generation and all queries execute
          with read-only database access.
        </p>
      </div>

      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-4 py-2 text-sm font-medium text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950 dark:text-emerald-300">
          <ShieldCheck size={16} />
          Read-only
        </div>

        <ThemeToggle
          darkMode={darkMode}
          setDarkMode={setDarkMode}
        />
      </div>
    </header>
  );
}

export default Header;