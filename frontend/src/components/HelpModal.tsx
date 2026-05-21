import React, { useEffect } from "react";

interface Props {
  onClose: () => void;
}

export default function HelpModal({ onClose }: Props) {
  // Close on Escape key.
  useEffect(() => {
    const handler = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [onClose]);

  return (
    <div
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(0,0,0,0.65)",
        backdropFilter: "blur(4px)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        zIndex: 100,
      }}
      onClick={onClose}
    >
      <div
        style={{
          background: "#161b27",
          border: "1px solid #2d3748",
          borderRadius: 12,
          padding: "32px 36px",
          maxWidth: 560,
          width: "90%",
          position: "relative",
          color: "#cbd5e1",
          fontSize: 14,
          lineHeight: 1.75,
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <button
          onClick={onClose}
          style={{
            position: "absolute",
            top: 14,
            right: 16,
            background: "none",
            border: "none",
            color: "#64748b",
            fontSize: 20,
            cursor: "pointer",
            lineHeight: 1,
          }}
          aria-label="Close"
        >
          ×
        </button>

        <h2 style={{ margin: "0 0 16px", fontSize: 17, fontWeight: 600, color: "#e2e8f0" }}>
          How the map works
        </h2>

        <p style={{ margin: "0 0 12px" }}>
          Each Telegram channel is represented by a single vector. To build it, we collect the most
          recent posts from the channel, convert each post into a{" "}
          <strong>multilingual text embedding</strong> using{" "}
          <code style={{ background: "#0f1117", padding: "1px 5px", borderRadius: 4, fontSize: 12 }}>
            intfloat/multilingual-e5-small
          </code>
          , and then <strong>average</strong> these post embeddings into one channel embedding.
        </p>

        <p style={{ margin: "0 0 12px" }}>
          Channels with similar language, topics, and framing should have vectors that point in the
          same direction in the high-dimensional space.
        </p>

        <p style={{ margin: "0 0 12px" }}>
          These high-dimensional vectors are projected into 2D using{" "}
          <strong>UMAP with cosine distance</strong>. The map is approximate:{" "}
          <em>nearby points usually mean semantically similar channels</em>, while distant points
          usually mean different content or framing. Axis directions and absolute coordinates have
          no specific meaning.
        </p>

        <p style={{ margin: 0, color: "#64748b", fontSize: 12 }}>
          Tip: scroll to zoom · drag to pan · click a point to see channel details.
        </p>
      </div>
    </div>
  );
}
