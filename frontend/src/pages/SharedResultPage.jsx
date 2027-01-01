import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { getSharedResult } from "../utils/api";
import { formatTime } from "../utils/format";
import { FiClock, FiFileText, FiVideo } from "react-icons/fi";

export default function SharedResultPage() {
  const { token } = useParams();
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    getSharedResult(token)
      .then(setResult)
      .catch((err) => setError(err.response?.data?.detail || "Not found"))
      .finally(() => setLoading(false));
  }, [token]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-950">
        <div className="animate-spin w-8 h-8 border-2 border-primary-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-950">
        <div className="text-center">
          <FiVideo className="w-12 h-12 mx-auto mb-3 text-gray-400" />
          <p className="text-gray-500">{error}</p>
        </div>
      </div>
    );
  }

  const r = result;

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 py-8 px-4">
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="text-center space-y-2">
          <h1 className="text-2xl font-bold">{r.filename || "Video Summary"}</h1>
          <div className="flex justify-center gap-4 text-sm text-gray-500">
            {r.duration && (
              <span className="flex items-center gap-1">
                <FiClock className="w-3.5 h-3.5" />
                {formatTime(r.duration)}
              </span>
            )}
            <span className="flex items-center gap-1">
              <FiFileText className="w-3.5 h-3.5" />
              Shared via VidSynth
            </span>
          </div>
        </div>

        {r.summary && (
          <div className="card p-5 space-y-2">
            <h2 className="font-semibold text-sm uppercase text-gray-500">Summary</h2>
            <p className="text-gray-800 dark:text-gray-200 leading-relaxed">{r.summary}</p>
          </div>
        )}

        {r.topics?.length > 0 && (
          <div className="card p-5 space-y-2">
            <h2 className="font-semibold text-sm uppercase text-gray-500">Topics</h2>
            <div className="flex flex-wrap gap-1.5">
              {r.topics.map((t, i) => (
                <span
                  key={i}
                  className="px-2.5 py-1 rounded-full text-xs font-medium bg-primary-100 text-primary-800 dark:bg-primary-900/40 dark:text-primary-300"
                >
                  {t}
                </span>
              ))}
            </div>
          </div>
        )}

        {r.chapters?.length > 0 && (
          <div className="card p-5 space-y-3">
            <h2 className="font-semibold text-sm uppercase text-gray-500">Chapters</h2>
            <div className="space-y-2">
              {r.chapters.map((ch, i) => (
                <div key={i} className="flex items-start gap-3 text-sm">
                  <span className="font-mono text-primary-600 whitespace-nowrap">
                    {formatTime(ch.start)}
                  </span>
                  <div>
                    <p className="font-medium">{ch.title}</p>
                    {ch.summary && (
                      <p className="text-gray-500 text-xs mt-0.5">{ch.summary}</p>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        <p className="text-center text-xs text-gray-400 pt-4">
          Powered by VidSynth — AI Video Summarizer
        </p>
      </div>
    </div>
  );
}
