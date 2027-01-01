import { useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { FiUploadCloud, FiFile } from "react-icons/fi";
import toast from "react-hot-toast";
import useStore from "../hooks/useStore";
import { formatFileSize } from "../utils/format";

const ACCEPTED = {
  "video/mp4": [".mp4"],
  "video/x-matroska": [".mkv"],
  "video/avi": [".avi"],
  "video/quicktime": [".mov"],
  "video/webm": [".webm"],
};

export default function UploadZone() {
  const { uploading, uploadProgress, uploadFile } = useStore();

  const onDrop = useCallback(
    async (acceptedFiles) => {
      if (acceptedFiles.length === 0) return;

      const file = acceptedFiles[0];
      try {
        await uploadFile(file);
        toast.success("Video uploaded! Processing started.");
      } catch (err) {
        const msg =
          err.response?.data?.detail || "Upload failed. Please try again.";
        toast.error(msg);
      }
    },
    [uploadFile]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPTED,
    maxFiles: 1,
    disabled: uploading,
  });

  return (
    <div
      {...getRootProps()}
      className={`
        card p-8 text-center cursor-pointer transition-all duration-200
        ${isDragActive ? "border-primary-500 bg-primary-50 dark:bg-primary-950" : ""}
        ${uploading ? "pointer-events-none opacity-60" : "hover:border-primary-400"}
      `}
    >
      <input {...getInputProps()} />

      {uploading ? (
        <div className="space-y-4">
          <div className="w-16 h-16 mx-auto rounded-full bg-primary-100 dark:bg-primary-900 flex items-center justify-center">
            <FiFile className="w-8 h-8 text-primary-600 animate-pulse" />
          </div>
          <p className="text-lg font-medium">Uploading…</p>
          <div className="w-full max-w-xs mx-auto bg-gray-200 dark:bg-gray-700 rounded-full h-2">
            <div
              className="bg-primary-600 h-2 rounded-full transition-all duration-300"
              style={{ width: `${uploadProgress}%` }}
            />
          </div>
          <p className="text-sm text-gray-500">{uploadProgress}%</p>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="w-16 h-16 mx-auto rounded-full bg-gray-100 dark:bg-gray-800 flex items-center justify-center">
            <FiUploadCloud className="w-8 h-8 text-gray-400" />
          </div>
          <div>
            <p className="text-lg font-medium">
              {isDragActive ? "Drop your video here" : "Upload a video"}
            </p>
            <p className="text-sm text-gray-500 mt-1">
              Drag & drop or click to browse. MP4, MKV, AVI, MOV, WebM.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
