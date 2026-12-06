import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";

export const useDemoAccess = () =>
  useQuery({ queryKey: ["demo-access"], queryFn: async () => (await api.get("/v1/auth/demo-access")).data, staleTime: Infinity });
