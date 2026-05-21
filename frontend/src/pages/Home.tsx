import React, { useEffect, useState } from "react";
import type { ChannelMapPoint, ChannelMapResponse } from "../types";
import { fetchChannelMap } from "../api/client";
import ChannelMap from "../components/ChannelMap";
import HelpModal from "../components/HelpModal";

/* ------------------------------------------------------------------ styles */

const css: Record<string, React.CSSProperties> = {
  root: {
    display: "flex",
    flexDirection: "column",
    height: "100vh",
    background: "#0d1117",
    color: "#e2e8f0",
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    overflow: "hidden",
  },
  header: {
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    padding: "12px 20px",
    borderBottom: "1px solid #1e293b",
    flexShrink: 0,
  },
  title: { margin: 0, fontSize: 16, fontWeight: 700, color: "#f1f5f9", letterSpacing: 0.2 },
  subtitle: { margin: "2px 0 0", fontSize: 12, color: "#64748b" },
  helpBtn: {
    width: 30,
    height: 30,
    borderRadius: "50%",
    border: "1px solid #334155",
    background: "transparent",
    color: "#94a3b8",
    fontSize: 14,
    fontWeight: 700,
    cursor: "pointer",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    flexShrink: 0,
  },
  mapArea: { flex: 1, position: "relative", minHeight: 0 },
  overlay: {
    position: "absolute",
    inset: 0,
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    flexDirection: "column",
    gap: 12,
    color: "#475569",
    fontSize: 14,
  },
  spinner: {
    width: 28,
    height: 28,
    border: "3px solid #1e293b",
    borderTop: "3px solid #3b82f6",
    borderRadius: "50%",
    animation: "spin 0.8s linear infinite",
  },
  errorBox: {
    background: "#1e0a0a",
    border: "1px solid #7f1d1d",
    borderRadius: 8,
    padding: "14px 20px",
    color: "#fca5a5",
    maxWidth: 460,
    textAlign: "center",
    lineHeight: 1.6,
  },
  channelCard: {
    position: "absolute",
    bottom: 24,
    right: 24,
    width: 260,
    background: "#161b27",
    border: "1px solid #2d3748",
    borderRadius: 10,
    padding: "16px 18px",
    boxShadow: "0 8px 32px rgba(0,0,0,0.4)",
    zIndex: 10,
  },
  cardTitle: { margin: "0 0 4px", fontSize: 14, fontWeight: 600, color: "#f1f5f9" },
  cardHandle: { margin: "0 0 10px", fontSize: 12, color: "#64748b", fontFamily: "monospace" },
  cardRow: { display: "flex", justifyContent: "space-between", fontSize: 12, color: "#94a3b8", marginBottom: 4 },
  cardLink: {
    display: "block",
    marginTop: 12,
    padding: "7px 0",
    background: "#1e3a5f",
    border: "1px solid #2563eb",
    borderRadius: 6,
    color: "#93c5fd",
    fontSize: 12,
    fontWeight: 500,
    textAlign: "center",
    textDecoration: "none",
  },
  closeBtn: {
    position: "absolute",
    top: 10,
    right: 12,
    background: "none",
    border: "none",
    color: "#64748b",
    fontSize: 18,
    cursor: "pointer",
    lineHeight: 1,
    padding: 0,
  },
  metaBar: {
    padding: "4px 20px",
    fontSize: 11,
    color: "#334155",
    borderTop: "1px solid #1e293b",
    flexShrink: 0,
    display: "flex",
    gap: 16,
  },
};

/* ----------------------------------------------------------------- helpers */

function fmt(iso: string | null) {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString("ru-RU", { day: "numeric", month: "short", year: "numeric" });
}

/* ---------------------------------------------------------------- component */

export default function Home() {
  const [data, setData] = useState<ChannelMapResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<ChannelMapPoint | null>(null);
  const [showHelp, setShowHelp] = useState(false);

  useEffect(() => {
    fetchChannelMap()
      .then(setData)
      .catch((e) => {
        const detail = e?.response?.data?.detail;
        setError(detail || e?.message || "Failed to load channel map.");
      })
      .finally(() => setLoading(false));
  }, []);

  const handleSelect = (point: ChannelMapPoint) => {
    setSelected((prev) => (prev?.id === point.id ? null : point));
  };

  return (
    <>
      {/* keyframe for spinner — injected once */}
      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>

      <div style={css.root}>
        {/* ── Header ── */}
        <header style={css.header}>
          <div>
            <h1 style={css.title}>Telegram Channel Map</h1>
            <p style={css.subtitle}>Semantic map of tracked channels based on recent posts</p>
          </div>
          <button style={css.helpBtn} onClick={() => setShowHelp(true)} title="How it works">
            ?
          </button>
        </header>

        {/* ── Map area ── */}
        <div style={css.mapArea}>
          {loading && (
            <div style={css.overlay}>
              <div style={css.spinner} />
              <span>Loading channel map…</span>
            </div>
          )}

          {!loading && error && (
            <div style={css.overlay}>
              <div style={css.errorBox}>
                <strong>Map not ready</strong>
                <br />
                {error}
              </div>
            </div>
          )}

          {!loading && data && (
            <ChannelMap
              points={data.points}
              selectedId={selected?.id ?? null}
              onSelect={handleSelect}
            />
          )}

          {/* ── Channel card ── */}
          {selected && (
            <div style={css.channelCard}>
              <button style={css.closeBtn} onClick={() => setSelected(null)} aria-label="Close">
                ×
              </button>
              <p style={css.cardTitle}>{selected.title}</p>
              <p style={css.cardHandle}>@{selected.handle}</p>
              <div style={css.cardRow}>
                <span>Posts used</span>
                <span>{selected.posts_count}</span>
              </div>
              <div style={css.cardRow}>
                <span>Last post</span>
                <span>{fmt(selected.last_post_at)}</span>
              </div>
              <a href={selected.url} target="_blank" rel="noopener noreferrer" style={css.cardLink}>
                Open in Telegram ↗
              </a>
            </div>
          )}
        </div>

        {/* ── Meta bar ── */}
        {data && (
          <div style={css.metaBar}>
            <span>{data.meta.channels_count} channels</span>
            <span>model: {data.meta.embedding_model.split("/").pop()}</span>
            <span>projection: {data.meta.projection}</span>
            <span>generated: {fmt(data.meta.generated_at)}</span>
          </div>
        )}
      </div>

      {showHelp && <HelpModal onClose={() => setShowHelp(false)} />}
    </>
  );
}
