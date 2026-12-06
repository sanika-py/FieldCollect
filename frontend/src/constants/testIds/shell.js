export const SHELL = {
	skipLink: 'shell-skip-link',
	header: 'app-header',
	brand: 'app-header-brand',
	nav: 'app-header-nav',
	roleChip: 'app-header-role-chip',
	signOut: 'app-header-sign-out-button',
	switchRole: 'app-header-switch-role-button',
	switchRoleMenu: 'app-header-switch-role-menu',
	switchRoleError: 'app-header-switch-role-error',
	switchRoleRow: 'mobile-switch-role',
	switchRoleMobileOption: (role) => `mobile-switch-role-${role.toLowerCase()}`,
	switchRoleOption: (role) => `switch-role-option-${role.toLowerCase()}`,
	menuButton: 'app-header-menu-button',
	mobileMenu: 'app-header-mobile-menu',
	banner: 'demo-banner',
	main: 'app-main',
	navLink: (key) => `nav-link-${key}`,
	mobileNavLink: (key) => `mobile-nav-link-${key}`,
};

export const PAGE = {
	root: (key) => `page-${key}`,
	title: (key) => `page-${key}-title`,
	notice: (key) => `page-${key}-notice`,
	notFoundHome: 'not-found-home-button',
};

export const PREVIEW = {
	title: 'login-title',
	healthStatus: 'login-health-status',
	asRole: (role) => `preview-as-${role.toLowerCase()}-button`,
};

export const DESIGN_CHECK = {
	root: 'design-check-page',
	chip: (status) => `design-check-chip-${status.toLowerCase()}`,
	button: (variant) => `design-check-button-${variant}`,
};
