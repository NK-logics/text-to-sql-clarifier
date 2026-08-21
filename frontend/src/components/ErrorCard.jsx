import { AlertTriangle } from "lucide-react";

function ErrorCard({ message }) {
  return (
    <div className="rounded-2xl border border-red-200 bg-red-50 p-6">
      <div className="flex gap-3">
        <AlertTriangle
          size={20}
          className="mt-0.5 shrink-0 text-red-600"
        />

        <div>
          <h2 className="font-semibold text-red-900">
            Request could not be completed
          </h2>

          <p className="mt-2 leading-6 text-red-700">
            {message}
          </p>
        </div>
      </div>
    </div>
  );
}

export default ErrorCard;