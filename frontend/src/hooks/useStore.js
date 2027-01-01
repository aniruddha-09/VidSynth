import { create } from "zustand";
import {
  listJobs,
  getJob,
  getResult,
  uploadVideo,
  deleteJob,
  createWebSocket,
  loginUser,
  registerUser,
  ingestYouTube,
} from "../utils/api";

const useStore = create((set, get) => ({
  // Auth
  user: JSON.parse(localStorage.getItem("vidsynth_user") || "null"),
  token: localStorage.getItem("vidsynth_token") || null,

  // Jobs list
  jobs: [],
  totalJobs: 0,
  jobsLoading: false,

  // Active job
  activeJobId: null,
  activeJob: null,
  activeResult: null,

  // Upload
  uploading: false,
  uploadProgress: 0,

  // WebSocket
  ws: null,

  // --- Auth Actions ---

  login: async (email, password) => {
    const data = await loginUser(email, password);
    localStorage.setItem("vidsynth_token", data.access_token);
    localStorage.setItem(
      "vidsynth_user",
      JSON.stringify({ id: data.user_id, username: data.username })
    );
    set({
      token: data.access_token,
      user: { id: data.user_id, username: data.username },
    });
    return data;
  },

  register: async (email, username, password) => {
    const data = await registerUser(email, username, password);
    localStorage.setItem("vidsynth_token", data.access_token);
    localStorage.setItem(
      "vidsynth_user",
      JSON.stringify({ id: data.user_id, username: data.username })
    );
    set({
      token: data.access_token,
      user: { id: data.user_id, username: data.username },
    });
    return data;
  },

  logout: () => {
    localStorage.removeItem("vidsynth_token");
    localStorage.removeItem("vidsynth_user");
    set({ user: null, token: null, jobs: [], activeJob: null, activeResult: null });
  },

  // --- Job Actions ---

  fetchJobs: async () => {
    set({ jobsLoading: true });
    try {
      const data = await listJobs();
      set({ jobs: data.jobs, totalJobs: data.total });
    } catch (err) {
      console.error("Failed to fetch jobs:", err);
    } finally {
      set({ jobsLoading: false });
    }
  },

  selectJob: async (jobId) => {
    set({ activeJobId: jobId, activeResult: null });
    try {
      const job = await getJob(jobId);
      set({ activeJob: job });

      if (job.status === "completed") {
        const result = await getResult(jobId);
        set({ activeResult: result });
      } else if (job.status === "processing" || job.status === "pending") {
        get().connectWebSocket(jobId);
      }
    } catch (err) {
      console.error("Failed to load job:", err);
    }
  },

  uploadFile: async (file) => {
    set({ uploading: true, uploadProgress: 0 });
    try {
      const response = await uploadVideo(file, (progress) => {
        set({ uploadProgress: progress });
      });

      await get().fetchJobs();
      set({ uploading: false, uploadProgress: 0 });
      get().selectJob(response.id);
      get().connectWebSocket(response.id);

      return response;
    } catch (err) {
      set({ uploading: false, uploadProgress: 0 });
      throw err;
    }
  },

  submitYouTube: async (url, customPrompt) => {
    set({ uploading: true, uploadProgress: 0 });
    try {
      const response = await ingestYouTube(url, customPrompt);

      await get().fetchJobs();
      set({ uploading: false, uploadProgress: 0 });
      get().selectJob(response.id);
      get().connectWebSocket(response.id);

      return response;
    } catch (err) {
      set({ uploading: false, uploadProgress: 0 });
      throw err;
    }
  },

  addJob: (job) => {
    set((state) => ({
      jobs: [job, ...state.jobs],
      totalJobs: state.totalJobs + 1,
    }));
  },

  removeJob: async (jobId) => {
    try {
      await deleteJob(jobId);
      set((state) => ({
        jobs: state.jobs.filter((j) => j.id !== jobId),
        totalJobs: state.totalJobs - 1,
        activeJobId: state.activeJobId === jobId ? null : state.activeJobId,
        activeJob: state.activeJobId === jobId ? null : state.activeJob,
        activeResult: state.activeJobId === jobId ? null : state.activeResult,
      }));
    } catch (err) {
      console.error("Failed to delete job:", err);
    }
  },

  connectWebSocket: (jobId) => {
    const existing = get().ws;
    if (existing) {
      existing.close();
    }

    const ws = createWebSocket(jobId);

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);

      set((state) => ({
        activeJob: state.activeJob
          ? {
              ...state.activeJob,
              status: data.status,
              progress: data.progress,
              current_step: data.current_step,
            }
          : state.activeJob,
      }));

      set((state) => ({
        jobs: state.jobs.map((j) =>
          j.id === jobId
            ? {
                ...j,
                status: data.status,
                progress: data.progress,
                current_step: data.current_step,
              }
            : j
        ),
      }));

      if (data.status === "completed") {
        get().selectJob(jobId);
        ws.close();
      }
    };

    ws.onerror = () => {
      console.error("WebSocket error for job:", jobId);
    };

    ws.onclose = () => {
      set({ ws: null });
    };

    set({ ws });
  },

  disconnectWebSocket: () => {
    const ws = get().ws;
    if (ws) {
      ws.close();
      set({ ws: null });
    }
  },
}));

export default useStore;
