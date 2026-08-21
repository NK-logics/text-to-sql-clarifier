import { CircleHelp } from "lucide-react";

function ClarificationCard({ question }) {
  return (
    <div className="rounded-2xl border border-amber-200 bg-amber-50 p-6">
      <div className="flex gap-3">
        <CircleHelp
          className="mt-0.5 shrink-0 text-amber-600"
          size={21}
        />

        <div>
          <h2 className="font-semibold text-amber-950">
            Clarification needed
          </h2>

          <p className="mt-2 leading-7 text-amber-800">
            {question}
          </p>
        </div>
      </div>
    </div>
  );
}

export default ClarificationCard;