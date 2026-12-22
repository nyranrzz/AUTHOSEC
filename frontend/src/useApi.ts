import { useEffect, useState } from "react"

type Result<T> =
  | { state: "loading" }
  | { state: "failed"; message: string }
  | { state: "ready"; data: T }

export function useApi<T>(path: string, refresh: number): Result<T> {
  const [result, setResult] = useState<{path: string; refresh: number; value: Result<T>} | null>(null)
  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      try {
        const response = await fetch(path, { signal: controller.signal })
        if (!response.ok) throw new Error("HTTP " + response.status)
        const data = await response.json() as T
        if (!controller.signal.aborted) setResult({ path, refresh, value: { state: "ready", data } })
      } catch (error) {
        if (!controller.signal.aborted) {
          const message = error instanceof Error && /^HTTP [0-9]{3}$/.test(error.message) ? error.message : "Connection unavailable"
          setResult({ path, refresh, value: { state: "failed", message } })
        }
      }
    }
    void load()
    return () => controller.abort()
  }, [path, refresh])
  return result?.path === path && result.refresh === refresh ? result.value : { state: "loading" }
}
