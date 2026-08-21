function formatColumnName(column) {
  return column
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function ResultsTable({ rows, truncated }) {
  if (!rows?.length) {
    return null;
  }

  const columns = Object.keys(rows[0]);

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
        <h2 className="font-semibold text-slate-900">
          Query Results
        </h2>

        {truncated && (
          <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-medium text-amber-700">
            Results truncated
          </span>
        )}
      </div>

      <div className="overflow-x-auto">
        <table className="w-full min-w-max text-sm">
          <thead className="bg-slate-50">
            <tr>
              {columns.map((column) => (
                <th
                  key={column}
                  className="whitespace-nowrap border-b border-slate-200 px-5 py-3 text-left font-semibold text-slate-600"
                >
                  {formatColumnName(column)}
                </th>
              ))}
            </tr>
          </thead>

          <tbody>
            {rows.map((row, rowIndex) => (
              <tr
                key={rowIndex}
                className="transition hover:bg-slate-50"
              >
                {columns.map((column) => (
                  <td
                    key={column}
                    className="whitespace-nowrap border-b border-slate-100 px-5 py-3 text-slate-700"
                  >
                    {row[column] === null
                      ? "—"
                      : String(row[column])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default ResultsTable;