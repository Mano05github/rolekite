export type Page =
  | "Today"
  | "Jobs"
  | "Companies"
  | "Applications"
  | "Assistant"
  | "Activity"
  | "Profile & CV";
export const paths: Record<Page, string> = {
  Today: "today",
  Jobs: "jobs",
  Companies: "companies",
  Applications: "applications",
  Assistant: "assistant",
  Activity: "activity",
  "Profile & CV": "profile",
};

export interface Role {
  id: string;
  company: string;
  title: string;
  country: string;
  mark: string;
  pay: string;
  eligible: boolean;
  hours: string;
  domain: string;
  source: string;
  posting: string;
  brief: string;
  proof: string;
}
export const roles: Role[] = [
  {
    id: "alder",
    company: "Alder Tools",
    title: "Junior Backend Engineer",
    country: "United Kingdom",
    mark: "alder",
    pay: "Salary undisclosed",
    eligible: true,
    hours: "3 hours of UK overlap",
    domain: "Developer tools",
    source: "Company careers page",
    posting:
      "This is a permanent engineering role. We employ team members based in India through our employer of record.",
    brief:
      "Build Python services for a small team making developer tools. Work includes maintaining REST endpoints and improving automated tests.",
    proof:
      "The sample profile includes a Django API with request validation and integration tests.",
  },
  {
    id: "loom",
    company: "Loomfield",
    title: "Applied AI Engineer",
    country: "United States",
    mark: "loom",
    pay: "Local pay range unavailable",
    eligible: false,
    hours: "US Eastern overlap",
    domain: "Search infrastructure",
    source: "Product Hunt launch",
    posting:
      "We are a globally distributed team hiring a full-time engineer to build retrieval and evaluation features.",
    brief:
      "Help a search team evaluate retrieval quality and improve its document pipeline. The posting leaves the local employment arrangement open.",
    proof:
      "The sample profile describes a retrieval design. It has no evidence of a deployed production system.",
  },
  {
    id: "arc",
    company: "Arcline",
    title: "Software Engineer, Platform",
    country: "Germany",
    mark: "arc",
    pay: "€32,000–40,000 / year",
    eligible: true,
    hours: "Central European hours",
    domain: "Workflow software",
    source: "Official ATS board",
    posting:
      "This permanent India-based employee role has an annual gross range of EUR 32,000 to 40,000. Settlement currency is confirmed at offer.",
    brief:
      "Work on the team’s internal APIs and background jobs. The role welcomes engineers in the first two years of their career.",
    proof:
      "A background processing project in the sample profile supports the API requirement. Queue operations need discussion.",
  },
  {
    id: "field",
    company: "Fieldnote",
    title: "Python Engineer",
    country: "United Kingdom",
    mark: "field",
    pay: "£26,000–32,000 / year",
    eligible: true,
    hours: "Flexible with UK overlap",
    domain: "Data platforms",
    source: "Official ATS board",
    posting:
      "We hire permanent employees in India through our local entity. The published GBP range applies to this requisition.",
    brief:
      "Build ingestion tools and data quality checks. The team is looking for familiarity with Python, SQL and reliable test fixtures.",
    proof:
      "The sample profile contains Python and relational-data projects with reproducible tests.",
  },
];

export type PacketStatus = "In review" | "Approved";
export type Activity = {
  id: string;
  title: string;
  detail: string;
  time: string;
  target: string;
};
export const initialEvents: Activity[] = [
  {
    id: "draft",
    title: "Prepared the Alder Tools application",
    detail: "Alder Tools · Junior Backend Engineer",
    time: "08:12",
    target: "applications/alder",
  },
  {
    id: "terms",
    title: "Checked four openings",
    detail: "3 eligible openings · 1 needs clarification",
    time: "08:06",
    target: "jobs",
  },
  {
    id: "scout",
    title: "Source listings refreshed",
    detail: "4 listings from company boards and the watchlist",
    time: "08:04",
    target: "jobs",
  },
];
export const preferences = [
  "Permanent employment",
  "Early-career roles",
  "Any timezone",
];
export const sampleQuestion =
  "Does your team hire India-based engineers as permanent employees for this opening?";
