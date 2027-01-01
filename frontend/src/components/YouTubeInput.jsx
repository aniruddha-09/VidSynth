import { useState } from "react";
import { FiLink, FiSend } from "react-icons/fi";
import toast from "react-hot-toast";
import useStore from "../hooks/useStore";

export default function YouTubeInput() {
  const { submitYouTube, uploading } = useStore();
  const [url, setUrl] = useState("");
  const [prompt, setPrompt] = useState("");
  const [showPrompt, setShowPrompt] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!url.trim()) return;

    try {
      await submitYouTube(url.trim(), prompt.trim() || null);
      toast.success("YouTube video queued for processing");
      setUrl("");
      setPrompt("");
    } catch (err) {
      toast.error(err.response?.data?.detail || "Failed to process YouTube URL");
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <div className="flex gap-2">
        <div className="relative flex-1">
          <FiLink className="absolute left-3 top-3 text-gray-400" />
          <input
            type="url"
            placeholder="Paste YouTube URL…"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            className="w-full pl-10 pr-4 py-2.5 rounded-lg border border-gray-300 dark:border-gray-700 bg-transparent focus:ring-2 focus:ring-primary-500 text-sm"
          />
        </div>
        <button
          type="submit"
          disabled={uploading || !url.trim()}
          className="px-4 py-2.5 bg-red-600 text-white rounded-lg hover:bg-red-700 disabled:opacity-50 flex items-center gap-2 text-sm font-medium"
        >
          <FiSend className="w-4 h-4" />
          Process
        </button>
      </div>

      <button
        type="button"
        onClick={() => setShowPrompt(!showPrompt)}
        className="text-xs text-gray-500 hover:text-primary-600"
      >
        {showPrompt ? "Hide" : "Add"} custom summary prompt
      </button>

      {showPrompt && (
        <textarea
          placeholder="Optional: guide the summary (e.g., 'Focus on technical details')"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          maxLength={1000}
          rows={2}
          className="w-full px-3 py-2 rounded-lg border border-gray-300 dark:border-gray-700 bg-transparent text-sm resize-none"
        />
      )}
    </form>
  );
}
