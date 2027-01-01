import { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { FiUploadCloud, FiFile } from "react-icons/fi";
import toast from "react-hot-toast";
import { batchUpload } from "../utils/api";
import useStore from "../hooks/useStore";

export default function BatchUpload() {
  const { addJob } = useStore();
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [prompt, setPrompt] = useState("");

  const onDrop = useCallback((accepted) => {
    setFiles((prev) => [...prev, ...accepted].slice(0, 10));
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "video/*": [] },
    maxFiles: 10,
    maxSize: 2 * 1024 * 1024 * 1024,
  });

  const handleSubmit = async () => {
    if (!files.length) return;
    setUploading(true);
    try {
      const data = await batchUpload(files, prompt.trim() || null);
      data.jobs?.forEach((j) => addJob(j));
      toast.success(`Batch queued: ${data.jobs?.length || files.length} videos`);
      setFiles([]);
      setPrompt("");
    } catch (err) {
      toast.error(err.response?.data?.detail || "Batch upload failed");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-3">
      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-colors ${
          isDragActive
            ? "border-primary-500 bg-primary-50 dark:bg-primary-900/20"
            : "border-gray-300 dark:border-gray-700 hover:border-primary-400"
        }`}
      >
        <input {...getInputProps()} />
        <FiUploadCloud className="w-8 h-8 mx-auto mb-2 text-gray-400" />
        <p className="text-sm text-gray-600 dark:text-gray-400">
          Drop up to 10 videos for batch processing
        </p>
      </div>

      {files.length > 0 && (
        <div className="space-y-1">
          {files.map((f, i) => (
            <div
              key={i}
              className="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300"
            >
              <FiFile className="w-3.5 h-3.5 shrink-0" />
              <span className="truncate">{f.name}</span>
              <span className="text-xs text-gray-500 ml-auto">
                {(f.size / 1024 / 1024).toFixed(1)} MB
              </span>
              <button
                onClick={() => setFiles((prev) => prev.filter((_, j) => j !== i))}
                className="text-xs text-red-500 hover:underline"
              >
                Remove
              </button>
            </div>
          ))}

          <textarea
            placeholder="Optional: custom summary prompt for all videos"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            rows={2}
            className="w-full px-3 py-2 rounded-lg border border-gray-300 dark:border-gray-700 bg-transparent text-sm resize-none mt-2"
          />

          <button
            onClick={handleSubmit}
            disabled={uploading}
            className="w-full py-2.5 bg-primary-600 text-white rounded-lg font-medium hover:bg-primary-700 disabled:opacity-50"
          >
            {uploading ? "Uploading…" : `Process ${files.length} video${files.length > 1 ? "s" : ""}`}
          </button>
        </div>
      )}
    </div>
  );
}
