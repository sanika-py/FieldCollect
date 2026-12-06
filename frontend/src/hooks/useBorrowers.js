import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";

export const useBorrowerList = (params) =>
  useQuery({
    queryKey: ["borrowers", params],
    queryFn: async () => (await api.get("/v1/borrowers", { params })).data,
    placeholderData: (previous) => previous,
    retry: false,
  });

export const useBorrower = (id) =>
  useQuery({
    queryKey: ["borrower", id],
    queryFn: async () => (await api.get(`/v1/borrowers/${id}`)).data,
    retry: false,
  });
