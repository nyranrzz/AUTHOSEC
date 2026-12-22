import { test } from "node:test"
import assert from "node:assert/strict"
import { exportAlertCsv, printAlert } from "../.test-build/alertReport.js"

test("CSV preserves five ordered records, quotes and spreadsheet-safe text", async t => {
  const link = { click: t.mock.fn(), remove: t.mock.fn() }
  globalThis.document = { createElement: () => link, body: { append() {} } }
  globalThis.window = { setTimeout: t.mock.fn() }
  let file
  t.mock.method(URL, "createObjectURL", blob => { file = blob; return "blob:test" })
  const users = ['a,"b"', "=2+2", "  @demo", null, "Nərgiz"]
  const ip = "192.0.2.1"
  const time = "2026-12-01T00:00:00Z"
  exportAlertCsv({
    id: 24, host: "lab", rule_id: "ssh.failed_login_burst.v1", source_ip: ip,
    triggered_at: time,
    evidence: users.map((username, i) => ({
      username, timestamp_utc: time, source_ip: ip, source_port: 51000 + i,
      method: "password", outcome: "failure"
    }))
  })
  assert.equal(link.download, "authosec-alert-24.csv")
  assert.equal(link.click.mock.callCount(), 1)
  assert.equal(link.remove.mock.callCount(), 1)
  const lines = (await file.text()).trimEnd().split("\r\n")
  assert.equal(lines.length, 6)
  const cells = ['"a,""b"""', `"'=2+2"`, `"'  @demo"`, '""', '"Nərgiz"']
  for (const [i, cell] of cells.entries()) {
    assert.ok(lines[i+1].endsWith(`,${cell},"${ip}","${51000+i}","password","failure"`))
  }
})

for (const fails of [false, true]) {
  test(fails ? "print errors restore the dashboard" : "print one snapshot and restore the title", () => {
    let mounted, afterPrint, heading
    const actions = { remove() { this.removed = true } }
    const copy = {
      id: "evidence", removeAttribute(key) { delete this[key] },
      querySelector: selector => selector === ".report-actions" ? actions : null,
      querySelectorAll: () => [], prepend(node) { heading = node.textContent },
      remove() { mounted = undefined }
    }
    globalThis.document = {
      title: "Monitor", body: { append(node) { mounted = node } }, createElement: () => ({})
    }
    globalThis.window = {
      addEventListener(name, fn) { if (name === "afterprint") afterPrint = fn },
      removeEventListener() { afterPrint = undefined },
      print() {
        assert.equal(document.title, "authosec-alert-24")
        assert.equal(mounted, copy)
        assert.equal(copy.id, undefined)
        assert.equal(copy.className, "print-report")
        assert.equal(actions.removed, true)
        assert.match(heading, /AUTHOSEC/)
        if (fails) throw new Error("printer unavailable")
      }
    }
    const run = () => printAlert({ cloneNode: () => copy }, 24)
    if (fails) assert.throws(run, /printer unavailable/)
    else { run(); afterPrint() }
    assert.equal(mounted, undefined)
    assert.equal(document.title, "Monitor")
  })
}
