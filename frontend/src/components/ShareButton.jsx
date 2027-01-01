import { useState } from "react";
import { FiShare2, FiCopy, FiCheck } from "react-icons/fi";
import { createShareLink } from "../utils/api";
import toast from "react-hot-toast";

export default function ShareButton({ jobId }) {
  const [shareUrl, setShareUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);

  const handleShare = async () => {
    setLoading(true);
    try {
      const data = await createShareLink(jobId);
      const url = `${window.location.origin}/shared/${data.share_token}`;
      setShareUrl(url);
    } catch {
      toast.error("Failed to create share link");
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(shareUrl);
      setCopied(true);
      toast.success("Link copied");
      setTimeout(() => setCopied(false), 2000);
    } catch {
      toast.error("Copy failed");
    }
  };

  if (!shareUrl) {
    return (
      <button
        onClick={handleShare}
        disabled={loading}
        className="flex items-center gap-1.5 px-3 py-1.5 text-sm rounded-lg border border-gray-300 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-800 disabled:opacity-50"
      >
        <FiShare2 className="w-3.5 h-3.5" />
        {loading ? "Creating…" : "Share"}
      </button>
    );
  }

  return (
    <div className="flex items-center gap-2">
      <input
        readOnly
        value={shareUrl}
        className="flex-1 px-3 py-1.5 text-sm rounded-lg border border-gray-300 dark:border-gray-700 bg-gray-50 dark:bg-gray-800 font-mono truncate"
      />
      <button
        onClick={handleCopy}
        className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800"
      >
        {copied ? (
          <FiCheck className="w-4 h-4 text-green-500" />
        ) : (
          <FiCopy className="w-4 h-4" />
        )}
      </button>
    </div>
  );
}
