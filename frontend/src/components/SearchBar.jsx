import { useState } from "react";
import { FiSearch } from "react-icons/fi";
import { searchTranscript } from "../utils/api";
import { formatTime } from "../utils/format";

export default function SearchBar({ jobId }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;

    setLoading(true);
    try {
      const data = await searchTranscript(jobId, query.trim());
      setResults(data.results);
    } catch {
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card p-4 space-y-3">
      <h3 className="font-medium text-sm">Semantic Search</h3>
      <form onSubmit={handleSearch} className="flex gap-2">
        <div className="relative flex-1">
          <FiSearch className="absolute left-3 top-2.5 text-gray-400 w-4 h-4" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search the transcript…"
            className="w-full pl-9 pr-3 py-2 rounded-lg border border-gray-300 dark:border-gray-700 bg-transparent text-sm focus:ring-2 focus:ring-primary-500"
          />
        </div>
        <button
          type="submit"
          disabled={loading || !query.trim()}
          className="px-3 py-2 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700 disabled:opacity-50"
        >
          {loading ? "…" : "Search"}
        </button>
      </form>

      {results !== null && (
        <div className="space-y-2 max-h-60 overflow-y-auto">
          {results.length === 0 ? (
            <p className="text-sm text-gray-500">No results found.</p>
          ) : (
            results.map((r, i) => (
              <div
                key={i}
                className="p-2.5 rounded-lg bg-gray-50 dark:bg-gray-800 text-sm"
              >
                <div className="flex justify-between items-start mb-1">
                  <span className="text-xs font-mono text-primary-600">
                    {formatTime(r.start)}–{formatTime(r.end)}
                  </span>
                  <span className="text-xs text-gray-500">
                    {Math.round(r.score * 100)}% match
                  </span>
                </div>
                <p className="text-gray-700 dark:text-gray-300">{r.text}</p>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
