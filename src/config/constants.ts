export const APP_NAME = "AI Sales Agent Platform";
export const COMPANY_NAME = "Futurrizon Technologies";
export const DEMO_MODE = import.meta.env.VITE_DEMO_MODE !== 'false';
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "https://api.salesagent.demo";
export const AI_API_BASE_URL = import.meta.env.VITE_AI_API_BASE_URL || "http://localhost:8000/api/v1";

export const PRODUCT_PROMISE_STATEMENT =
  "Discover, qualify, enrich and engage high-quality prospects from one intelligent sales platform.";

export const TRANSPARENCY_STATEMENT =
  "The platform ingests publicly available opportunities through compliant connectors, supported APIs, and customer-authorized sources. Contact information depends on public availability.";

export interface VerticalPreset {
  id: string;
  name: string;
  shortName: string;
  category: 'tech' | 'medical' | 'fintech' | 'general';
  companyName: string;
  focus: string;
  companyDescription: string;
  services: Array<{
    name: string;
    description: string;
    keywords: string[];
  }>;
  icp: {
    targetIndustries: string[];
    targetCompanySizes: string[];
    targetLocations: string[];
    buyerTitles: string[];
    keywords: string[];
  };
  defaultRequirementText: string;
  topLeadId: string;
  topLeadName: string;
  topLeadCompany: string;
}

