import {
  ArrowDownToLine,
  ArrowUpRight,
  BookOpen,
  FileStack,
  Fingerprint,
  Radio,
  Terminal,
} from "lucide-react";

export function Documentation() {
  return (
    <main id="content" className="docs">
      <div className="crumb">
        <BookOpen size={15} /> Workspace <i>/</i> Documentation
      </div>
      <div className="doc-head">
        <p className="kicker">OPERATOR GUIDE</p>
        <h1>Documentation</h1>
        <p>
          How AUTHOSEC turns activity on one Linux host into evidence you can
          investigate.
        </p>
        <div className="byline">
          <span className="avatar">N</span> Created by <strong>Nuran</strong>
        </div>
      </div>
      <div className="doc-grid">
        <article className="guide">
          <h2>
            <Terminal />
            What AUTHOSEC does
          </h2>
          <p>
            AUTHOSEC is a local monitoring console for Linux. It collects SSH
            login events and records changes to files in a watched directory.
            Use it to examine a sequence of failed sign-ins or check when a
            configuration file changed. Response actions are manual.
          </p>
          <h2>
            <Fingerprint />
            Investigate an SSH alert
          </h2>
          <p>
            The collector reads the system journal. The failed-login rule groups
            failures by host and source IP. Five failures within 60 seconds can
            create an alert with five ordered evidence records. Replaying the
            same events preserves the stored alert.
          </p>
          <p>
            Open an alert ID under SSH alerts. Compare UTC timestamps,
            usernames, source addresses, ports, authentication methods and
            outcomes. An alert points to activity worth reviewing. It does not
            establish who initiated it.
          </p>
          <h2>
            <FileStack />
            Read file integrity events
          </h2>
          <p>
            The file monitor compares regular files with their saved SHA-256
            baseline. The user timer schedules its next check about 30 seconds
            after the previous check finishes. Between scans, short-lived
            changes can go unobserved.
          </p>
          <dl className="event-defs">
            <dt>Added</dt>
            <dd>A file appeared since the previous recorded state.</dd>
            <dt>Modified</dt>
            <dd>A file’s contents changed.</dd>
            <dt>Removed</dt>
            <dd>A previously present file is missing.</dd>
            <dt>Restored</dt>
            <dd>
              The path returned to its baseline state. This includes removing a
              file originally absent from the baseline.
            </dd>
          </dl>
          <h2>
            <Radio />
            Understand the connection
          </h2>
          <p>
            PostgreSQL notifies FastAPI when an event is committed. A WebSocket
            tells the console to request fresh records. “Connected” describes
            this notification channel. Check the collector timers separately
            when diagnosing missing data.
          </p>
          <h2>
            <ArrowDownToLine />
            Export evidence
          </h2>
          <p>
            Use Download CSV for the selected alert’s evidence rows. Use Print /
            PDF to open a report for that alert. For local service commands and
            backup instructions, open <code>docs/OPERATOR-GUIDE.md</code> in the
            project.
          </p>
        </article>
        <aside className="doc-aside">
          <p className="kicker">PROJECT</p>
          <h2>AUTHOSEC</h2>
          <dl>
            <dt>Creator</dt>
            <dd>Nuran</dd>
            <dt>Deployment</dt>
            <dd>Local Linux host</dd>
            <dt>Storage</dt>
            <dd>PostgreSQL</dd>
            <dt>Interface</dt>
            <dd>React + TypeScript</dd>
          </dl>
          <a className="text-link" href="#monitor">
            Return to monitor <ArrowUpRight size={16} />
          </a>
        </aside>
      </div>
    </main>
  );
}
