import { useState } from "react";
import { FiDownload, FiFileText, FiCode, FiType, FiFile } from "react-icons/fi";
import toast from "react-hot-toast";
import { exportResult } from "../utils/api";

const FORMATS = [
  { id: "markdown", label: "Markdown", icon: FiFileText, ext: ".md" },
  { id: "srt", label: "Subtitles (SRT)", icon: FiType, ext: ".srt" },
  { id: "json", label: "JSON", icon: FiCode, ext: ".json" },
  { id: "pdf", label: "PDF Report", icon: FiFile, ext: ".pdf" },
];

export default function ExportMenu({ jobId }) {
  const [exporting, setExporting] = useState(false);

  const handleExport = async (format) => {
    setExporting(true);
    try {
      const blob = await exportResult(jobId, format.id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${jobId}${format.ext}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      toast.success(`Exported as ${format.label}`);
    } catch {
      toast.error("Export failed");
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="card p-4">
      <div className="flex items-center gap-2 mb-3">
        <FiDownload className="w-4 h-4 text-gray-500" />
        <h3 className="font-medium text-sm">Export</h3>
      </div>
      <div className="flex flex-wrap gap-2">
        {FORMATS.map((format) => (
          <button
            key={format.id}
            onClick={() => handleExport(format)}
            disabled={exporting}
            className="btn-secondary flex items-center gap-2 text-sm"
          >
            <format.icon className="w-4 h-4" />
            {format.label}
          </button>
        ))}
      </div>
    </div>
  );
}
