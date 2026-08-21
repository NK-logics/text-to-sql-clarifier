import { Sparkles } from "lucide-react";

const examples = [
  "Which customer has spent the most money?",
  "Show all payments made using UPI.",
  "Who are the best customers?",
  "Show orders placed in February 2024.",
];

function ExamplePrompts({ onSelect }) {
  return (
    <div>
      <div className="mb-3 flex items-center gap-2 text-sm font-medium text-slate-600 dark:text-slate-400">
        <Sparkles size={15} />
        Try an example
      </div>

      <div className="flex flex-wrap gap-2">
        {examples.map((example) => (
          <button
            key={example}
            onClick={() => onSelect(example)}
            className="rounded-full border border-slate-200 bg-white px-3.5 py-2 text-sm text-slate-600 transition hover:border-violet-300 hover:bg-violet-50 hover:text-violet-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-violet-700 dark:hover:bg-violet-950 dark:hover:text-violet-300"
          >
            {example}
          </button>
        ))}
      </div>
    </div>
  );
}

export default ExamplePrompts;