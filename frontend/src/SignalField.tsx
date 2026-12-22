import { lazy, Suspense, useEffect, useState } from "react";

const SecurityCore = lazy(() => import("./SecurityCore"));

export function SignalField() {
  const [animate, setAnimate] = useState(false);
  useEffect(() => {
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setAnimate(!motion.matches && !document.hidden);
    update();
    motion.addEventListener("change", update);
    document.addEventListener("visibilitychange", update);
    return () => {
      motion.removeEventListener("change", update);
      document.removeEventListener("visibilitychange", update);
    };
  }, []);

  const still = <img className="signal" src="/authosec-core.png" alt="" />;
  return animate ? (
    <Suspense fallback={still}><SecurityCore /></Suspense>
  ) : still;
}
