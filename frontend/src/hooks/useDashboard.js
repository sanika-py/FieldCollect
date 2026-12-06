import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";

export const useDashboardSummary = () => useQuery({ queryKey: ["dashboard-summary"], queryFn: async () => (await api.get("/v1/dashboard/summary")).data, retry: 1 });
export const useAuditFilters = () => useQuery({ queryKey: ["audit-filters"], queryFn: async () => (await api.get("/v1/audit/filters")).data });
export const useAudit = (params) => useQuery({ queryKey: ["audit", params], queryFn: async () => (await api.get("/v1/audit", { params })).data, placeholderData: keepPreviousData });
