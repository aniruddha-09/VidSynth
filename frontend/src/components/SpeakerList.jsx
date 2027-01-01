import { useEffect, useState } from "react";
import { getSpeakers } from "../utils/api";
import { formatTime } from "../utils/format";

const SPEAKER_COLORS = [
  "bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-300",
  "bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-300",
  "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300",
  "bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300",
  "bg-rose-100 text-rose-800 dark:bg-rose-900/40 dark:text-rose-300",
  "bg-cyan-100 text-cyan-800 dark:bg-cyan-900/40 dark:text-cyan-300",
];

export default function SpeakerList({ jobId }) {
  const [speakers, setSpeakers] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getSpeakers(jobId)
      .then((data) => setSpeakers(data.speakers || []))
      .catch(() => setSpeakers(null))
      .finally(() => setLoading(false));
  }, [jobId]);

  if (loading) return <p className="text-sm text-gray-500 p-4">Loading speakers…</p>;
  if (!speakers?.length) return null;

  const uniqueSpeakers = [...new Set(speakers.map((s) => s.speaker))];

  return (
    <div className="card p-4 space-y-3">
      <h3 className="font-medium text-sm">
        Speaker Diarization · {uniqueSpeakers.length} speaker{uniqueSpeakers.length !== 1 ? "s" : ""}
      </h3>

      <div className="space-y-1.5 max-h-64 overflow-y-auto">
        {speakers.map((seg, i) => {
          const idx = uniqueSpeakers.indexOf(seg.speaker);
          return (
            <div key={i} className="flex items-start gap-2 text-sm">
              <span
                className={`shrink-0 px-2 py-0.5 rounded text-xs font-medium ${SPEAKER_COLORS[idx % SPEAKER_COLORS.length]}`}
              >
                {seg.speaker}
              </span>
              <span className="text-xs text-gray-500 font-mono whitespace-nowrap pt-0.5">
                {formatTime(seg.start)}–{formatTime(seg.end)}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
