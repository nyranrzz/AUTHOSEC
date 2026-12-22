type Evidence = {
  timestamp_utc: string
  username: string | null
  source_ip: string
  source_port: number | null
  method: string
  outcome: string
}
export type Alert = {
  id: number
  rule_id: string
  host: string
  source_ip: string
  triggered_at: string
  evidence: Evidence[]
}

function csvCell(value: string | number | null) {
  const text = String(value ?? "")
  // Spreadsheet applications may interpret log-controlled fields as formulas.
  const literal = /^\s*[=+@-]|^[\t\r\n]/u.test(text) ? "'" + text : text
  return '"' + literal.replaceAll('"', '""') + '"'
}

export function exportAlertCsv(alert: Alert) {
  const columns = ["alert_id", "rule_id", "alert_host", "alert_source_ip", "triggered_at_utc",
    "event_time_utc", "username", "event_source_ip", "source_port", "method", "outcome"]
  const rows = alert.evidence.map(e => [
    alert.id, alert.rule_id, alert.host, alert.source_ip, alert.triggered_at,
    e.timestamp_utc, e.username, e.source_ip, e.source_port, e.method, e.outcome
  ])
  const csv = [columns, ...rows].map(row => row.map(csvCell).join(",")).join("\r\n")
  const url = URL.createObjectURL(new Blob(["\uFEFF", csv, "\r\n"], { type: "text/csv;charset=utf-8" }))
  const link = document.createElement("a")
  link.href = url
  link.download = "authosec-alert-" + alert.id + ".csv"
  document.body.append(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 30_000)
}

export function printAlert(section: HTMLElement, id: number) {
  // Keep a snapshot while live updates continue in the dashboard.
  const report = section.cloneNode(true) as HTMLElement
  report.removeAttribute("id")
  report.className = "print-report"
  report.querySelector(".report-actions")?.remove()
  report.querySelectorAll("[id]").forEach(node => node.removeAttribute("id"))
  report.removeAttribute("aria-labelledby")
  const brand = document.createElement("p")
  brand.textContent = "AUTHOSEC · SSH incident report"
  report.prepend(brand)
  const previousTitle = document.title
  const cleanup = () => {
    report.remove()
    document.title = previousTitle
  }
  document.body.append(report)
  document.title = "authosec-alert-" + id
  window.addEventListener("afterprint", cleanup, { once: true })
  try {
    window.print()
  } catch (error) {
    window.removeEventListener("afterprint", cleanup)
    cleanup()
    throw error
  }
}
