import axios from "axios";

const API_BASE = "/api/v1";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 300000, // 5 min for large uploads
});

// JWT interceptor
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("vidsynth_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("vidsynth_token");
      localStorage.removeItem("vidsynth_user");
    }
    return Promise.reject(error);
  }
);

// --- Auth ---

export async function registerUser(email, username, password) {
  const response = await api.post("/auth/register", { email, username, password });
  return response.data;
}

export async function loginUser(email, password) {
  const response = await api.post("/auth/login", { email, password });
  return response.data;
}

export async function getProfile() {
  const response = await api.get("/auth/me");
  return response.data;
}

// --- Upload ---

export async function uploadVideo(file, onProgress) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await api.post("/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (event) => {
      if (onProgress && event.total) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    },
  });

  return response.data;
}

// --- YouTube ---

export async function ingestYouTube(url, customPrompt = null) {
  const response = await api.post("/youtube", {
    url,
    custom_prompt: customPrompt,
  });
  return response.data;
}

// --- Batch ---

export async function batchUpload(files, onProgress) {
  const formData = new FormData();
  files.forEach((file) => formData.append("files", file));

  const response = await api.post("/batch", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (event) => {
      if (onProgress && event.total) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    },
  });

  return response.data;
}

export async function getBatchStatus(batchId) {
  const response = await api.get(`/batch/${batchId}`);
  return response.data;
}

// --- Jobs ---

export async function listJobs(limit = 20, offset = 0) {
  const response = await api.get("/jobs", { params: { limit, offset } });
  return response.data;
}

export async function getJob(jobId) {
  const response = await api.get(`/jobs/${jobId}`);
  return response.data;
}

export async function getResult(jobId) {
  const response = await api.get(`/jobs/${jobId}/result`);
  return response.data;
}

export async function getTranscript(jobId) {
  const response = await api.get(`/jobs/${jobId}/transcript`);
  return response.data;
}

export async function getChapters(jobId) {
  const response = await api.get(`/jobs/${jobId}/chapters`);
  return response.data;
}

export async function getSummary(jobId) {
  const response = await api.get(`/jobs/${jobId}/summary`);
  return response.data;
}

export async function getSentiment(jobId) {
  const response = await api.get(`/jobs/${jobId}/sentiment`);
  return response.data;
}

export async function getSpeakers(jobId) {
  const response = await api.get(`/jobs/${jobId}/speakers`);
  return response.data;
}

export async function getWordCloud(jobId) {
  const response = await api.get(`/jobs/${jobId}/wordcloud`);
  return response.data;
}

// --- Search ---

export async function searchTranscript(jobId, query, topK = 5) {
  const response = await api.post(`/jobs/${jobId}/search`, {
    query,
    top_k: topK,
  });
  return response.data;
}

// --- Custom Prompt ---

export async function resummarize(jobId, prompt) {
  const response = await api.post(`/jobs/${jobId}/resummarize`, { prompt });
  return response.data;
}

// --- Clips ---

export async function extractClip(jobId, startTime, endTime, padding = 2) {
  const response = await api.post(
    `/jobs/${jobId}/clip`,
    { start_time: startTime, end_time: endTime, padding },
    { responseType: "blob" }
  );
  return response.data;
}

// --- Sharing ---

export async function createShareLink(jobId) {
  const response = await api.post(`/jobs/${jobId}/share`);
  return response.data;
}

export async function getSharedResult(shareToken) {
  const response = await api.get(`/shared/${shareToken}`);
  return response.data;
}

// --- Export ---

export async function exportResult(jobId, format) {
  const response = await api.post(
    `/jobs/${jobId}/export`,
    { format },
    { responseType: "blob" }
  );
  return response.data;
}

// --- Analytics ---

export async function getAnalytics() {
  const response = await api.get("/analytics");
  return response.data;
}

// --- Delete ---

export async function deleteJob(jobId) {
  const response = await api.delete(`/jobs/${jobId}`);
  return response.data;
}

// --- Static URLs ---

export function getKeyframeUrl(jobId, sceneNumber) {
  return `${API_BASE}/jobs/${jobId}/keyframe/${sceneNumber}`;
}

export function getThumbnailUrl(jobId) {
  return `${API_BASE}/jobs/${jobId}/thumbnail`;
}

// --- WebSocket ---

export function createWebSocket(jobId) {
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const host = window.location.host;
  return new WebSocket(`${protocol}//${host}/api/v1/ws/${jobId}`);
}

export default api;
