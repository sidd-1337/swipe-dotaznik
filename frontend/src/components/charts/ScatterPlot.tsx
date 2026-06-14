"use client";

interface ScatterPlotProps {
  data: { x: number; y: number; label?: string }[];
  width?: number;
  height?: number;
  color?: string;
  xLabel?: string;
  yLabel?: string;
  /** Draw the y = x reference line (useful when both axes are the same scale). */
  showIdentity?: boolean;
  night?: boolean;
}

export default function ScatterPlot({
  data,
  width = 500,
  height = 280,
  color,
  xLabel,
  yLabel,
  showIdentity = false,
  night = false,
}: ScatterPlotProps) {
  if (!data.length) return null;

  const axisStroke = night ? "#3f3f46" : "#e5e7eb";
  const gridStroke = night ? "#27272a" : "#f3f4f6";
  const identityStroke = night ? "#52525b" : "#9ca3af";
  const pointHalo = night ? "#16151f" : "white";
  const tickClass = night ? "fill-zinc-400" : "fill-gray-500";
  // Výchozí barva bodů sleduje téma (sjednoceno s histogramy/spojnicemi).
  const pointColor = color ?? (night ? "#818cf8" : "#6366f1");

  const padding = { top: 16, right: 16, bottom: 36, left: 48 };
  const chartW = width - padding.left - padding.right;
  const chartH = height - padding.top - padding.bottom;

  const xs = data.map((d) => d.x);
  const ys = data.map((d) => d.y);
  const xMin = Math.min(...xs);
  const xMax = Math.max(...xs);
  const yMin = Math.min(...ys);
  const yMax = Math.max(...ys);
  const xPad = (xMax - xMin) * 0.05 || 0.5;
  const yPad = (yMax - yMin) * 0.05 || 0.5;
  const xLo = xMin - xPad;
  const xHi = xMax + xPad;
  const yLo = yMin - yPad;
  const yHi = yMax + yPad;
  const xRange = xHi - xLo || 1;
  const yRange = yHi - yLo || 1;

  const toSvg = (x: number, y: number) => ({
    sx: padding.left + ((x - xLo) / xRange) * chartW,
    sy: padding.top + chartH - ((y - yLo) / yRange) * chartH,
  });

  const yTicks: number[] = [];
  for (let i = 0; i <= 5; i++) yTicks.push(yLo + (i * yRange) / 5);
  const xTicks: number[] = [];
  for (let i = 0; i <= 5; i++) xTicks.push(xLo + (i * xRange) / 5);

  const fmt = (v: number) =>
    Math.abs(v) >= 10 ? v.toFixed(0) : v.toFixed(v % 1 === 0 ? 0 : 2);

  const titleText =
    yLabel && xLabel ? `${yLabel} vs ${xLabel}` : yLabel ?? xLabel ?? "Bodový graf";
  const descText =
    `Bodový graf s ${data.length} body. ` +
    `Osa X ${xMin.toFixed(2)}–${xMax.toFixed(2)}; ` +
    `osa Y ${yMin.toFixed(2)}–${yMax.toFixed(2)}` +
    `${showIdentity ? "; zobrazena referenční přímka y = x" : ""}.`;

  return (
    <>
    <svg
      role="img"
      viewBox={`0 0 ${width} ${height}`}
      className="block mx-auto w-full"
      style={{ maxWidth: width }}
    >
      <title>{titleText}</title>
      <desc>{descText}</desc>
      {yTicks.map((tick, i) => {
        const { sy } = toSvg(xLo, tick);
        return (
          <g key={`y-${i}`}>
            <line
              x1={padding.left}
              y1={sy}
              x2={padding.left + chartW}
              y2={sy}
              stroke={gridStroke}
              strokeWidth={1}
            />
            <text
              x={padding.left - 8}
              y={sy + 4}
              textAnchor="end"
              className={tickClass}
              fontSize={10}
            >
              {fmt(tick)}
            </text>
          </g>
        );
      })}

      <line
        x1={padding.left}
        y1={padding.top}
        x2={padding.left}
        y2={padding.top + chartH}
        stroke={axisStroke}
      />
      <line
        x1={padding.left}
        y1={padding.top + chartH}
        x2={padding.left + chartW}
        y2={padding.top + chartH}
        stroke={axisStroke}
      />

      {xTicks.map((tick, i) => {
        const { sx } = toSvg(tick, yLo);
        return (
          <text
            key={`x-${i}`}
            x={sx}
            y={padding.top + chartH + 16}
            textAnchor="middle"
            className={tickClass}
            fontSize={10}
          >
            {fmt(tick)}
          </text>
        );
      })}

      {showIdentity && (() => {
        const lo = Math.max(xLo, yLo);
        const hi = Math.min(xHi, yHi);
        if (hi <= lo) return null;
        const a = toSvg(lo, lo);
        const b = toSvg(hi, hi);
        return (
          <line
            x1={a.sx}
            y1={a.sy}
            x2={b.sx}
            y2={b.sy}
            stroke={identityStroke}
            strokeWidth={1}
            strokeDasharray="4,3"
          />
        );
      })()}

      {data.map((p, i) => {
        const { sx, sy } = toSvg(p.x, p.y);
        return (
          <circle
            key={i}
            cx={sx}
            cy={sy}
            r={4}
            fill={pointColor}
            opacity={0.7}
            stroke={pointHalo}
            strokeWidth={1}
          >
            {p.label && <title>{p.label}</title>}
          </circle>
        );
      })}

      {xLabel && (
        <text
          x={padding.left + chartW / 2}
          y={height - 4}
          textAnchor="middle"
          className={tickClass}
          fontSize={11}
        >
          {xLabel}
        </text>
      )}
      {yLabel && (
        <text
          x={14}
          y={padding.top + chartH / 2}
          textAnchor="middle"
          className={tickClass}
          fontSize={11}
          transform={`rotate(-90, 14, ${padding.top + chartH / 2})`}
        >
          {yLabel}
        </text>
      )}
    </svg>
    <div className="sr-only">
      <table>
      <caption>{titleText}</caption>
      <thead>
        <tr>
          <th scope="col">{xLabel ?? "x"}</th>
          <th scope="col">{yLabel ?? "y"}</th>
          <th scope="col">Popis</th>
        </tr>
      </thead>
      <tbody>
        {data.map((p, i) => (
          <tr key={i}>
            <td>{p.x.toFixed(3)}</td>
            <td>{p.y.toFixed(3)}</td>
            <td>{p.label ?? ""}</td>
          </tr>
        ))}
      </tbody>
      </table>
    </div>
    </>
  );
}
