import { useEffect, useState } from "react";
import { getSentiment } from "../utils/api";
import { formatTime } from "../utils/format";

const COLORS = {
  positive: "#22c55e",
  neutral: "#94a3b8",
  negative: "#ef4444",
};

export default function SentimentChart({ jobId }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getSentiment(jobId)
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, [jobId]);

  if (loading) return <p className="text-sm text-gray-500 p-4">Loading sentiment…</p>;
  if (!data?.segments?.length) return null;

  const { segments, summary } = data;
  const maxScore = Math.max(...segments.map((s) => s.score), 0.01);

  return (
    <div className="card p-4 space-y-4">
      <h3 className="font-medium text-sm">Sentiment Timeline</h3>

      {summary && (
        <div className="flex gap-3 text-xs">
          {["positive", "neutral", "negative"].map((label) => (
            <div key={label} className="flex items-center gap-1.5">
              <span
                className="w-2.5 h-2.5 rounded-full"
                style={{ backgroundColor: COLORS[label] }}
              />
              <span className="capitalize">{label}</span>
              <span className="font-mono text-gray-500">
                {Math.round((summary[`${label}_ratio`] || 0) * 100)}%
              </span>
            </div>
          ))}
        </div>
      )}

      <div className="flex items-end gap-0.5 h-24">
        {segments.map((seg, i) => {
          const height = Math.max((seg.score / maxScore) * 100, 4);
          return (
            <div
              key={i}
              className="flex-1 min-w-[2px] rounded-t group relative cursor-default"
              style={{
                height: `${height}%`,
                backgroundColor: COLORS[seg.label] || COLORS.neutral,
              }}
            >
              <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-1 px-2 py-1 bg-gray-900 text-white text-xs rounded opacity-0 group-hover:opacity-100 pointer-events-none whitespace-nowrap z-10">
                {formatTime(seg.start)} — {seg.label} ({Math.round(seg.score * 100)}%)
              </div>
            </div>
          );
        })}
      </div>

      {summary?.average_label && (
        <p className="text-xs text-gray-500">
          Overall: <span className="font-medium capitalize">{summary.average_label}</span>
          {" · "}Score: {summary.average_score?.toFixed(2)}
        </p>
      )}
    </div>
  );
}
