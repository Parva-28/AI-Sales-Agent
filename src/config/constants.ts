export const APP_NAME = "AI Sales Agent Platform";
export const COMPANY_NAME = "Futurrizon Technologies";
export const DEMO_MODE = import.meta.env.VITE_DEMO_MODE !== 'false';
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "https://api.salesagent.demo";
export const AI_API_BASE_URL = import.meta.env.VITE_AI_API_BASE_URL || "http://localhost:8000/api/v1";

export const PRODUCT_PROMISE_STATEMENT =
  "Discover, qualify, enrich and engage high-quality prospects from one intelligent sales platform.";

export const TRANSPARENCY_STATEMENT =
  "The platform ingests publicly available opportunities through compliant connectors, supported APIs, and customer-authorized sources. Contact information depends on public availability.";

export const VERTICAL_ANCHOR = {
  companyName: "Futurrizon IT Solutions",
  focus: "SharePoint & Microsoft 365 Enterprise Solutions",
  services: [
    "SharePoint Online Setup & Configuration",
    "Microsoft 365 Legacy Migration",
    "Workflow Automation & Power Platform",
    "Enterprise Custom App Development",
    "User Training & Post-Go-Live Support"
  ]
};

export const COLOR_TOKENS = {
  canvas: "#F6F7FB",
  surface: "#FFFFFF",
  border: "#E2E5EE",
  textPrimary: "#12172B",
  textSecondary: "#5B6178",
  textMuted: "#8A90A6",
  brand: "#2F4B9E",
  brandHover: "#24397C",
  brandTint: "#EAEEFA",
  evidence: "#0E7C86",
  success: "#1E8E5A",
  successTint: "#E7F6EE",
  warning: "#B7791F",
  warningTint: "#FBF2E1",
  danger: "#C0392B",
  dangerTint: "#FBEAE8"
};
