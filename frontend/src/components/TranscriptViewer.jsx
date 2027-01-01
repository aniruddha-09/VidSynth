import { useRef, useEffect, useState } from "react";
import { FiSearch } from "react-icons/fi";
import { formatTime } from "../utils/format";

export default function TranscriptViewer({
  segments = [],
  currentTime = 0,
  onSeek,
}) {
  const containerRef = useRef(null);
  const activeRef = useRef(null);
  const [search, setSearch] = useState("");
  const [autoScroll, setAutoScroll] = useState(true);

  // Find active segment
  const activeIndex = segments.findIndex(
    (seg) => currentTime >= seg.start && currentTime < seg.end
  );

  // Auto-scroll to active segment
  useEffect(() => {
    if (autoScroll && activeRef.current) {
      activeRef.current.scrollIntoView({
        behavior: "smooth",
        block: "center",
      });
    }
  }, [activeIndex, autoScroll]);

  // Filter segments by search
  const filtered = search
    ? segments.filter((seg) =>
        seg.text.toLowerCase().includes(search.toLowerCase())
      )
    : segments;

  return (
    <div className="card flex flex-col h-[500px]">
      {/* Search */}
      <div className="p-3 border-b border-gray-200 dark:border-gray-800">
        <div className="relative">
          <FiSearch className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 w-4 h-4" />
          <input
            type="text"
            placeholder="Search transcript…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-3 py-2 text-sm bg-gray-50 dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 focus:outline-none focus:ring-2 focus:ring-primary-500"
          />
        </div>
      </div>

      {/* Segments */}
      <div
        ref={containerRef}
        className="flex-1 overflow-y-auto p-3 space-y-1"
        onScroll={() => setAutoScroll(false)}
      >
        {filtered.map((seg, idx) => {
          const isActive = segments.indexOf(seg) === activeIndex;
          const originalIdx = segments.indexOf(seg);
          return (
            <button
              key={originalIdx}
              ref={isActive ? activeRef : null}
              onClick={() => {
                onSeek?.(seg.start);
                setAutoScroll(true);
              }}
              className={`
                w-full text-left px-3 py-2 rounded-lg text-sm transition-all
                ${
                  isActive
                    ? "bg-primary-50 dark:bg-primary-950 text-primary-900 dark:text-primary-100 border-l-2 border-primary-500"
                    : "hover:bg-gray-50 dark:hover:bg-gray-800"
                }
              `}
            >
              <span className="text-xs text-gray-400 font-mono mr-2">
                {formatTime(seg.start)}
              </span>
              {seg.text}
            </button>
          );
        })}
      </div>

      {/* Footer */}
      <div className="p-2 border-t border-gray-200 dark:border-gray-800 flex items-center justify-between text-xs text-gray-500">
        <span>{segments.length} segments</span>
        <button
          onClick={() => setAutoScroll(!autoScroll)}
          className={`px-2 py-1 rounded ${
            autoScroll ? "bg-primary-100 text-primary-700" : "hover:bg-gray-100"
          }`}
        >
          Auto-scroll {autoScroll ? "ON" : "OFF"}
        </button>
      </div>
    </div>
  );
}
