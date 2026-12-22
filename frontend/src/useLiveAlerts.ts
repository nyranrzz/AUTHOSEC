import { useEffect, useState, type Dispatch, type SetStateAction } from "react"

export function useLiveAlerts(refresh: Dispatch<SetStateAction<number>>) {
  const [fimRevision, setFimRevision] = useState(0)
  const [status, setStatus] = useState("Connecting")
  useEffect(() => {
    let stopped = false
    let socket: WebSocket
    let retry: number | undefined
    let batch: number | undefined
    const pending = new Set<string>()
    let delay = 1000
    function connect() {
      if (stopped) return
      const scheme = location.protocol === "https:" ? "wss:" : "ws:"
      socket = new WebSocket(scheme + "//" + location.host + "/ws/alerts")
      socket.onmessage = ({ data }) => {
        if (stopped) return
        if (data === "ready") {
          delay = 1000
          setStatus("Connected")
          refresh(value => value + 1)
          setFimRevision(value => value + 1)
        } else if (data === "changed" || data === "fim_changed") {
          pending.add(data)
          if (batch !== undefined) return
          batch = window.setTimeout(() => {
            batch = undefined
            if (pending.has("changed")) refresh(value => value + 1)
            if (pending.has("fim_changed")) setFimRevision(value => value + 1)
            pending.clear()
          }, 150)
        }
      }
      socket.onclose = () => {
        if (stopped) return
        setStatus("Reconnecting")
        retry = window.setTimeout(connect, delay)
        delay = Math.min(delay * 2, 10000)
      }
    }
    connect()
    return () => {
      stopped = true
      window.clearTimeout(retry)
      window.clearTimeout(batch)
      socket.close()
    }
  }, [refresh])
  return { status, fimRevision }
}
