import { useMemo } from "react";
import { Euler, TorusKnotGeometry, Vector3 } from "three";

// A stationary, projected wire sculpture. No animation loop or GPU context.
function projectContours() {
  const rings = 150,
    sides = 16;
  const geometry = new TorusKnotGeometry(1.05, 0.25, rings, sides, 2, 3);
  const vertices = geometry.getAttribute("position");
  const rotation = new Euler(0.25, -0.41, -0.3);
  const point = new Vector3();
  function coord(ring: number, side: number) {
    point
      .fromBufferAttribute(vertices, ring * (sides + 1) + side)
      .applyEuler(rotation);
    const scale = (63 * 5) / (5 - point.z);
    return (
      (215 + point.x * scale).toFixed(1) +
      "," +
      (117 - point.y * scale).toFixed(1)
    );
  }
  const cross = Array.from(
    { length: rings },
    (_, r) =>
      "M" +
      Array.from({ length: sides }, (_, s) => coord(r, s)).join("L") +
      "Z",
  );
  const long = Array.from(
    { length: sides },
    (_, s) =>
      "M" + Array.from({ length: rings + 1 }, (_, r) => coord(r, s)).join("L"),
  );
  geometry.dispose();
  return { cross, long };
}
export function SignalField() {
  const paths = useMemo(projectContours, []);
  return (
    <svg
      className="signal"
      viewBox="0 0 430 230"
      aria-hidden="true"
      focusable="false"
    >
      <defs>
        <linearGradient id="wire" x1="0" x2="1" y1="0" y2=".7">
          <stop stopColor="#57b99b" />
          <stop offset=".48" stopColor="#d3fd80" />
          <stop offset="1" stopColor="#68d6a7" />
        </linearGradient>
      </defs>
      <g fill="none" stroke="url(#wire)" strokeWidth=".62">
        {paths.cross.map((d, i) => (
          <path key={i} d={d} opacity=".49" />
        ))}
        {paths.long.map((d, i) => (
          <path key={i} d={d} opacity=".65" />
        ))}
      </g>
    </svg>
  );
}
