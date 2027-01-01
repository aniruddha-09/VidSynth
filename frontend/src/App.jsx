import { Routes, Route } from "react-router-dom";
import { Toaster } from "react-hot-toast";
import Layout from "./components/Layout";
import HomePage from "./pages/HomePage";
import ResultPage from "./pages/ResultPage";
import AnalyticsPage from "./pages/AnalyticsPage";
import SharedResultPage from "./pages/SharedResultPage";

export default function App() {
  return (
    <>
      <Toaster
        position="top-right"
        toastOptions={{
          className: "!bg-white dark:!bg-gray-800 !text-gray-900 dark:!text-gray-100",
          duration: 4000,
        }}
      />
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/result/:jobId" element={<ResultPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
        </Route>
        <Route path="/shared/:token" element={<SharedResultPage />} />
      </Routes>
    </>
  );
}
