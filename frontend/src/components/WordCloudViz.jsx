import { useEffect, useState } from "react";
import { getWordCloud } from "../utils/api";

export default function WordCloudViz({ jobId }) {
  const [words, setWords] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getWordCloud(jobId)
      .then((data) => setWords(data.words || []))
      .catch(() => setWords(null))
      .finally(() => setLoading(false));
  }, [jobId]);

  if (loading) return <p className="text-sm text-gray-500 p-4">Loading word cloud…</p>;
  if (!words?.length) return null;

  const maxWeight = Math.max(...words.map((w) => w.weight));
  const minSize = 12;
  const maxSize = 36;

  const palette = [
    "#6366f1", "#8b5cf6", "#a855f7", "#ec4899",
    "#14b8a6", "#06b6d4", "#3b82f6", "#f59e0b",
  ];

  return (
    <div className="card p-4 space-y-3">
      <h3 className="font-medium text-sm">Word Cloud</h3>
      <div className="flex flex-wrap gap-x-3 gap-y-1.5 justify-center py-2">
        {words.slice(0, 60).map((w, i) => {
          const size = minSize + (w.weight / maxWeight) * (maxSize - minSize);
          return (
            <span
              key={w.word}
              className="inline-block cursor-default hover:opacity-70 transition-opacity"
              style={{
                fontSize: `${size}px`,
                lineHeight: 1.2,
                color: palette[i % palette.length],
                fontWeight: size > 24 ? 700 : 500,
              }}
              title={`${w.word}: ${w.count} occurrences`}
            >
              {w.word}
            </span>
          );
        })}
      </div>
    </div>
  );
}
