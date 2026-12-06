import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";

export const useDemoRequests = () => useQuery({ queryKey: ["demo-requests"], queryFn: async () => (await api.get("/v1/demo-requests")).data });
