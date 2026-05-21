import React, { useMemo } from "react";
import createPlotlyComponent from "react-plotly.js/factory";
import Plotly from "plotly.js-dist-min";
import type { ChannelMapPoint } from "../types";

// Use the minimised Plotly bundle to keep the page lightweight.
const Plot = createPlotlyComponent(Plotly as any);

interface Props {
  points: ChannelMapPoint[];
  selectedId: string | null;
  onSelect: (point: ChannelMapPoint) => void;
}

const BG = "#0d1117";
const MARKER_DEFAULT = "#3b82f6";
const MARKER_SELECTED = "#f59e0b";
const LABEL_COLOR = "#94a3b8";
const HOVER_BG = "#1e293b";

export default function ChannelMap({ points, selectedId, onSelect }: Props) {
  const { markerColors, markerSizes, markerOpacity } = useMemo(
    () => ({
      markerColors: points.map((p) => (p.id === selectedId ? MARKER_SELECTED : MARKER_DEFAULT)),
      markerSizes: points.map((p) => (p.id === selectedId ? 18 : 13)),
      markerOpacity: points.map((p) => (p.id === selectedId ? 1 : 0.85)),
    }),
    [points, selectedId]
  );

  const data: Plotly.Data[] = [
    {
      type: "scatter",
      mode: "markers+text",
      x: points.map((p) => p.x),
      y: points.map((p) => p.y),
      text: points.map((p) => `@${p.handle}`),
      textposition: "top center",
      textfont: { color: LABEL_COLOR, size: 10, family: "monospace" },
      marker: {
        size: markerSizes,
        color: markerColors,
        opacity: markerOpacity,
        line: { color: "#1e293b", width: 1.5 },
      },
      // Hover template shown by Plotly on hover.
      hovertemplate:
        "<b>%{customdata[0]}</b><br>" +
        "@%{customdata[1]}<br>" +
        "Posts: %{customdata[2]}<extra></extra>",
      customdata: points.map((p) => [p.title, p.handle, p.posts_count]),
      hoverlabel: {
        bgcolor: HOVER_BG,
        bordercolor: "#334155",
        font: { color: "#e2e8f0", size: 12 },
      },
    } as any,
  ];

  const layout: Partial<Plotly.Layout> = {
    paper_bgcolor: BG,
    plot_bgcolor: BG,
    font: { color: "#e2e8f0", family: "-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" },
    dragmode: "pan",
    xaxis: { visible: false, zeroline: false, showgrid: false, fixedrange: false } as any,
    yaxis: { visible: false, zeroline: false, showgrid: false, fixedrange: false } as any,
    showlegend: false,
    margin: { l: 40, r: 40, t: 40, b: 40 },
    autosize: true,
    hovermode: "closest",
  };

  const config: Partial<Plotly.Config> = {
    scrollZoom: true,
    displayModeBar: false,
    responsive: true,
    doubleClick: "reset",
  };

  return (
    <Plot
      data={data}
      layout={layout}
      config={config}
      style={{ width: "100%", height: "100%" }}
      useResizeHandler
      onClick={(event: any) => {
        const pt = event.points?.[0];
        if (pt !== undefined && pt.pointIndex !== undefined) {
          onSelect(points[pt.pointIndex]);
        }
      }}
    />
  );
}
