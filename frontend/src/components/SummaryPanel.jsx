import {
  FiBookOpen,
  FiList,
  FiHash,
  FiStar,
} from "react-icons/fi";
import { formatTime } from "../utils/format";

function SectionHeader({ icon: Icon, title }) {
  return (
    <div className="flex items-center gap-2 mb-3">
      <Icon className="w-4 h-4 text-primary-500" />
      <h3 className="font-semibold text-sm uppercase tracking-wide text-gray-500">
        {title}
      </h3>
    </div>
  );
}

export default function SummaryPanel({ summary, onSeek }) {
  if (!summary) return null;

  return (
    <div className="space-y-6">
      {/* Title */}
      <div className="card p-5">
        <h2 className="text-xl font-bold">{summary.title}</h2>
        <p className="mt-3 text-gray-700 dark:text-gray-300 leading-relaxed">
          {summary.summary}
        </p>
      </div>

      {/* Key Takeaways */}
      {summary.key_takeaways?.length > 0 && (
        <div className="card p-5">
          <SectionHeader icon={FiList} title="Key Takeaways" />
          <ul className="space-y-2">
            {summary.key_takeaways.map((point, i) => (
              <li key={i} className="flex gap-2">
                <span className="text-primary-500 mt-1 shrink-0">•</span>
                <span className="text-sm text-gray-700 dark:text-gray-300">
                  {point}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Topics */}
      {summary.topics?.length > 0 && (
        <div className="card p-5">
          <SectionHeader icon={FiHash} title="Topics" />
          <div className="flex flex-wrap gap-2">
            {summary.topics.map((topic, i) => (
              <span
                key={i}
                className="px-3 py-1 text-sm rounded-full bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300"
              >
                {topic}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Key Moments */}
      {summary.key_moments?.length > 0 && (
        <div className="card p-5">
          <SectionHeader icon={FiStar} title="Key Moments" />
          <div className="space-y-2">
            {summary.key_moments.map((moment, i) => (
              <button
                key={i}
                onClick={() => onSeek?.(moment.timestamp)}
                className="w-full text-left flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors"
              >
                <span className="text-xs font-mono text-primary-600 shrink-0">
                  {formatTime(moment.timestamp)}
                </span>
                <span className="text-sm text-gray-700 dark:text-gray-300">
                  {moment.description}
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
