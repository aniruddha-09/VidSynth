import { useState } from "react";
import UploadZone from "../components/UploadZone";
import JobList from "../components/JobList";
import YouTubeInput from "../components/YouTubeInput";
import BatchUpload from "../components/BatchUpload";

const INPUT_MODES = [
  { id: "upload", label: "Upload" },
  { id: "youtube", label: "YouTube URL" },
  { id: "batch", label: "Batch" },
];

export default function HomePage() {
  const [mode, setMode] = useState("upload");

  return (
    <div className="max-w-2xl mx-auto space-y-8">
      {/* Hero */}
      <div className="text-center space-y-2">
        <h1 className="text-3xl font-bold">AI Video Summarizer</h1>
        <p className="text-gray-500">
          Upload a video, paste a YouTube URL, or batch-process multiple files —
          get instant transcription, chapters, sentiment analysis, and AI summaries.
        </p>
      </div>

      {/* Mode toggle */}
      <div className="flex gap-1 p-1 bg-gray-100 dark:bg-gray-800 rounded-lg w-fit mx-auto">
        {INPUT_MODES.map((m) => (
          <button
            key={m.id}
            onClick={() => setMode(m.id)}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-all ${
              mode === m.id
                ? "bg-white dark:bg-gray-900 shadow-sm text-primary-600"
                : "text-gray-600 dark:text-gray-400 hover:text-gray-900"
            }`}
          >
            {m.label}
          </button>
        ))}
      </div>

      {mode === "upload" && <UploadZone />}
      {mode === "youtube" && <YouTubeInput />}
      {mode === "batch" && <BatchUpload />}

      <JobList />
    </div>
  );
}
