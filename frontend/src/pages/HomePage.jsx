import UploadZone from "../components/UploadZone";
import JobList from "../components/JobList";

export default function HomePage() {
  return (
    <div className="max-w-2xl mx-auto space-y-8">
      {/* Hero */}
      <div className="text-center space-y-2">
        <h1 className="text-3xl font-bold">
          AI Video Summarizer
        </h1>
        <p className="text-gray-500">
          Upload a video and get instant transcription, chapters, key moments,
          and an AI-generated summary.
        </p>
      </div>

      <UploadZone />
      <JobList />
    </div>
  );
}
