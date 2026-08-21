import { ChevronDown, ChevronRight, Table2 } from "lucide-react";
import { useState } from "react";

const schema = {
  customers: ["id", "name", "city", "signup_date"],
  employees: ["id", "name", "role", "hire_date"],
  products: ["id", "name", "category", "price"],
  orders: [
    "id",
    "customer_id",
    "employee_id",
    "product_id",
    "quantity",
    "total_amount",
    "order_date",
  ],
  payments: ["id", "order_id", "amount", "method", "paid_at"],
};

function SchemaExplorer() {
  const [openTables, setOpenTables] = useState({
    customers: true,
  });

  function toggleTable(table) {
    setOpenTables((previous) => ({
      ...previous,
      [table]: !previous[table],
    }));
  }

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <h2 className="mb-4 flex items-center gap-2 font-semibold text-slate-900 dark:text-white">
        <Table2 size={17} />
        Database Schema
      </h2>

      <div className="space-y-1">
        {Object.entries(schema).map(([table, columns]) => {
          const open = openTables[table];

          return (
            <div key={table}>
              <button
                onClick={() => toggleTable(table)}
                className="flex w-full items-center gap-2 rounded-lg px-2 py-2 text-left text-sm font-medium text-slate-700 transition hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
              >
                {open ? (
                  <ChevronDown size={15} />
                ) : (
                  <ChevronRight size={15} />
                )}

                {table}
              </button>

              {open && (
                <div className="ml-7 border-l border-slate-200 pl-3 dark:border-slate-700">
                  {columns.map((column) => (
                    <div
                      key={column}
                      className="py-1 text-xs text-slate-500 dark:text-slate-400"
                    >
                      {column}
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default SchemaExplorer;