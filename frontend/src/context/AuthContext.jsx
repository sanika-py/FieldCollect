import { createContext, useCallback, useContext, useMemo, useState } from "react";
import { ROLES } from "@/utils/navigation";

const STORAGE_KEY = "fieldcollect.preview-role";
const AuthContext = createContext(null);

const readStoredRole = () => {
  const stored = window.sessionStorage.getItem(STORAGE_KEY);
  return Object.values(ROLES).includes(stored) ? stored : null;
};

// Step 2 shell preview only: no real sign-in exists yet (Step 4 replaces this provider).
export const AuthProvider = ({ children }) => {
  const [role, setRole] = useState(readStoredRole);

  const signInPreview = useCallback((nextRole) => {
    window.sessionStorage.setItem(STORAGE_KEY, nextRole);
    setRole(nextRole);
  }, []);

  const signOut = useCallback(() => {
    window.sessionStorage.removeItem(STORAGE_KEY);
    setRole(null);
  }, []);

  const value = useMemo(() => ({ user: role ? { role } : null, signInPreview, signOut }), [role, signInPreview, signOut]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export const useAuth = () => useContext(AuthContext);
