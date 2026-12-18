import { useMemo, useState } from "react";
import { ArrowDownUp, Download } from "lucide-react";
import { resolveAssetUrl } from "../../api/client";

export interface ColumnDef<T> {
  key: string;
  label: string;
  unit?: string;
  align?: "left" | "right";
  isRowHeader?: boolean;
  isInterpretation?: boolean;
  sortValue?: (row: T) => number | string;
  render: (row: T) => React.ReactNode;
}

interface DataTableProps<T> {
  caption: string;
  rows: T[];
  columns: Array<ColumnDef<T>>;
  exportTable?: string;
  exportLabel?: string;
  responsiveStack?: boolean;
  maxRows?: number;
}

export function DataTable<T>({
  caption,
  rows,
  columns,
  exportTable,
  exportLabel = "Descargar CSV",
  responsiveStack = false,
  maxRows,
}: DataTableProps<T>) {
  const [sortKey, setSortKey] = useState<string | null>(null);
  const [sortAsc, setSortAsc] = useState(true);

  const sortedRows = useMemo(() => {
    const col = columns.find((c) => c.key === sortKey);
    const list = [...rows];
    if (col?.sortValue) {
      const getter = col.sortValue;
      list.sort((a, b) => {
        const va = getter(a);
        const vb = getter(b);
        if (typeof va === "number" && typeof vb === "number") {
          return sortAsc ? va - vb : vb - va;
        }
        return sortAsc
          ? String(va).localeCompare(String(vb), "es")
          : String(vb).localeCompare(String(va), "es");
      });
    }
    return maxRows ? list.slice(0, maxRows) : list;
  }, [rows, columns, sortKey, sortAsc, maxRows]);

  const handleSort = (key: string) => {
    if (sortKey === key) {
      setSortAsc(!sortAsc);
    } else {
      setSortKey(key);
      setSortAsc(true);
    }
  };

  return (
    <div>
      {exportTable ? (
        <div className="table-header-bar">
          <span className="kpi-note">{rows.length} registros</span>
          <a className="btn" href={resolveAssetUrl(`/api/export/${encodeURIComponent(exportTable)}`)}>
            <Download size={14} aria-hidden="true" />
            <span>{exportLabel}</span>
          </a>
        </div>
      ) : null}

      <div
        className="table-wrapper"
        tabIndex={0}
        role="region"
        aria-label={caption}
      >
        <table
          className={`sci-table${responsiveStack ? " responsive-stack" : ""}`}
        >
          <caption>{caption}</caption>
          <thead>
            <tr>
              {columns.map((col) => {
                const isSorted = sortKey === col.key;
                const ariaSort = col.sortValue
                  ? isSorted
                    ? sortAsc
                      ? "ascending"
                      : "descending"
                    : "none"
                  : undefined;
                return (
                  <th
                    key={col.key}
                    scope="col"
                    aria-sort={ariaSort}
                    style={{
                      textAlign: col.align === "right" ? "end" : "start",
                    }}
                  >
                    {col.sortValue ? (
                      <button
                        type="button"
                        onClick={() => handleSort(col.key)}
                        style={{
                          background: "none",
                          border: 0,
                          padding: 0,
                          font: "inherit",
                          color: "inherit",
                          display: "inline-flex",
                          alignItems: "center",
                          gap: "0.25rem",
                          cursor: "pointer",
                        }}
                      >
                        <span>
                          {col.label}
                          {col.unit ? ` (${col.unit})` : ""}
                        </span>
                        <ArrowDownUp size={12} aria-hidden="true" />
                      </button>
                    ) : (
                      <span>
                        {col.label}
                        {col.unit ? ` (${col.unit})` : ""}
                      </span>
                    )}
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {sortedRows.map((row, rIdx) => (
              <tr key={rIdx}>
                {columns.map((col) => {
                  const content = col.render(row);
                  const headerText = col.unit
                    ? `${col.label} (${col.unit})`
                    : col.label;
                  if (col.isRowHeader) {
                    return (
                      <th key={col.key} scope="row">
                        {content}
                      </th>
                    );
                  }
                  return (
                    <td
                      key={col.key}
                      data-label={headerText}
                      className={
                        col.isInterpretation
                          ? "interp-cell"
                          : col.align === "right"
                            ? "num-cell"
                            : undefined
                      }
                    >
                      {content}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
