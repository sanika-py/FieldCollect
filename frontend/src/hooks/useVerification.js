import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/services/api";

export const useBorrowerVerification = (borrowerId) =>
  useQuery({
    queryKey: ["verification", borrowerId],
    queryFn: async () => (await api.get(`/v1/borrowers/${borrowerId}/verification`)).data,
    enabled: !!borrowerId,
    retry: false,
  });

export const useRunVerification = (borrowerId) => {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async () => (await api.post("/v1/verification/run", { borrower_id: borrowerId })).data,
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ["verification", borrowerId] });
      client.invalidateQueries({ queryKey: ["borrowers"] });
      client.invalidateQueries({ queryKey: ["borrower", borrowerId] });
    },
  });
};
