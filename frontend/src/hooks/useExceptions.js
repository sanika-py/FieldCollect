import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/services/api";

export const useExceptionList = (params) =>
  useQuery({ queryKey: ["exceptions", params], queryFn: async () => (await api.get("/v1/exceptions", { params })).data, placeholderData: keepPreviousData });

export const useException = (id) =>
  useQuery({ queryKey: ["exception", id], queryFn: async () => (await api.get(`/v1/exceptions/${id}`)).data, enabled: !!id, retry: false });

export const useAssignees = () =>
  useQuery({ queryKey: ["assignees"], queryFn: async () => (await api.get("/v1/exceptions/assignees")).data.items });

const useInvalidate = () => {
  const client = useQueryClient();
  return () => { client.invalidateQueries({ queryKey: ["exceptions"] }); client.invalidateQueries({ queryKey: ["exception"] }); };
};

export const useRunReconciliation = () => {
  const done = useInvalidate();
  return useMutation({ mutationFn: async () => (await api.post("/v1/reconciliation/run", {})).data, onSuccess: done });
};

export const useAssign = (id) => {
  const done = useInvalidate();
  return useMutation({ mutationFn: async (assignee_id) => (await api.post(`/v1/exceptions/${id}/assign`, { assignee_id })).data, onSuccess: done });
};

export const useResolve = (id) => {
  const done = useInvalidate();
  return useMutation({ mutationFn: async (body) => (await api.post(`/v1/exceptions/${id}/resolve`, body)).data, onSuccess: done });
};

export const errorMessage = (error, fallback) => {
  const detail = error?.response?.data?.error?.message;
  return typeof detail === "string" ? detail : fallback;
};
