"use client";

import type { HistogramBin } from "@/types";

interface HistogramProps {
  data: HistogramBin[];
  width?: number;
  height?: number;
  color?: string;
  label?: string;
  night?: boolean;
}

export default function Histogram({
  data,
  width = 500,
  height = 200,
  color = "#6366f1",
  label,
  night = false,
}: HistogramProps) {
  if (!data.length) return null;

  // Barvy os a mřížky podle režimu
  const axisStroke = night ? "#3f3f46" : "#e5e7eb";
  const gridStroke = night ? "#27272a" : "#f3f4f6";
  const tickStroke = night ? "#52525b" : "#9ca3af";
  const tickClass = night ? "fill-zinc-400" : "fill-gray-500";
  const valueClass = night ? "fill-zinc-300" : "fill-gray-600";

  const maxCount = Math.max(...data.map((d) => d.count), 1);
  const padding = { top: 20, right: 20, bottom: 40, left: 45 };
  const chartW = width - padding.left - padding.right;
  const chartH = height - padding.top - padding.bottom;
  const barWidth = chartW / data.length;

  // Y-axis ticks
  const yTicks = [];
  const yStep = Math.max(1, Math.ceil(maxCount / 5));
  for (let i = 0; i <= maxCount; i += yStep) yTicks.push(i);
  if (yTicks[yTicks.length - 1] < maxCount) yTicks.push(maxCount);

  const titleText = label ?? "Histogram";
  const modalIdx = data.reduce(
    (mi, b, i, arr) => (b.count > arr[mi].count ? i : mi),
    0
  );
  const modalBin = data[modalIdx];
  const totalCount = data.reduce((s, b) => s + b.count, 0);
  const descText =
    `Histogram s ${data.length} sloupci, rozsah ` +
    `${data[0].bin_start.toFixed(1)}–${data[data.length - 1].bin_end.toFixed(1)}; ` +
    `modální sloupec ${modalBin.bin_start.toFixed(1)}–${modalBin.bin_end.toFixed(1)} ` +
    `s četností ${modalBin.count} z celkem ${totalCount}.`;

  return (
    <div>
      {label && (
        <p className="text-sm font-medium text-text-secondary mb-2">{label}</p>
      )}
      <svg
        role="img"
        viewBox={`0 0 ${width} ${height}`}
        className="block mx-auto w-full"
        style={{ maxWidth: width }}
      >
        <title>{titleText}</title>
        <desc>{descText}</desc>
        {/* Y axis */}
        <line
          x1={padding.left}
          y1={padding.top}
          x2={padding.left}
          y2={padding.top + chartH}
          stroke={axisStroke}
          strokeWidth={1}
        />
        {yTicks.map((tick) => {
          const y = padding.top + chartH - (tick / maxCount) * chartH;
          return (
            <g key={tick}>
              <line
                x1={padding.left - 4}
                y1={y}
                x2={padding.left}
                y2={y}
                stroke={tickStroke}
                strokeWidth={1}
              />
              <text
                x={padding.left - 8}
                y={y + 4}
                textAnchor="end"
                className={tickClass}
                fontSize={10}
              >
                {tick}
              </text>
              <line
                x1={padding.left}
                y1={y}
                x2={padding.left + chartW}
                y2={y}
                stroke={gridStroke}
                strokeWidth={1}
              />
            </g>
          );
        })}

        {/* Bars */}
        {data.map((bin, i) => {
          const barH = (bin.count / maxCount) * chartH;
          const x = padding.left + i * barWidth;
          const y = padding.top + chartH - barH;
          return (
            <g key={i}>
              <rect
                x={x + 1}
                y={y}
                width={Math.max(barWidth - 2, 1)}
                height={barH}
                fill={color}
                opacity={0.8}
                rx={2}
              />
              {bin.count > 0 && (
                <text
                  x={x + barWidth / 2}
                  y={y - 4}
                  textAnchor="middle"
                  className={valueClass}
                  fontSize={9}
                >
                  {bin.count}
                </text>
              )}
            </g>
          );
        })}

        {/* X axis labels */}
        {data.map((bin, i) => {
          const x = padding.left + i * barWidth + barWidth / 2;
          return (
            <text
              key={i}
              x={x}
              y={padding.top + chartH + 16}
              textAnchor="middle"
              className={tickClass}
              fontSize={9}
            >
              {bin.bin_start.toFixed(1)}
            </text>
          );
        })}

        {/* X axis line */}
        <line
          x1={padding.left}
          y1={padding.top + chartH}
          x2={padding.left + chartW}
          y2={padding.top + chartH}
          stroke={axisStroke}
          strokeWidth={1}
        />
      </svg>
      <div className="sr-only">
        <table>
        <caption>{titleText}</caption>
        <thead>
          <tr>
            <th scope="col">Od</th>
            <th scope="col">Do</th>
            <th scope="col">Četnost</th>
          </tr>
        </thead>
        <tbody>
          {data.map((b, i) => (
            <tr key={i}>
              <td>{b.bin_start.toFixed(2)}</td>
              <td>{b.bin_end.toFixed(2)}</td>
              <td>{b.count}</td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
    </div>
  );
}
