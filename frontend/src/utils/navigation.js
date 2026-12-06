export const ROLES = { MANAGER: "MANAGER", AGENT: "AGENT", ADMIN: "ADMIN" };

export const ROLE_LABELS = {
  MANAGER: "Recovery Manager",
  AGENT: "Recovery Agent",
  ADMIN: "Operations / Admin",
};

const { MANAGER, AGENT, ADMIN } = ROLES;

export const NAV_ITEMS = [
  { key: "dashboard", label: "Dashboard", path: "/dashboard", roles: [MANAGER, ADMIN] },
  { key: "borrowers", label: "Borrowers", path: "/borrowers", roles: [MANAGER, AGENT, ADMIN] },
  { key: "verification", label: "Verification", path: "/verification", roles: [MANAGER, AGENT] },
  { key: "reconciliation", label: "Exceptions", path: "/reconciliation", roles: [MANAGER, ADMIN] },
  { key: "recommendations", label: "Next steps", path: "/recommendations", roles: [MANAGER, AGENT] },
  { key: "cases", label: "Cases", path: "/cases", roles: [MANAGER, AGENT] },
  { key: "audit", label: "Audit", path: "/audit", roles: [MANAGER, ADMIN] },
  { key: "admin", label: "Admin", path: "/admin", roles: [ADMIN] },
];

export const navFor = (role) => NAV_ITEMS.filter((item) => item.roles.includes(role));

export const homePathFor = (role) => (role === AGENT ? "/borrowers" : "/dashboard");
