import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowDownToLine,
  ArrowUpRight,
  BookOpen,
  Clock3,
  Crosshair,
  Fingerprint,
  Layers3,
  Monitor,
  Printer,
  ShieldAlert,
  Slash,
  X,
} from "lucide-react";
import "@fontsource-variable/manrope";
import "@fontsource/ibm-plex-mono/latin-400.css";
import { useLiveAlerts } from "./useLiveAlerts";
import { exportAlertCsv, printAlert, type Alert } from "./alertReport";
import { FimHistory } from "./FimHistory";
import { Documentation } from "./Documentation";
import { SignalField } from "./SignalField";
import { useApi } from "./useApi";
import { Pager, Refresh, State, TimeCell, timestamp } from "./ui";
import "./style.css";

const pageSize = 20;
function Brand() {
  return (
    <a href="#monitor" aria-label="AUTHOSEC monitor" className="brand">
      <img src="/authosec-mark.svg" alt="" width="33" height="33" />
      AUTHOSEC
    </a>
  );
}

function Evidence({
  id,
  close,
  revision,
}: {
  id: number;
  close: () => void;
  revision: number;
}) {
  const result = useApi<Alert>("/api/v1/alerts/" + id, revision);
  return (
    <section
      id="evidence"
      className="panel detail"
      aria-labelledby="detail-title"
    >
      <div className="panel-head">
        <div className="title-row">
          <span className="icon-tile amber">
            <Fingerprint />
          </span>
          <h2 id="detail-title">Alert #{id} evidence</h2>
        </div>
        <div className="report-actions tools">
          {result.state === "ready" && (
            <>
              <button onClick={() => exportAlertCsv(result.data)}>
                <ArrowDownToLine size={16} />
                Download CSV
              </button>
              <button
                onClick={(e) =>
                  printAlert(e.currentTarget.closest("section")!, id)
                }
              >
                <Printer size={16} />
                Print / PDF
              </button>
            </>
          )}
          <button
            className="icon-btn"
            aria-label="Close evidence"
            onClick={close}
          >
            <X size={16} />
          </button>
        </div>
      </div>
      {result.state === "loading" && <State>Loading evidence…</State>}
      {result.state === "failed" && (
        <State error>Could not load evidence ({result.message}).</State>
      )}
      {result.state === "ready" && (
        <>
          <div className="facts">
            {[
              ["Rule", result.data.rule_id],
              ["Host", result.data.host],
              ["Source IP", result.data.source_ip],
              ["Triggered (UTC)", timestamp(result.data.triggered_at)],
              ["Events", result.data.evidence.length],
            ].map(([label, v]) => (
              <div key={label}>
                <small>{label}</small>
                <span>{v}</span>
              </div>
            ))}
          </div>
          <div className="scroll" tabIndex={0} aria-label="Evidence table">
            <table>
              <thead>
                <tr>
                  {[
                    "Time (UTC)",
                    "User",
                    "Source IP",
                    "Port",
                    "Method",
                    "Outcome",
                  ].map((k) => (
                    <th key={k}>{k}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.data.evidence.map((e, i) => (
                  <tr key={i}>
                    <td>
                      <TimeCell value={e.timestamp_utc} />
                    </td>
                    <td>{e.username ?? "—"}</td>
                    <td>{e.source_ip}</td>
                    <td>{e.source_port ?? "—"}</td>
                    <td>{e.method}</td>
                    <td>
                      <span
                        className={
                          "event " +
                          (e.outcome === "failure" ? "removed" : "added")
                        }
                      >
                        {e.outcome}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}

function DetectionRule() {
  return (
    <aside className="rule-card">
      <div className="rule-kicker">
        <Crosshair size={15} />
        DETECTION RULE
      </div>
      <h2>Failed login burst</h2>
      <p>Repeated SSH failures from one source IP on the same host.</p>
      <div className="threshold">
        <div>
          <strong>5</strong>
          <span>failures</span>
        </div>
        <Slash size={28} />
        <div>
          <strong>
            60<span>s</span>
          </strong>
          <span>window</span>
        </div>
      </div>
      <code>ssh.failed_login_burst.v1</code>
    </aside>
  );
}

function MonitorView({
  revision,
  refresh,
  fimRevision,
}: {
  revision: number;
  refresh: () => void;
  fimRevision: number;
}) {
  const [offset, setOffset] = useState(0);
  const [selected, select] = useState<number | null>(null);
  const result = useApi<Alert[]>(
    "/api/v1/alerts?limit=" + (pageSize + 1) + "&offset=" + offset,
    revision,
  );
  const rows = result.state === "ready" ? result.data.slice(0, pageSize) : [];
  function page(n: number) {
    select(null);
    setOffset(n);
  }
  function openEvidence(id: number) {
    select(id);
    requestAnimationFrame(() =>
      document.getElementById("evidence")?.scrollIntoView({ block: "nearest" }),
    );
  }
  return (
    <main id="content">
      <div className="crumb">
        <Monitor size={15} /> Workspace <i>/</i> Monitor
      </div>
      <section className="hero" aria-labelledby="overview">
        <div className="hero-copy">
          <p className="kicker">
            <span className="tick" /> HOST MONITORING
          </p>
          <h1 id="overview">Security overview</h1>
          <p>
            Investigate SSH alerts and track file changes on your Linux host.
          </p>
          <div className="hero-meta">
            <span>
              <Layers3 size={14} /> Local workspace
            </span>
            <span>
              <Clock3 size={14} /> UTC timestamps
            </span>
          </div>
        </div>
        <div className="hero-art">
          <SignalField />
        </div>
      </section>
      <div className="monitor-grid">
        <section className="panel alerts" aria-labelledby="alerts-title">
          <div className="panel-head">
            <div className="title-row">
              <span className="icon-tile">
                <ShieldAlert />
              </span>
              <h2 id="alerts-title">SSH alerts</h2>
            </div>
            <Refresh action={refresh} label="Refresh SSH alerts" />
          </div>
          {result.state === "loading" && <State>Loading SSH alerts…</State>}
          {result.state === "failed" && (
            <State error>Could not load alerts ({result.message}).</State>
          )}
          {result.state === "ready" &&
            (rows.length ? (
              <div
                className="scroll"
                tabIndex={0}
                aria-label="SSH alerts table"
              >
                <table>
                  <thead>
                    <tr>
                      {["Alert ID", "Host", "Source IP", "Triggered (UTC)"].map(
                        (k) => (
                          <th key={k}>{k}</th>
                        ),
                      )}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((a) => (
                      <tr
                        key={a.id}
                        className={a.id === selected ? "selected" : ""}
                      >
                        <td>
                          <button
                            className="alert-id"
                            aria-label={"Open alert " + a.id}
                            aria-pressed={a.id === selected}
                            onClick={() => openEvidence(a.id)}
                          >
                            #{a.id} <ArrowUpRight size={13} />
                          </button>
                        </td>
                        <td>{a.host}</td>
                        <td>{a.source_ip}</td>
                        <td>
                          <TimeCell value={a.triggered_at} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <State>No SSH alerts on this page.</State>
            ))}
          <Pager
            page={1 + offset / pageSize}
            prev={() => page(offset - pageSize)}
            next={() => page(offset + pageSize)}
            hasNext={result.state === "ready" && result.data.length > pageSize}
          />
        </section>
        <DetectionRule />
      </div>
      {selected !== null && (
        <Evidence
          id={selected}
          close={() => select(null)}
          revision={revision}
        />
      )}
      <FimHistory liveRevision={fimRevision} />
    </main>
  );
}

function App() {
  const [docs, setDocs] = useState(location.hash === "#documentation");
  const [revision, setRevision] = useState(0);
  const { status, fimRevision } = useLiveAlerts(setRevision);
  useEffect(() => {
    const navigate = () => {
      setDocs(location.hash === "#documentation");
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", navigate);
    return () => window.removeEventListener("hashchange", navigate);
  }, []);
  useEffect(() => {
    document.title = (docs ? "Documentation" : "Monitor") + " · AUTHOSEC";
  }, [docs]);
  return (
    <>
      <a
        className="skip"
        href="#content"
        onClick={(e) => {
          e.preventDefault();
          const main = document.querySelector("main");
          main?.setAttribute("tabindex", "-1");
          main?.focus();
        }}
      >
        Skip to content
      </a>
      <header className="top">
        <div className="bar">
          <Brand />
          <nav aria-label="Main navigation">
            <a aria-current={!docs ? "page" : undefined} href="#monitor">
              <Activity size={16} />
              Monitor
            </a>
            <a aria-current={docs ? "page" : undefined} href="#documentation">
              <BookOpen size={16} />
              Documentation
            </a>
          </nav>
          <span
            className={
              "live " + (status === "Connected" ? "online" : "waiting")
            }
            role="status"
          >
            <span />
            {status}
          </span>
        </div>
      </header>
      {docs ? (
        <Documentation />
      ) : (
        <MonitorView
          revision={revision}
          refresh={() => setRevision((r) => r + 1)}
          fimRevision={fimRevision}
        />
      )}
      <footer>
        <span>
          AUTHOSEC <i>/</i> Linux security monitor
        </span>
        <span>
          Created by <b>Nuran</b>
        </span>
      </footer>
    </>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
