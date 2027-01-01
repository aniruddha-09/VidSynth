import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import {
  FiClock,
  FiCheckCircle,
  FiAlertCircle,
  FiLoader,
  FiTrash2,
} from "react-icons/fi";
import useStore from "../hooks/useStore";
import { formatDate, truncate } from "../utils/format";

const STATUS_CONFIG = {
  pending: { icon: FiClock, color: "text-yellow-500", label: "Pending" },
  processing: { icon: FiLoader, color: "text-blue-500", label: "Processing" },
  completed: { icon: FiCheckCircle, color: "text-green-500", label: "Completed" },
  failed: { icon: FiAlertCircle, color: "text-red-500", label: "Failed" },
};

function JobCard({ job }) {
  const navigate = useNavigate();
  const { removeJob } = useStore();
  const config = STATUS_CONFIG[job.status] || STATUS_CONFIG.pending;
  const Icon = config.icon;

  const handleClick = () => {
    if (job.status === "completed") {
      navigate(`/result/${job.id}`);
    }
  };

  return (
    <div
      onClick={handleClick}
      className={`
        card p-4 flex items-center gap-4 transition-all
        ${job.status === "completed" ? "cursor-pointer hover:shadow-md" : ""}
      `}
    >
      <div className={`${config.color}`}>
        <Icon
          className={`w-5 h-5 ${job.status === "processing" ? "animate-spin" : ""}`}
        />
      </div>

      <div className="flex-1 min-w-0">
        <p className="font-medium truncate">{job.filename}</p>
        <div className="flex items-center gap-3 text-sm text-gray-500 mt-0.5">
          <span>{config.label}</span>
          <span>{formatDate(job.created_at)}</span>
        </div>

        {job.status === "processing" && (
          <div className="mt-2">
            <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
              <span>{job.current_step || "Starting…"}</span>
              <span>{Math.round(job.progress)}%</span>
            </div>
            <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-1.5">
              <div
                className="bg-primary-600 h-1.5 rounded-full transition-all duration-500"
                style={{ width: `${job.progress}%` }}
              />
            </div>
          </div>
        )}

        {job.status === "failed" && job.error_message && (
          <p className="text-xs text-red-500 mt-1">
            {truncate(job.error_message, 80)}
          </p>
        )}
      </div>

      <button
        onClick={(e) => {
          e.stopPropagation();
          removeJob(job.id);
        }}
        className="p-2 text-gray-400 hover:text-red-500 transition-colors rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800"
        title="Delete job"
      >
        <FiTrash2 className="w-4 h-4" />
      </button>
    </div>
  );
}

export default function JobList() {
  const { jobs, jobsLoading, fetchJobs } = useStore();

  useEffect(() => {
    fetchJobs();
  }, [fetchJobs]);

  if (jobsLoading && jobs.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500">
        <FiLoader className="w-6 h-6 animate-spin mx-auto mb-2" />
        Loading jobs…
      </div>
    );
  }

  if (jobs.length === 0) {
    return (
      <div className="text-center py-8 text-gray-500">
        No videos processed yet. Upload one to get started.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <h2 className="text-lg font-semibold">Recent Videos</h2>
      {jobs.map((job) => (
        <JobCard key={job.id} job={job} />
      ))}
    </div>
  );
}
