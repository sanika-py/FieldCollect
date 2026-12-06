import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/services/api";

export const useRecommendations = (params) =>
  useQuery({ queryKey: ["recommendations", params], queryFn: async () => (await api.get("/v1/recommendations", { params })).data });

export const useCases = () => useQuery({ queryKey: ["cases"], queryFn: async () => (await api.get("/v1/cases")).data });

export const useCase = (id) => useQuery({ queryKey: ["case", id], queryFn: async () => (await api.get(`/v1/cases/${id}`)).data, enabled: !!id, retry: false });

const useRefresh = () => {
  const client = useQueryClient();
  return () => ["recommendations", "cases", "case"].forEach((key) => client.invalidateQueries({ queryKey: [key] }));
};

const useAction = (fn) => {
  const done = useRefresh();
  return useMutation({ mutationFn: fn, onSuccess: done });
};

export const useRunRecommendations = () => useAction(async () => (await api.post("/v1/recommendations/run", {})).data);
export const useDecide = (id) => useAction(async ({ kind, ...body }) => (await api.post(`/v1/recommendations/${id}/${kind}`, body)).data);
export const useOpenCase = () => useAction(async (loan_id) => (await api.post("/v1/cases", { loan_id })).data);
export const useCaseAction = (id) => useAction(async ({ path, body }) => (await api.post(`/v1/cases/${id}/${path}`, body)).data);
export const useAssignableAgents = (enabled) =>
  useQuery({ queryKey: ["assignees"], queryFn: async () => (await api.get("/v1/exceptions/assignees")).data.items.filter((u) => u.role === "AGENT"), enabled });
