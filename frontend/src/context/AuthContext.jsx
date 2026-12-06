import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api } from "@/services/api";

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    api
      .get("/v1/auth/session")
      .then((response) => active && setUser(response.data.user))
      .catch(() => active && setUser(null))
      .finally(() => active && setLoading(false));
    const interceptor = api.interceptors.response.use(
      (response) => response,
      (error) => {
        const url = error.config?.url || "";
        if (error.response?.status === 401 && !url.includes("/auth/")) setUser(null);
        return Promise.reject(error);
      },
    );
    return () => {
      active = false;
      api.interceptors.response.eject(interceptor);
    };
  }, []);

  const login = useCallback(async (email, password) => {
    const { data } = await api.post("/v1/auth/login", { email, password });
    setUser(data.user);
    return data.user;
  }, []);

  const enterDemo = useCallback(async (role) => {
    const { data } = await api.post("/v1/auth/demo-access", { role });
    setUser(data.user);
    return data.user;
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.post("/v1/auth/logout");
    } finally {
      setUser(null);
    }
  }, []);

  const value = useMemo(() => ({ user, loading, login, enterDemo, logout }), [user, loading, login, enterDemo, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export const useAuth = () => useContext(AuthContext);
