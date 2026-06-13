"use client";

interface LineChartProps {
  data: { x: number; y: number }[];
  width?: number;
  height?: number;
  color?: string;
  xLabel?: string;
  yLabel?: string;
  showArea?: boolean;
  /** Additional line series */
  series?: { data: { x: number; y: number }[]; color: string; label?: string }[];
  night?: boolean;
}

export default function LineChart({
  data,
  width = 500,
  height = 200,
  color = "#6366f1",
  xLabel,
  yLabel,
  showArea = false,
  series,
  night = false,
}: LineChartProps) {
  if (!data.length) return null;

  const axisStroke = night ? "#3f3f46" : "#e5e7eb";
  const gridStroke = night ? "#27272a" : "#f3f4f6";
  const tickClass = night ? "fill-zinc-400" : "fill-gray-500";

  const allData = [
    ...data,
    ...(series?.flatMap((s) => s.data) ?? []),
  ];
  const padding = { top: 20, right: 20, bottom: 40, left: 50 };
  const chartW = width - padding.left - padding.right;
  const chartH = height - padding.top - padding.bottom;

  const xMin = Math.min(...allData.map((d) => d.x));
  const xMax = Math.max(...allData.map((d) => d.x));
  const yMin = Math.min(...allData.map((d) => d.y), 0);
  const yMax = Math.max(...allData.map((d) => d.y), 0.01);
  const xRange = xMax - xMin || 1;
  const yRange = yMax - yMin || 1;

  const toSvg = (x: number, y: number) => ({
    sx: padding.left + ((x - xMin) / xRange) * chartW,
    sy: padding.top + chartH - ((y - yMin) / yRange) * chartH,
  });

  const toPath = (pts: { x: number; y: number }[]) =>
    pts
      .map((p, i) => {
        const { sx, sy } = toSvg(p.x, p.y);
        return `${i === 0 ? "M" : "L"}${sx},${sy}`;
      })
      .join(" ");

  const areaPath = (pts: { x: number; y: number }[]) => {
    const line = toPath(pts);
    const last = toSvg(pts[pts.length - 1].x, yMin);
    const first = toSvg(pts[0].x, yMin);
    return `${line} L${last.sx},${last.sy} L${first.sx},${first.sy} Z`;
  };

  // Y-axis ticks
  const yTicks: number[] = [];
  const yStep = yRange / 5;
  for (let i = 0; i <= 5; i++) yTicks.push(yMin + i * yStep);

  // X-axis ticks
  const xTicks: number[] = [];
  const xStep = xRange / 5;
  for (let i = 0; i <= 5; i++) xTicks.push(xMin + i * xStep);

  const titleText =
    yLabel && xLabel ? `${yLabel} vs ${xLabel}` : yLabel ?? xLabel ?? "Spojnicový graf";
  const firstY = data[0].y;
  const lastY = data[data.length - 1].y;
  const trend =
    lastY > firstY ? "vzestupný" : lastY < firstY ? "sestupný" : "neutrální";
  const descText =
    `Spojnicový graf s ${data.length} body${series && series.length ? ` a ${series.length} doplňkovými sériemi` : ""}; ` +
    `rozsah osy X ${xMin.toFixed(2)}–${xMax.toFixed(2)}; ${trend} trend ` +
    `(od ${firstY.toFixed(2)} po ${lastY.toFixed(2)}).`;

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
      {/* Grid */}
      {yTicks.map((tick, i) => {
        const { sy } = toSvg(0, tick);
        return (
          <g key={i}>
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
              {tick.toFixed(tick % 1 === 0 ? 0 : 2)}
            </text>
          </g>
        );
      })}

      {/* Axes */}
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

      {/* X ticks */}
      {xTicks.map((tick, i) => {
        const { sx } = toSvg(tick, 0);
        return (
          <text
            key={i}
            x={sx}
            y={padding.top + chartH + 16}
            textAnchor="middle"
            className={tickClass}
            fontSize={10}
          >
            {tick.toFixed(tick % 1 === 0 ? 0 : 1)}
          </text>
        );
      })}

      {/* Area */}
      {showArea && (
        <path d={areaPath(data)} fill={color} opacity={0.1} />
      )}

      {/* Main line */}
      <path
        d={toPath(data)}
        fill="none"
        stroke={color}
        strokeWidth={2}
      />

      {/* Additional series */}
      {series?.map((s, idx) => (
        <path
          key={idx}
          d={toPath(s.data)}
          fill="none"
          stroke={s.color}
          strokeWidth={2}
          strokeDasharray={idx % 2 === 0 ? undefined : "5,3"}
        />
      ))}

      {/* Axis labels */}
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
        </tr>
      </thead>
      <tbody>
        {data.map((p, i) => (
          <tr key={i}>
            <td>{p.x.toFixed(3)}</td>
            <td>{p.y.toFixed(3)}</td>
          </tr>
        ))}
      </tbody>
      </table>
    </div>
    </>
  );
}
