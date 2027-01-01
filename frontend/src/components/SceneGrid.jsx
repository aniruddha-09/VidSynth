import { getKeyframeUrl } from "../utils/api";
import { formatTime } from "../utils/format";

export default function SceneGrid({ jobId, scenes = [], onSeek }) {
  if (scenes.length === 0) return null;

  return (
    <div className="card p-5">
      <h3 className="font-semibold text-sm uppercase tracking-wide text-gray-500 mb-3">
        Scenes ({scenes.length})
      </h3>
      <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3">
        {scenes.map((scene) => (
          <button
            key={scene.scene_number}
            onClick={() => onSeek?.(scene.start_time)}
            className="group relative rounded-lg overflow-hidden bg-gray-100 dark:bg-gray-800 aspect-video hover:ring-2 hover:ring-primary-500 transition-all"
          >
            {scene.keyframe_path ? (
              <img
                src={getKeyframeUrl(jobId, scene.scene_number)}
                alt={`Scene ${scene.scene_number}`}
                className="w-full h-full object-cover"
                loading="lazy"
              />
            ) : (
              <div className="w-full h-full flex items-center justify-center text-gray-400 text-xs">
                No frame
              </div>
            )}
            <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/70 to-transparent p-2">
              <p className="text-white text-xs font-mono">
                {formatTime(scene.start_time)}
              </p>
            </div>
            <div className="absolute top-1 right-1 bg-black/50 rounded px-1.5 py-0.5 text-white text-[10px]">
              {scene.duration.toFixed(1)}s
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}
