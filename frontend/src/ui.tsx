import {
  ChevronLeft,
  ChevronRight,
  DatabaseZap,
  RefreshCw,
} from "lucide-react";
import type { ReactNode } from "react";

export function timestamp(value: string) {
  return new Date(value).toISOString().slice(0, 19).replace("T", " ");
}
export function TimeCell({ value }: { value: string }) {
  const text = timestamp(value);
  return (
    <time dateTime={value} title={text + " UTC"}>
      {text.slice(0, 10)} <span className="clock">{text.slice(11)}</span>
    </time>
  );
}
export function Refresh({
  action,
  label,
}: {
  action: () => void;
  label: string;
}) {
  return (
    <button
      className="icon-btn"
      aria-label={label}
      title={label}
      onClick={action}
    >
      <RefreshCw size={15} />
    </button>
  );
}
export function State({
  error,
  children,
}: {
  error?: boolean;
  children: ReactNode;
}) {
  return (
    <p
      className={"state" + (error ? " error" : "")}
      role={error ? "alert" : "status"}
    >
      <DatabaseZap size={17} />
      {children}
    </p>
  );
}
export function Pager({
  page,
  prev,
  next,
  hasNext,
}: {
  page: number;
  prev: () => void;
  next: () => void;
  hasNext: boolean;
}) {
  if (page === 1 && !hasNext) return null;
  return (
    <div className="pager">
      <span>Page {page}</span>
      <button disabled={page === 1} onClick={prev}>
        <ChevronLeft size={15} />
        Previous
      </button>
      <button disabled={!hasNext} onClick={next}>
        Next
        <ChevronRight size={15} />
      </button>
    </div>
  );
}
