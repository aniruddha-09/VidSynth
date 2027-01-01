import { useEffect, useState, useRef } from "react";
import { useParams, Link } from "react-router-dom";
import {
  FiArrowLeft, FiClock, FiFileText, FiFilm,
  FiMessageCircle, FiActivity, FiCloud, FiUsers,
} from "react-icons/fi";
import useStore from "../hooks/useStore";
import VideoPlayer from "../components/VideoPlayer";
import TranscriptViewer from "../components/TranscriptViewer";
import SummaryPanel from "../components/SummaryPanel";
import SceneGrid from "../components/SceneGrid";
import ExportMenu from "../components/ExportMenu";
import SearchBar from "../components/SearchBar";
import SentimentChart from "../components/SentimentChart";
import WordCloudViz from "../components/WordCloudViz";
import SpeakerList from "../components/SpeakerList";
import ShareButton from "../components/ShareButton";
import { formatTime } from "../utils/format";

const TABS = [
  { id: "summary", label: "Summary", icon: FiFileText },
  { id: "transcript", label: "Transcript", icon: FiClock },
  { id: "scenes", label: "Scenes", icon: FiFilm },
  { id: "sentiment", label: "Sentiment", icon: FiActivity },
  { id: "wordcloud", label: "Words", icon: FiCloud },
  { id: "speakers", label: "Speakers", icon: FiUsers },
];

export default function ResultPage() {
  const { jobId } = useParams();
  const { activeJob, activeResult, selectJob } = useStore();
  const [activeTab, setActiveTab] = useState("summary");
  const [currentTime, setCurrentTime] = useState(0);
  const playerRef = useRef(null);

  useEffect(() => {
    selectJob(jobId);
  }, [jobId, selectJob]);

  if (!activeJob) {
    return (
      <div className="text-center py-16 text-gray-500">Loading…</div>
    );
  }

  if (activeJob.status === "processing") {
    return (
      <div className="max-w-md mx-auto text-center py-16 space-y-4">
        <div className="w-16 h-16 mx-auto rounded-full bg-primary-100 dark:bg-primary-900 flex items-center justify-center">
          <div className="w-8 h-8 border-2 border-primary-600 border-t-transparent rounded-full animate-spin" />
        </div>
        <h2 className="text-xl font-bold">Processing Video</h2>
        <p className="text-gray-500">{activeJob.current_step || "Starting…"}</p>
        <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
          <div
            className="bg-primary-600 h-2 rounded-full transition-all duration-500"
            style={{ width: `${activeJob.progress}%` }}
          />
        </div>
        <p className="text-sm text-gray-500">{Math.round(activeJob.progress)}%</p>
      </div>
    );
  }

  if (activeJob.status === "failed") {
    return (
      <div className="max-w-md mx-auto text-center py-16 space-y-4">
        <h2 className="text-xl font-bold text-red-500">Processing Failed</h2>
        <p className="text-gray-500">{activeJob.error_message}</p>
        <Link to="/" className="btn-primary inline-block">
          Back to Home
        </Link>
      </div>
    );
  }

  if (!activeResult) {
    return (
      <div className="text-center py-16 text-gray-500">Loading result…</div>
    );
  }

  const stats = [
    { label: "Duration", value: formatTime(activeResult.duration_seconds) },
    { label: "Words", value: activeResult.word_count.toLocaleString() },
    { label: "Scenes", value: activeResult.scenes.length },
    { label: "Chapters", value: activeResult.chapters.length },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Link
            to="/"
            className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          >
            <FiArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="text-xl font-bold">{activeJob.filename}</h1>
            <div className="flex gap-4 text-sm text-gray-500 mt-1">
              {stats.map((s) => (
                <span key={s.label}>
                  {s.label}: <strong>{s.value}</strong>
                </span>
              ))}
            </div>
          </div>
        </div>
        <ShareButton jobId={jobId} />
      </div>

      {/* Tabs */}
      <div className="flex gap-1 p-1 bg-gray-100 dark:bg-gray-800 rounded-lg overflow-x-auto">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`
              flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-all whitespace-nowrap
              ${
                activeTab === tab.id
                  ? "bg-white dark:bg-gray-900 shadow-sm text-primary-600"
                  : "text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200"
              }
            `}
          >
            <tab.icon className="w-4 h-4" />
            {tab.label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main panel */}
        <div className="lg:col-span-2 space-y-6">
          {activeTab === "summary" && (
            <SummaryPanel summary={activeResult.summary} />
          )}

          {activeTab === "transcript" && (
            <TranscriptViewer
              segments={activeResult.transcript.segments}
              currentTime={currentTime}
            />
          )}

          {activeTab === "scenes" && (
            <SceneGrid jobId={jobId} scenes={activeResult.scenes} />
          )}

          {activeTab === "sentiment" && <SentimentChart jobId={jobId} />}
          {activeTab === "wordcloud" && <WordCloudViz jobId={jobId} />}
          {activeTab === "speakers" && <SpeakerList jobId={jobId} />}
        </div>

        {/* Sidebar */}
        <div className="space-y-4">
          <SearchBar jobId={jobId} />

          {/* Chapters quick nav */}
          {activeResult.chapters.length > 0 && (
            <div className="card p-4">
              <h3 className="font-medium text-sm mb-3">Chapters</h3>
              <div className="space-y-1">
                {activeResult.chapters.map((ch, i) => (
                  <div
                    key={i}
                    className="flex items-start gap-2 px-2 py-1.5 rounded text-sm hover:bg-gray-50 dark:hover:bg-gray-800"
                  >
                    <span className="text-xs font-mono text-primary-600 mt-0.5 shrink-0">
                      {formatTime(ch.start_time)}
                    </span>
                    <span className="text-gray-700 dark:text-gray-300">
                      {ch.title}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Export */}
          <ExportMenu jobId={jobId} />

          {/* Language */}
          <div className="card p-4">
            <h3 className="font-medium text-sm mb-2">Detected Language</h3>
            <p className="text-gray-600 dark:text-gray-400 text-sm">
              {activeResult.transcript.language.toUpperCase()}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
