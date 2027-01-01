import { useEffect, useState } from "react";
import { getAnalytics } from "../utils/api";
import { FiBarChart2, FiClock, FiVideo, FiTrendingUp } from "react-icons/fi";

function StatCard({ icon: Icon, label, value }) {
  return (
    <div className="card p-4 flex items-center gap-3">
      <div className="p-2 rounded-lg bg-primary-100 dark:bg-primary-900/30">
        <Icon className="w-5 h-5 text-primary-600" />
      </div>
      <div>
        <p className="text-xs text-gray-500">{label}</p>
        <p className="text-lg font-bold">{value}</p>
      </div>
    </div>
  );
}

export default function AnalyticsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getAnalytics()
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin w-8 h-8 border-2 border-primary-500 border-t-transparent rounded-full" />
      </div>
    );
  }

  if (!data) {
    return (
      <div className="text-center py-16 text-gray-500">
        <FiBarChart2 className="w-12 h-12 mx-auto mb-3 opacity-50" />
        <p>No analytics data yet. Process some videos first.</p>
      </div>
    );
  }

  const avgTime = data.average_processing_time
    ? `${(data.average_processing_time / 1000).toFixed(1)}s`
    : "—";

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold">Analytics</h1>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <StatCard icon={FiVideo} label="Total Jobs" value={data.total_jobs || 0} />
        <StatCard icon={FiTrendingUp} label="Completed" value={data.completed_jobs || 0} />
        <StatCard icon={FiClock} label="Avg. Time" value={avgTime} />
        <StatCard icon={FiBarChart2} label="Events" value={data.total_events || 0} />
      </div>

      {data.recent_events?.length > 0 && (
        <div className="card p-4 space-y-3">
          <h2 className="font-medium text-sm">Recent Activity</h2>
          <div className="space-y-2 max-h-80 overflow-y-auto">
            {data.recent_events.map((ev, i) => (
              <div
                key={i}
                className="flex items-center justify-between py-1.5 border-b border-gray-100 dark:border-gray-800 last:border-0 text-sm"
              >
                <div>
                  <span className="font-medium">{ev.event_type}</span>
                  {ev.job_id && (
                    <span className="text-xs text-gray-500 ml-2">
                      Job {ev.job_id.slice(0, 8)}
                    </span>
                  )}
                </div>
                <span className="text-xs text-gray-500">
                  {new Date(ev.created_at).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
