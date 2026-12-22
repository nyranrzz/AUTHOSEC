import { useState } from "react";
import { Files } from "lucide-react";
import { useApi } from "./useApi";
import { Pager, Refresh, State, TimeCell } from "./ui";

const kinds = ["ADDED", "MODIFIED", "REMOVED", "RESTORED"] as const;
const pageSize = 20;
type FimEvent = {
  id: number;
  observed_at: string;
  source_host: string;
  root_dir: string;
  relative_path: string;
  kind: (typeof kinds)[number];
};

export function FimHistory({ liveRevision }: { liveRevision: number }) {
  const [kind, setKind] = useState("");
  const [before, setBefore] = useState<number[]>([]);
  const [refresh, setRefresh] = useState(0);
  const query = new URLSearchParams({ limit: String(pageSize + 1) });
  if (kind) query.set("kind", kind);
  if (before.length) query.set("before_id", String(before[before.length - 1]));
  const result = useApi<FimEvent[]>(
    "/api/v1/fim/events?" + query,
    refresh + liveRevision,
  );
  const rows = result.state === "ready" ? result.data.slice(0, pageSize) : [];
  return (
    <section className="panel fim" aria-labelledby="fim-title">
      <div className="panel-head">
        <div className="title-row">
          <span className="icon-tile">
            <Files />
          </span>
          <h2 id="fim-title">File integrity</h2>
        </div>
        <div className="tools">
          <select
            aria-label="Event type"
            value={kind}
            onChange={(e) => {
              setKind(e.target.value);
              setBefore([]);
            }}
          >
            <option value="">All events</option>
            {kinds.map((k) => (
              <option key={k} value={k}>
                {k[0] + k.slice(1).toLowerCase()}
              </option>
            ))}
          </select>
          <Refresh
            label="Refresh file history"
            action={() => {
              setBefore([]);
              setRefresh((r) => r + 1);
            }}
          />
        </div>
      </div>
      {result.state === "loading" && <State>Loading file events…</State>}
      {result.state === "failed" && (
        <State error>Could not load file history ({result.message}).</State>
      )}
      {result.state === "ready" &&
        (rows.length ? (
          <div className="scroll" tabIndex={0} aria-label="File events table">
            <table>
              <thead>
                <tr>
                  {["Event", "File", "Host", "Directory", "Observed (UTC)"].map(
                    (k) => (
                      <th key={k}>{k}</th>
                    ),
                  )}
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.id}>
                    <td>
                      <span className={"event " + row.kind.toLowerCase()}>
                        {row.kind}
                      </span>
                    </td>
                    <td>
                      <bdi>{row.relative_path}</bdi>
                    </td>
                    <td>{row.source_host}</td>
                    <td className="dim">
                      <bdi>{row.root_dir}</bdi>
                    </td>
                    <td>
                      <TimeCell value={row.observed_at} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <State>No file events match this view.</State>
        ))}
      <Pager
        page={before.length + 1}
        prev={() => setBefore(before.slice(0, -1))}
        next={() => setBefore([...before, rows[rows.length - 1].id])}
        hasNext={result.state === "ready" && result.data.length > pageSize}
      />
    </section>
  );
}
