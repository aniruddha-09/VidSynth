import { create } from "zustand";
import {
  listJobs,
  getJob,
  getResult,
  uploadVideo,
  deleteJob,
  createWebSocket,
} from "../utils/api";

const useStore = create((set, get) => ({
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

  // --- Actions ---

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

      // Refresh jobs list
      await get().fetchJobs();

      // Select and track the new job
      set({ uploading: false, uploadProgress: 0 });
      get().selectJob(response.id);
      get().connectWebSocket(response.id);

      return response;
    } catch (err) {
      set({ uploading: false, uploadProgress: 0 });
      throw err;
    }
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
    // Close existing connection
    const existing = get().ws;
    if (existing) {
      existing.close();
    }

    const ws = createWebSocket(jobId);

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);

      // Update active job progress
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

      // Update job in list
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

      // If completed, load result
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