export const VERTICAL_PRESETS: VerticalPreset[] = [
  {
    id: "sharepoint",
    name: "SharePoint & Modern Workplace",
    shortName: "SharePoint / M365",
    category: "general",
    companyName: "Futurrizon IT Solutions",
    focus: "SharePoint & Microsoft 365 Enterprise Solutions",
    companyDescription: "Specialized IT consultancy delivering SharePoint Online architecture, M365 migrations, and enterprise Power Platform automation.",
    services: [
      { name: "SharePoint Online Implementation", description: "Custom intranet portals, document governance and setup", keywords: ["SharePoint", "Intranet", "Document Management"] },
      { name: "Microsoft 365 Migration", description: "Legacy system migration from on-premise SharePoint 2013/2016 to M365", keywords: ["Migration", "M365", "Exchange"] },
      { name: "Workflow & Power Platform Automation", description: "Automating manual business processes via Power Automate and Power Apps", keywords: ["Power Automate", "Power Apps", "Workflow"] }
    ],
    icp: {
      targetIndustries: ["Business Services", "Healthcare", "Financial Services", "Logistics"],
      targetCompanySizes: ["51-200", "201-500", "501-1000", "1001-5000"],
      targetLocations: ["United Kingdom", "United States", "Europe", "Singapore"],
      buyerTitles: ["Head of Digital Workplace", "CIO", "Director of IT", "VP of Enterprise Technology"],
      keywords: ["SharePoint", "Microsoft 365", "Migration", "Intranet", "Power Automate"]
    },
    defaultRequirementText: "Looking for a reliable and experienced SharePoint implementation partner to support an upcoming project focused on collaboration, document management and workflow automation. Key requirements include SharePoint Online setup, custom application development, Microsoft 365 integration, migration from legacy systems, user training and post-go-live support. We are looking to move forward quickly.",
    topLeadId: "lead_001",
    topLeadName: "Elena Carter",
    topLeadCompany: "Northstar Operations"
  },
  {
    id: "healthcare_it",
    name: "Healthcare IT & EHR/EMR Integration",
    shortName: "Healthcare IT & EHR",
    category: "medical",
    companyName: "MedVantage Health Informatics",
    focus: "Clinical EHR Integration & HIPAA-Compliant Healthcare Cloud",
    companyDescription: "Specialized health informatics consultancy engineering FHIR/HL7 clinical data bridges, Epic/Cerner EHR integration, and HIPAA cloud infrastructure.",
    services: [
      { name: "Epic & Cerner EHR Integration", description: "Bidirectional FHIR and HL7 data exchange for clinical hospital portals", keywords: ["FHIR", "HL7", "Epic", "Cerner", "EHR", "EMR"] },
      { name: "HIPAA-Compliant Cloud Infrastructure", description: "Secure AWS/Azure clinical data architectures with BAA validation", keywords: ["HIPAA", "HITECH", "BAA", "Clinical Cloud"] },
      { name: "Telehealth & Patient Portal Engineering", description: "Secure video consultation pipelines and remote patient monitoring APIs", keywords: ["Telehealth", "Patient Portal", "RPM"] }
    ],
    icp: {
      targetIndustries: ["Hospital Networks", "Health Systems", "Clinical Laboratories", "Digital Health"],
      targetCompanySizes: ["201-500", "501-1000", "1001-5000", "5000+"],
      targetLocations: ["United States", "United Kingdom", "Canada"],
      buyerTitles: ["Chief Medical Information Officer", "VP of Health Informatics", "Director of Clinical Applications", "CIO"],
      keywords: ["EHR", "EMR", "Epic", "Cerner", "FHIR", "HIPAA", "Clinical Data", "HL7"]
    },
    defaultRequirementText: "RFP Issued: Urgent health system clinical workflow modernization. Seeking certified healthcare IT partner to build bidirectional FHIR and HL7 integration between our Epic Systems EHR and clinical analytics portal under strict HIPAA and HITECH compliance. Must sign BAA and complete security audit within 60 days.",
    topLeadId: "lead_med_01",
    topLeadName: "Dr. Aris Thorne",
    topLeadCompany: "St. Jude Regional Health System"
  },
  {
    id: "cloud_devops",
    name: "Cloud Architecture & DevOps",
    shortName: "Cloud & DevOps",
    category: "tech",
    companyName: "StratusScale Cloud Advisory",
    focus: "Multi-Cloud Migration, Kubernetes & Infrastructure as Code",
    companyDescription: "Enterprise cloud consultancy delivering multi-region AWS/Azure migrations, Kubernetes orchestration, and zero-trust DevSecOps pipelines.",
    services: [
      { name: "AWS & Azure Cloud Migration", description: "Legacy monolithic application re-platforming to cloud-native microservices", keywords: ["AWS", "Azure", "Cloud Migration", "Microservices"] },
      { name: "Kubernetes & EKS Orchestration", description: "Production Kubernetes cluster deployment with automated scaling and service mesh", keywords: ["Kubernetes", "EKS", "AKS", "Docker"] },
      { name: "Infrastructure as Code & CI/CD", description: "Terraform automation, GitHub Actions pipelines, and SOC 2 compliance", keywords: ["Terraform", "CI/CD", "DevOps", "SOC 2"] }
    ],
    icp: {
      targetIndustries: ["SaaS & Software", "FinTech", "E-Commerce & Retail", "Media & Gaming"],
      targetCompanySizes: ["51-200", "201-500", "501-1000", "1001-5000"],
      targetLocations: ["United States", "Europe", "Canada", "Australia"],
      buyerTitles: ["VP of Cloud Infrastructure", "CTO", "Head of DevOps", "Director of Site Reliability"],
      keywords: ["AWS", "Azure", "Kubernetes", "Cloud Migration", "Terraform", "DevOps", "Docker"]
    },
    defaultRequirementText: "Seeking an enterprise Cloud Architecture partner to lead our migration from legacy on-premises VMware data centers to AWS EKS with Terraform Infrastructure-as-Code. Must implement automated multi-region failover, Zero-Trust networking, and SOC 2 Type II audit logging across 45 microservices.",
    topLeadId: "lead_tech_01",
    topLeadName: "Alex Rivera",
    topLeadCompany: "CloudScale Systems"
  },
  {
    id: "enterprise_ai",
    name: "Enterprise AI & Agentic Systems",
    shortName: "AI / ML Systems",
    category: "tech",
    companyName: "Synthetix AI Solutions",
    focus: "Enterprise LLM Engineering, RAG Pipelines & Multi-Agent Workflows",
    companyDescription: "Applied AI engineering group building production RAG pipelines, fine-tuned domain models, and autonomous multi-agent operational workflows.",
    services: [
      { name: "Production RAG & Knowledge Retrieval", description: "Sub-second semantic search over private enterprise data lakes with vector databases", keywords: ["RAG", "Vector DB", "Embeddings", "Semantic Search"] },
      { name: "Multi-Agent Workflow Automation", description: "Autonomous multi-agent orchestration for sales, support, and financial operations", keywords: ["Agentic AI", "Autonomous Agents", "Workflow"] },
      { name: "Private LLM Fine-Tuning & Deployment", description: "On-premise and VPC deployment of open weights models with vLLM / Groq LPU acceleration", keywords: ["LLM", "Fine-Tuning", "Groq LPU", "vLLM"] }
    ],
    icp: {
      targetIndustries: ["Enterprise Tech", "Financial Services", "LegalTech", "Healthcare Informatics"],
      targetCompanySizes: ["101-500", "501-1000", "1001-5000", "5000+"],
      targetLocations: ["United States", "United Kingdom", "Germany", "Singapore"],
      buyerTitles: ["Chief AI Officer", "VP of Artificial Intelligence", "Head of Machine Learning", "CTO"],
      keywords: ["AI", "LLM", "RAG", "Vector Database", "Machine Learning", "Autonomous Agents"]
    },
    defaultRequirementText: "Looking for an applied AI consultancy to build an enterprise-grade agentic knowledge assistant integrated with our proprietary PostgreSQL and Snowflake data lake. Key requirements include sub-200ms latency, high retrieval precision with rerankers, guardrail filtering, and audit logging for sensitive customer records.",
    topLeadId: "lead_tech_02",
    topLeadName: "Dr. Maya Lin",
    topLeadCompany: "Apex Neural Technologies"
  },
  {
    id: "medtech_fda",
    name: "MedTech & FDA Medical Software",
    shortName: "MedTech & Devices",
    category: "medical",
    companyName: "BioPulse Regulatory Engineering",
    focus: "FDA SaMD Compliance, IoMT Telemetry & ISO 13485 Quality Systems",
    companyDescription: "Accredited medical device software engineering firm specializing in IEC 62304 compliant firmware, IoMT telemetry, and FDA 510(k) software clearance.",
    services: [
      { name: "FDA SaMD & IEC 62304 Compliance", description: "Software as a Medical Device architecture, risk management and regulatory documentation", keywords: ["SaMD", "FDA 510k", "IEC 62304", "ISO 13485"] },
      { name: "IoMT Connected Device Telemetry", description: "Encrypted Bluetooth/Cellular telemetry pipelines for wearable medical monitors", keywords: ["IoMT", "Wearables", "Biometric Telemetry", "Bluetooth"] },
      { name: "Clinical Trial Electronic Data Capture", description: "21 CFR Part 11 compliant data capture and audit trails for decentralized trials", keywords: ["21 CFR Part 11", "EDC", "Clinical Trials"] }
    ],
    icp: {
      targetIndustries: ["Medical Device Manufacturers", "Biotech & Diagnostics", "Pharmaceuticals", "Digital Therapeutics"],
      targetCompanySizes: ["51-200", "201-500", "501-1000"],
      targetLocations: ["United States", "Germany", "Switzerland", "Japan"],
      buyerTitles: ["VP of Medical Software", "Director of Regulatory Affairs", "Head of Quality Assurance", "Chief Medical Officer"],
      keywords: ["Medical Device", "FDA", "IEC 62304", "SaMD", "IoMT", "Clinical Trial"]
    },
    defaultRequirementText: "RFP: Seeking an accredited medical software engineering firm to develop cloud telemetry firmware update and real-time patient vital sign streaming for a wearable cardiac monitor. Solution must strictly comply with FDA 21 CFR Part 11, IEC 62304 Class B, and ISO 13485 requirements.",
    topLeadId: "lead_med_02",
    topLeadName: "Sarah Jenkins",
    topLeadCompany: "BioPulse Diagnostics"
  },
  {
    id: "fintech_banking",
    name: "FinTech & Core Banking Modernization",
    shortName: "FinTech & Banking",
    category: "fintech",
    companyName: "Axiom FinTech Consulting",
    focus: "ISO 20022 Real-Time Payment Ledgers, Fraud AI & Core Banking",
    companyDescription: "Banking systems engineering group modernizing legacy financial ledgers, real-time payment gateways, and PCI-DSS Level 1 payment infrastructure.",
    services: [
      { name: "Real-Time Payment Gateways (ISO 20022)", description: "High-throughput payment orchestration supporting FedNow, SEPA Inst, and RTP", keywords: ["ISO 20022", "Payments", "FedNow", "SEPA", "RTP"] },
      { name: "Core Banking Ledger Modernization", description: "Migrating legacy COBOL/AS400 core banking engines to event-driven microservices", keywords: ["Core Banking", "Ledger", "Event-Driven", "Kafka"] },
      { name: "AI Fraud Detection & AML", description: "Sub-10ms transaction anomaly detection and automated anti-money laundering screening", keywords: ["Fraud Detection", "AML", "Compliance", "PCI-DSS"] }
    ],
    icp: {
      targetIndustries: ["Commercial Banks", "Neobanks & Digital Banks", "Payment Processors", "WealthTech"],
      targetCompanySizes: ["201-500", "501-1000", "1001-5000", "5000+"],
      targetLocations: ["United States", "United Kingdom", "Europe", "Singapore"],
      buyerTitles: ["Head of Core Banking Architecture", "Chief Technology Officer", "VP of Payment Infrastructure", "Head of FinTech"],
      keywords: ["Core Banking", "Payments", "ISO 20022", "FinTech", "PCI-DSS", "Fraud AI"]
    },
    defaultRequirementText: "RFP: Modernizing our retail banking core transaction ledger to a real-time event-driven microservices architecture. Requirements include full ISO 20022 messaging compliance, FedNow real-time rails integration, sub-30ms authorization latency, and PCI-DSS Level 1 certified tokenization.",
    topLeadId: "lead_fin_01",
    topLeadName: "Vikram Malhotra",
    topLeadCompany: "Horizon Financial Global"
  }
];

export const VERTICAL_ANCHOR = {
  companyName: VERTICAL_PRESETS[0].companyName,
  focus: VERTICAL_PRESETS[0].focus,
  services: VERTICAL_PRESETS[0].services.map(s => s.name)
};


export const COLOR_TOKENS = {
  canvas: "#F5F7FA",
  surface: "#FFFFFF",
  darknav: "#11161F",
  border: "#EAEFF5",
  textPrimary: "#0F172A",
  textSecondary: "#475569",
  textMuted: "#64748B",
  brand: "#CEF500",
  brandHover: "#BEE300",
  brandTint: "#F4FDCE",
  accent: "#8B5CF6",
  accentHover: "#7C3AED",
  accentTint: "#F3E8FF",
  coral: "#FF6B6B",
  coralTint: "#FEF2F2",
  evidence: "#06B6D4",
  evidenceTint: "#ECFEFF",
  success: "#10B981",
  successTint: "#ECFDF5",
  warning: "#F59E0B",
  warningTint: "#FFFBEB",
  danger: "#EF4444",
  dangerTint: "#FEF2F2"
};
