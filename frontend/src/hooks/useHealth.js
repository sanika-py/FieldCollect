import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";

export const useHealth = () =>
  useQuery({
    queryKey: ["health"],
    queryFn: async () => (await api.get("/health")).data,
    retry: false,
  });
