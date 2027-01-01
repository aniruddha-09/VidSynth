import { useRef, useState } from "react";
import ReactPlayer from "react-player";
import { formatTime } from "../utils/format";

export default function VideoPlayer({ url, chapters = [], onTimeUpdate }) {
  const playerRef = useRef(null);
  const [playing, setPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);

  const handleProgress = ({ playedSeconds }) => {
    setCurrentTime(playedSeconds);
    onTimeUpdate?.(playedSeconds);
  };

  const seekTo = (seconds) => {
    playerRef.current?.seekTo(seconds, "seconds");
    setPlaying(true);
  };

  return (
    <div className="space-y-3">
      <div className="relative rounded-xl overflow-hidden bg-black aspect-video">
        <ReactPlayer
          ref={playerRef}
          url={url}
          playing={playing}
          controls
          width="100%"
          height="100%"
          onProgress={handleProgress}
          onDuration={setDuration}
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          progressInterval={500}
        />
      </div>

      {/* Chapter markers */}
      {chapters.length > 0 && (
        <div className="space-y-1">
          <h3 className="text-sm font-medium text-gray-500">Chapters</h3>
          <div className="flex flex-wrap gap-2">
            {chapters.map((ch, i) => {
              const isActive =
                currentTime >= ch.start_time && currentTime < ch.end_time;
              return (
                <button
                  key={i}
                  onClick={() => seekTo(ch.start_time)}
                  className={`
                    text-xs px-3 py-1.5 rounded-full transition-all
                    ${
                      isActive
                        ? "bg-primary-600 text-white"
                        : "bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400 hover:bg-gray-200 dark:hover:bg-gray-700"
                    }
                  `}
                >
                  {formatTime(ch.start_time)} — {ch.title.replace(/^Chapter \d+:\s*/, "")}
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
