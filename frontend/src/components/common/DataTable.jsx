import { Link, useNavigate } from "react-router-dom";
import { cn } from "@/lib/utils";

const HEAD = "px-2 py-3 text-left text-label font-medium text-mute lg:px-4";

export const DataTable = ({ columns, rows, rowKey, rowHref, onRowClick, isSelected, rowTestId, cardTestId, testId }) => {
  const navigate = useNavigate();
  const [first, ...rest] = columns;
  return (
    <div data-testid={testId}>
      <div className="hidden overflow-x-auto sm:block">
      <table className="w-full border-collapse">
        <thead>
          <tr>{columns.map((c) => <th key={c.key} scope="col" className={cn(HEAD, c.align === "right" && "text-right")}>{c.label}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr
              key={rowKey(row)}
              data-testid={rowTestId?.(row)}
              onClick={rowHref ? () => navigate(rowHref(row)) : onRowClick ? () => onRowClick(row) : undefined}
              aria-selected={isSelected ? isSelected(row) : undefined}
              className={cn("border-t", (rowHref || onRowClick) && "cursor-pointer transition-colors hover:bg-surface", isSelected?.(row) && "bg-surface")}
            >
              {columns.map((c, i) => (
                <td key={c.key} className={cn("px-2 py-4 align-middle text-small text-ink lg:px-4", c.align === "right" && "text-right")}>
                  {i === 0 && rowHref ? <Link to={rowHref(row)} className="font-medium text-ink hover:underline" onClick={(e) => e.stopPropagation()}>{c.render(row)}</Link>
                    : i === 0 && onRowClick ? <button type="button" className="text-left font-medium text-ink hover:underline" onClick={(e) => { e.stopPropagation(); onRowClick(row); }}>{c.render(row)}</button> : c.render(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      </div>
      <ul className="space-y-3 sm:hidden">
        {rows.map((row) => {
          const body = (
            <>
              <div className="text-body font-medium text-ink">{first.render(row)}</div>
              <dl className="mt-3 space-y-2">
                {rest.map((c) => (
                  <div key={c.key} className="flex items-center justify-between gap-4">
                    <dt className="text-label text-mute">{c.label}</dt>
                    <dd className="text-right text-small text-ink">{c.render(row)}</dd>
                  </div>
                ))}
              </dl>
            </>
          );
          return (
            <li key={rowKey(row)} data-testid={cardTestId?.(row)} className="rounded-card border bg-white">
              {rowHref ? <Link to={rowHref(row)} className="block p-4 transition-colors hover:bg-surface">{body}</Link>
                : onRowClick ? <button type="button" onClick={() => onRowClick(row)} className={cn("block w-full rounded-card p-4 text-left transition-colors hover:bg-surface", isSelected?.(row) && "bg-surface")}>{body}</button> : <div className="p-4">{body}</div>}
            </li>
          );
        })}
      </ul>
    </div>
  );
};
