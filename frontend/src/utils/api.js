import axios from "axios";

const API_BASE = "/api/v1";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 300000, // 5 min for large uploads
});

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

export async function exportResult(jobId, format) {
  const response = await api.post(
    `/jobs/${jobId}/export`,
    { format },
    { responseType: "blob" }
  );
  return response.data;
}

export async function deleteJob(jobId) {
  const response = await api.delete(`/jobs/${jobId}`);
  return response.data;
}

export function getKeyframeUrl(jobId, sceneNumber) {
  return `${API_BASE}/jobs/${jobId}/keyframe/${sceneNumber}`;
}

export function createWebSocket(jobId) {
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const host = window.location.host;
  return new WebSocket(`${protocol}//${host}/api/v1/ws/${jobId}`);
}

export default api;
