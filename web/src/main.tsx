import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity as Pulse,
  ArrowRight,
  ArrowUpRight,
  Bookmark,
  BriefcaseBusiness,
  Building2,
  Check,
  CheckCheck,
  ChevronRight,
  CircleHelp,
  FileText,
  Folder,
  ListFilter,
  Menu,
  MessageSquare,
  Search,
  Send,
  Sun,
  Upload,
  X,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import {
  initialEvents,
  paths,
  preferences,
  roles,
  sampleQuestion,
} from "./data";
import type { Activity, Page, PacketStatus, Role } from "./data";
import "./style.css";

const icons: Record<Page, LucideIcon> = {
  Today: Sun,
  Jobs: BriefcaseBusiness,
  Companies: Building2,
  Applications: Folder,
  Assistant: MessageSquare,
  Activity: Pulse,
  "Profile & CV": FileText,
};
const primary: Page[] = [
  "Today",
  "Jobs",
  "Companies",
  "Applications",
  "Assistant",
];
type Workspace = {
  saved: string[];
  packets: Record<string, PacketStatus>;
  events: Activity[];
  outreach: boolean;
  cvName: string;
};
const defaults: Workspace = {
  saved: [],
  packets: { alder: "In review" },
  events: initialEvents,
  outreach: false,
  cvName: "",
};
const key = "meridian.design.workspace.v1";
function loadWorkspace(): Workspace {
  try {
    const state = JSON.parse(
      localStorage.getItem(key) || "null",
    ) as Partial<Workspace> | null;
    if (
      !state ||
      !Array.isArray(state.saved) ||
      !Array.isArray(state.events) ||
      !state.packets ||
      typeof state.packets !== "object"
    )
      return defaults;
    const validIds = new Set(roles.map((role) => role.id));
    const packets = Object.fromEntries(
      Object.entries(state.packets).filter(
        ([id, status]) =>
          validIds.has(id) && (status === "Approved" || status === "In review"),
      ),
    );
    return {
      saved: [...new Set(state.saved.filter((id) => validIds.has(id)))],
      packets,
      events: state.events.filter(
        (event) =>
          event &&
          ["id", "title", "detail", "time", "target"].every(
            (prop) => typeof event[prop as keyof Activity] === "string",
          ),
      ),
      outreach: state.outreach === true,
      cvName: typeof state.cvName === "string" ? state.cvName : "",
    };
  } catch {
    return defaults;
  }
}
function readRoute() {
  const [slug, id] = location.hash.replace(/^#\/?/, "").split("/");
  const page =
    (Object.keys(paths) as Page[]).find((name) => paths[name] === slug) ||
    "Today";
  return { page, id: roles.some((job) => job.id === id) ? id : undefined };
}
function href(page: Page, id?: string) {
  return "#/" + paths[page] + (id ? "/" + id : "");
}
function now() {
  return new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date());
}
function Brand() {
  return (
    <div className="brand">
      <span className="compass-mark" aria-hidden="true" />
      Meridian
    </div>
  );
}
function CompanyMark({ role }: { role: Role }) {
  return (
    <span aria-hidden="true" className={"company-mark " + role.mark}>
      <i />
      <b />
    </span>
  );
}
function Status({ ok }: { ok: boolean }) {
  return (
    <span className={"status " + (ok ? "ok" : "unclear")}>
      {ok ? <Check size={12} /> : <CircleHelp size={12} />}{" "}
      {ok ? "Hires in India" : "India hiring unconfirmed"}
    </span>
  );
}
function LinkAction({
  page,
  id,
  children,
}: {
  page: Page;
  id?: string;
  children: React.ReactNode;
}) {
  return (
    <a className="text-action" href={href(page, id)}>
      {children}
      <ArrowUpRight size={14} />
    </a>
  );
}
function SectionHeading({
  title,
  action,
}: {
  title: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="section-heading">
      <h2>{title}</h2>
      {action}
    </div>
  );
}
function Empty({ text }: { text: string }) {
  return <p className="empty">{text}</p>;
}
function App() {
  const [route, setRoute] = useState(readRoute),
    [ws, setWs] = useState<Workspace>(loadWorkspace);
  const [search, setSearch] = useState(false),
    [more, setMore] = useState(false),
    [notice, setNotice] = useState("");
  const main = useRef<HTMLElement>(null),
    moreButton = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (more)
      document.querySelector<HTMLAnchorElement>("#more-menu a")?.focus();
  }, [more]);
  useEffect(() => {
    function routeChange() {
      setRoute(readRoute());
      setMore(false);
      window.scrollTo(0, 0);
      main.current?.focus({ preventScroll: true });
    }
    window.addEventListener("hashchange", routeChange);
    return () => window.removeEventListener("hashchange", routeChange);
  }, []);
  useEffect(() => {
    document.title = route.page + " · Meridian";
  }, [route.page]);
  useEffect(() => {
    try {
      localStorage.setItem(key, JSON.stringify(ws));
    } catch {
      setNotice(
        "Browser storage is unavailable. Changes will last for this session.",
      );
    }
  }, [ws]);
  useEffect(() => {
    function keys(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearch((value) => !value);
      }
      if (e.key === "Escape" && more) {
        setMore(false);
        moreButton.current?.focus();
      }
    }
    window.addEventListener("keydown", keys);
    return () => window.removeEventListener("keydown", keys);
  }, [more]);
  useEffect(() => {
    if (!notice) return;
    const t = setTimeout(() => setNotice(""), 3500);
    return () => clearTimeout(t);
  }, [notice]);
  function bookmark(role: Role) {
    const has = ws.saved.includes(role.id);
    setWs((value) => ({
      ...value,
      saved: value.saved.includes(role.id)
        ? value.saved.filter((id) => id !== role.id)
        : [...value.saved, role.id],
    }));
    setNotice(has ? "Removed from saved roles." : "Saved to your shortlist.");
  }
  function record(
    patch: Partial<Workspace>,
    title: string,
    detail: string,
    target: string,
  ) {
    setWs((value) => ({
      ...value,
      ...patch,
      events: [
        { id: crypto.randomUUID(), time: now(), title, detail, target },
        ...value.events,
      ],
    }));
    setNotice(title);
  }
  function makePacket(role: Role) {
    if (!role.eligible) return;
    if (!ws.packets[role.id])
      record(
        { packets: { ...ws.packets, [role.id]: "In review" } },
        "Application packet prepared",
        role.company,
        paths.Applications + "/" + role.id,
      );
    location.hash = href("Applications", role.id);
  }
  function nav(page: Page) {
    const Icon = icons[page];
    const count =
      page === "Applications"
        ? Object.values(ws.packets).filter((s) => s === "In review").length
        : 0;
    return (
      <a
        key={page}
        href={href(page)}
        className={"nav-item " + (route.page === page ? "current" : "")}
        aria-current={route.page === page ? "page" : undefined}
        onClick={() => setMore(false)}
      >
        <Icon size={17} />
        <span>{page}</span>
        {count > 0 && <small>{count}</small>}
      </a>
    );
  }
  const selected = roles.find((job) => job.id === route.id);
  const shared = { ws, bookmark };
  return (
    <div className="app">
      <a
        href="#main"
        className="skip"
        onClick={(e) => {
          e.preventDefault();
          main.current?.focus();
        }}
      >
        Skip to content
      </a>
      <aside className="sidebar">
        <a
          className="brand-home"
          href={href("Today")}
          aria-label="Meridian home"
        >
          <Brand />
        </a>
        <nav className="primary-nav" aria-label="Workspace">
          {primary.map(nav)}
        </nav>
        <div className="sidebar-foot">
          <nav aria-label="Workspace tools">
            {nav("Activity")}
            {nav("Profile & CV")}
          </nav>
          <a className="workspace-account" href={href("Profile & CV")}>
            <span className="account-mark">M</span>
            <span>
              <strong>My workspace</strong>
              <small>Demo profile</small>
            </span>
            <ChevronRight size={14} />
          </a>
        </div>
      </aside>
      <div className="workarea">
        <header className="topbar">
          <div className="breadcrumbs">
            <span>Job search</span>
            <span className="slash">/</span>
            <strong>{route.page}</strong>
          </div>
          <div className="mobile-brand">
            <Brand />
          </div>
          <button className="search-launch" onClick={() => setSearch(true)}>
            <Search size={15} />
            <span>Search workspace</span>
            <kbd>Ctrl K</kbd>
          </button>
        </header>
        <main id="main" ref={main} tabIndex={-1} className="main">
          {route.page === "Today" && <Today {...shared} />}
          {route.page === "Jobs" &&
            (selected ? (
              <JobDetail role={selected} {...shared} makePacket={makePacket} />
            ) : (
              <Jobs {...shared} />
            ))}
          {route.page === "Companies" && (
            <Companies role={selected || roles[1]} ws={ws} record={record} />
          )}
          {route.page === "Applications" && (
            <Applications selected={selected} ws={ws} record={record} />
          )}
          {route.page === "Assistant" && <Assistant ws={ws} role={selected} />}
          {route.page === "Activity" && <ActivityPage ws={ws} />}
          {route.page === "Profile & CV" && <Profile ws={ws} record={record} />}
        </main>
      </div>
      {more && (
        <nav
          id="more-menu"
          className="more-menu"
          aria-label="More destinations"
        >
          {nav("Companies")}
          {nav("Activity")}
          {nav("Profile & CV")}
        </nav>
      )}
      <nav className="mobile-nav" aria-label="Mobile navigation">
        {(["Today", "Jobs", "Assistant", "Applications"] as Page[]).map(nav)}
        <button
          ref={moreButton}
          className={
            ["Companies", "Activity", "Profile & CV"].includes(route.page)
              ? "current"
              : ""
          }
          aria-expanded={more}
          aria-controls={more ? "more-menu" : undefined}
          onClick={() => setMore(!more)}
        >
          <Menu size={17} />
          More
        </button>
      </nav>
      <div role="status" className={notice ? "toast active" : "toast"}>
        {notice && (
          <>
            <Check size={15} />
            {notice}
          </>
        )}
      </div>
      {search && <SearchDialog onClose={() => setSearch(false)} />}
    </div>
  );
}
type Shared = { ws: Workspace; bookmark: (role: Role) => void };
type RecordChange = (
  patch: Partial<Workspace>,
  title: string,
  detail: string,
  target: string,
) => void;
function SaveButton({ role, ws, bookmark }: Shared & { role: Role }) {
  const saved = ws.saved.includes(role.id);
  return (
    <button
      className={"icon-button save " + (saved ? "is-saved" : "")}
      aria-label={(saved ? "Unsave " : "Save ") + role.title}
      aria-pressed={saved}
      onClick={() => bookmark(role)}
    >
      <Bookmark size={17} fill={saved ? "currentColor" : "none"} />
    </button>
  );
}
function JobRow({ role, ...shared }: Shared & { role: Role }) {
  return (
    <div className="job-row">
      <a className="role-link" href={href("Jobs", role.id)}>
        <CompanyMark role={role} />
        <span>
          <strong>{role.title}</strong>
          <small>
            {role.company}
            <i>·</i>
            {role.country}
          </small>
        </span>
      </a>
      <div className="job-terms">
        <span className="job-pay">{role.pay}</span>
        <Status ok={role.eligible} />
      </div>
      <SaveButton role={role} {...shared} />
    </div>
  );
}
function Today({ ws, bookmark }: Shared) {
  const [tab, setTab] = useState("All roles");
  const list =
    tab === "Saved" ? roles.filter((r) => ws.saved.includes(r.id)) : roles;
  const pending = roles.filter((r) => ws.packets[r.id] === "In review");
  const eligible = roles.filter((r) => r.eligible).length;
  return (
    <>
      <header className="desk-heading">
        <div className="desk-intro">
          <a className="edition-date" href={href("Activity")}>
            Last search on <time dateTime="2026-12-15">15 December 2026</time>
          </a>
          <h1>Your job search</h1>
          <p>
            {eligible} of {roles.length} postings say you can work from India.
          </p>
        </div>
        <div className="desk-map" aria-hidden="true" />
      </header>
      <div className="dashboard-columns">
        <section className="shortlist">
          <SectionHeading
            title="Shortlist"
            action={<LinkAction page="Jobs">All jobs</LinkAction>}
          />
          <div className="tabs" aria-label="Shortlist views">
            {["All roles", "Saved"].map((t) => (
              <button
                key={t}
                aria-pressed={tab === t}
                onClick={() => setTab(t)}
              >
                {t}{" "}
                <span>{t === "Saved" ? ws.saved.length : roles.length}</span>
              </button>
            ))}
          </div>
          {list.length ? (
            list.map((r) => (
              <JobRow key={r.id} role={r} ws={ws} bookmark={bookmark} />
            ))
          ) : (
            <Empty text="Save a role using its bookmark. It will appear here." />
          )}
        </section>
        <aside className="agenda">
          <SectionHeading title="Needs your attention" />
          {pending.length > 0 && (
            <a className="task" href={href("Applications", pending[0].id)}>
              <span className="task-icon">
                <FileText size={16} />
              </span>
              <span>
                <strong>Review your application</strong>
                <small>
                  {pending[0].company} · {pending[0].title}
                </small>
              </span>
              <ChevronRight size={15} />
            </a>
          )}
          <a className="task" href={href("Companies", "loom")}>
            <span className="task-icon amber">
              <MessageSquare size={16} />
            </span>
            <span>
              <strong>
                {ws.outreach
                  ? "Follow up with Loomfield"
                  : "Ask about hiring in India"}
              </strong>
              <small>Loomfield · Applied AI Engineer</small>
            </span>
            <ChevronRight size={15} />
          </a>
          <div className="recent">
            <SectionHeading
              title="Recent activity"
              action={<LinkAction page="Activity">View</LinkAction>}
            />
            {ws.events.slice(0, 2).map((e) => (
              <a href={"#/" + e.target} key={e.id} className="mini-event">
                <time>{e.time} IST</time>
                <span>{e.title}</span>
              </a>
            ))}
          </div>
        </aside>
      </div>
    </>
  );
}
function PageHeading({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="page-heading">
      <div>
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {action}
    </div>
  );
}
function Jobs({ ws, bookmark }: Shared) {
  const [filter, setFilter] = useState("All roles");
  const list = roles.filter(
    (r) =>
      filter === "All roles" ||
      (filter === "Saved"
        ? ws.saved.includes(r.id)
        : filter === "Hires in India"
          ? r.eligible
          : !r.eligible),
  );
  return (
    <>
      <PageHeading
        title="Jobs"
        description="Openings in your current search, with hiring terms and supporting evidence."
      />
      <div className="filters">
        <ListFilter size={17} />
        {[
          "All roles",
          "Hires in India",
          "India hiring unconfirmed",
          "Saved",
        ].map((f) => (
          <button
            key={f}
            aria-pressed={filter === f}
            onClick={() => setFilter(f)}
          >
            {f}
          </button>
        ))}
      </div>
      <div className="full-list">
        {list.map((r) => (
          <JobRow key={r.id} role={r} ws={ws} bookmark={bookmark} />
        ))}
        {!list.length && (
          <Empty text="No saved roles yet. Bookmark a job to keep it here." />
        )}
      </div>
    </>
  );
}
function JobDetail({
  role,
  ws,
  bookmark,
  makePacket,
}: Shared & { role: Role; makePacket: (r: Role) => void }) {
  return (
    <>
      <a className="back" href={href("Jobs")}>
        ← All jobs
      </a>
      <PageHeading
        title={role.title}
        description={role.company + " · " + role.country}
        action={<SaveButton role={role} ws={ws} bookmark={bookmark} />}
      />
      <div className="detail-grid">
        <div>
          <Status ok={role.eligible} />
          <h2>The role</h2>
          <p>{role.brief}</p>
          <h2>Eligibility evidence</h2>
          <blockquote>
            {role.posting}
            <cite>Sample official posting · 15 December 2026</cite>
          </blockquote>
          <h2>Profile fit</h2>
          <p>{role.proof}</p>
        </div>
        <aside className="facts">
          <h2>Employment details</h2>
          <dl>
            <dt>Pay</dt>
            <dd>{role.pay}</dd>
            <dt>Hours</dt>
            <dd>{role.hours}</dd>
            <dt>Location</dt>
            <dd>
              Remote · {role.eligible ? "India confirmed" : "India unconfirmed"}
            </dd>
          </dl>
          {role.eligible ? (
            <button className="outline-button" onClick={() => makePacket(role)}>
              {ws.packets[role.id] ? "Review packet" : "Prepare packet"}
              <ArrowRight size={15} />
            </button>
          ) : (
            <LinkAction page="Companies" id={role.id}>
              Review contact
            </LinkAction>
          )}
          <LinkAction page="Assistant" id={role.id}>
            Ask about this role
          </LinkAction>
        </aside>
      </div>
    </>
  );
}
function Companies({
  role,
  ws,
  record,
}: {
  role: Role;
  ws: Workspace;
  record: RecordChange;
}) {
  return (
    <>
      <PageHeading
        title="Companies"
        description="Your employer watchlist and outreach history."
      />
      <div className="company-layout">
        <div className="company-list">
          {roles.map((r) => (
            <a
              key={r.id}
              aria-current={r.id === role.id ? "true" : undefined}
              href={href("Companies", r.id)}
            >
              <CompanyMark role={r} />
              <span>
                <strong>{r.company}</strong>
                <small>{r.domain}</small>
              </span>
            </a>
          ))}
        </div>
        <section className="company-detail">
          <h2>{role.company}</h2>
          <p>
            {role.country} · {role.domain}
          </p>
          <dl>
            <dt>Discovered through</dt>
            <dd>{role.source}</dd>
            <dt>Open position</dt>
            <dd>
              <LinkAction page="Jobs" id={role.id}>
                {role.title}
              </LinkAction>
            </dd>
          </dl>
          {role.id === "loom" ? (
            <>
              <h3>Outreach note</h3>
              <blockquote>{sampleQuestion}</blockquote>
              <p>
                Verify the current engineering lead on LinkedIn before using
                this note.
              </p>
              <button
                disabled={ws.outreach}
                className="outline-button"
                onClick={() =>
                  record(
                    { outreach: true },
                    "Sample outreach recorded",
                    "Loomfield · Candidate-reported send",
                    "companies/loom",
                  )
                }
              >
                {ws.outreach ? (
                  <>
                    <Check size={15} /> Recorded as sent
                  </>
                ) : (
                  <>
                    Record sample send <ArrowRight size={15} />
                  </>
                )}
              </button>
            </>
          ) : (
            <>
              <h3>Employment evidence</h3>
              <blockquote>{role.posting}</blockquote>
            </>
          )}
        </section>
      </div>
    </>
  );
}
function Applications({
  selected,
  ws,
  record,
}: {
  selected?: Role;
  ws: Workspace;
  record: RecordChange;
}) {
  const [checked, setChecked] = useState(false);
  useEffect(() => setChecked(false), [selected?.id]);
  const list = roles.filter((r) => ws.packets[r.id]);
  if (!selected || !ws.packets[selected.id])
    return (
      <>
        <PageHeading
          title="Applications"
          description="Review your prepared packets and track their delivery."
        />
        <div className="full-list">
          {list.map((role) => (
            <a
              className="record-row"
              key={role.id}
              href={href("Applications", role.id)}
            >
              <CompanyMark role={role} />
              <span className="grow">
                <strong>{role.title}</strong>
                <small>{role.company}</small>
              </span>
              <span className="record-stage">{ws.packets[role.id]}</span>
              <ChevronRight size={16} />
            </a>
          ))}
        </div>
      </>
    );
  const role = selected,
    approved = ws.packets[role.id] === "Approved";
  return (
    <>
      <a className="back" href={href("Applications")}>
        ← All applications
      </a>
      <PageHeading
        title="Packet review"
        description={role.title + " · " + role.company}
      />
      <div className="detail-grid">
        <section>
          <h2>Candidate statement</h2>
          <blockquote>
            {role.proof}
            <cite>Sample profile · Version 2</cite>
          </blockquote>
          <h2>Screening answers</h2>
          <dl>
            <dt>Work location</dt>
            <dd>India</dd>
            <dt>Employment sought</dt>
            <dd>Permanent, full-time</dd>
          </dl>
          <h2>Role terms</h2>
          <p>{role.posting}</p>
        </section>
        <aside className="facts">
          <h2>Delivery</h2>
          <dl>
            <dt>Destination</dt>
            <dd>{role.company} employer form</dd>
            <dt>Packet</dt>
            <dd>Revision 1 · {approved ? "Approved" : "In review"}</dd>
            <dt>Submission</dt>
            <dd>Not submitted</dd>
          </dl>
          {approved ? (
            <p className="approval-success">
              <CheckCheck size={16} /> Approved locally. The employer form is a
              separate step.
            </p>
          ) : (
            <>
              <label className="confirm">
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={(e) => setChecked(e.target.checked)}
                />
                I reviewed this sample packet.
              </label>
              <button
                disabled={!checked}
                className="outline-button"
                onClick={() =>
                  record(
                    { packets: { ...ws.packets, [role.id]: "Approved" } },
                    "Packet approved locally",
                    role.company,
                    "applications/" + role.id,
                  )
                }
              >
                Approve packet <Check size={15} />
              </button>
            </>
          )}
        </aside>
      </div>
    </>
  );
}
type Answer = {
  q: string;
  text: string;
  link?: { page: Page; id?: string; label: string };
};
function Assistant({ ws, role }: { ws: Workspace; role?: Role }) {
  const [question, setQuestion] = useState(""),
    [messages, setMessages] = useState<Answer[]>([]);
  useEffect(() => {
    setMessages([]);
    setQuestion("");
  }, [role?.id]);
  function ask(q: string) {
    const input = q.trim();
    if (!input) return;
    const words = input.toLowerCase();
    const subject =
      roles.find((r) => words.includes(r.company.toLowerCase())) ||
      role ||
      roles[0];
    let text: string, link: Answer["link"];
    if (/saved|bookmark/.test(words)) {
      const names = roles
        .filter((r) => ws.saved.includes(r.id))
        .map((r) => r.title);
      text = names.length
        ? "Your saved roles are " + names.join(", ") + "."
        : "You have no saved roles. Select a bookmark next to a job to keep it.";
      link = { page: "Jobs", label: "Open jobs" };
    } else if (/packet|appl(y|ied|ication)|submit/.test(words)) {
      const pending = Object.values(ws.packets).filter(
        (p) => p === "In review",
      ).length;
      text =
        pending +
        " packet" +
        (pending === 1 ? " is" : "s are") +
        " awaiting review. No applications have been submitted from this sample workspace.";
      link = { page: "Applications", label: "Review applications" };
    } else if (/salary|paid|pay|compensation/.test(words)) {
      text =
        subject.company +
        " lists the following pay information: " +
        subject.pay +
        ". " +
        subject.posting;
      link = { page: "Jobs", id: subject.id, label: "View posting evidence" };
    } else if (/india|eligib|terms|hiring|remote|location/.test(words)) {
      text =
        subject.company +
        " " +
        (subject.eligible
          ? "confirms permanent employment from India. "
          : "leaves India employment unresolved. ") +
        subject.posting;
      link = { page: "Jobs", id: subject.id, label: "View posting evidence" };
    } else if (/fit|skill|experience|project/.test(words)) {
      text = subject.proof;
      link = { page: "Jobs", id: subject.id, label: "Review role fit" };
    } else {
      text =
        "This local preview can answer questions about eligibility, compensation, role fit, saved jobs and packet status. Try “Is Loomfield eligible from India?”";
    }
    setMessages((prev) => [...prev, { q: input, text, link }]);
    setQuestion("");
  }
  return (
    <>
      <PageHeading
        title="Career assistant"
        description={
          role
            ? "Working with " + role.company + " · " + role.title
            : "Ask about the records in your sample workspace."
        }
      />
      <section className="conversation">
        <div className="questions">
          {[
            role
              ? "Check role eligibility"
              : "Is Loomfield eligible from India?",
            "Which jobs have I saved?",
            "Show packet status",
          ].map((q) => (
            <button className="quiet-button" key={q} onClick={() => ask(q)}>
              {q}
              <ArrowUpRight size={13} />
            </button>
          ))}
        </div>
        <div className="transcript" aria-live="polite">
          {messages.map((m, i) => (
            <div className="exchange" key={i}>
              <h3>{m.q}</h3>
              <p>{m.text}</p>
              {m.link && (
                <LinkAction page={m.link.page} id={m.link.id}>
                  {m.link.label}
                </LinkAction>
              )}
            </div>
          ))}
        </div>
        <form
          className="composer"
          onSubmit={(e) => {
            e.preventDefault();
            ask(question);
          }}
        >
          <label htmlFor="ask">Your question</label>
          <div>
            <input
              id="ask"
              value={question}
              placeholder="Ask about a role or your search…"
              onChange={(e) => setQuestion(e.target.value)}
            />
            <button disabled={!question.trim()} aria-label="Ask question">
              <Send size={17} />
            </button>
          </div>
        </form>
      </section>
    </>
  );
}
function ActivityPage({ ws }: { ws: Workspace }) {
  return (
    <>
      <PageHeading
        title="Activity"
        description="Discovery results, packet changes and outreach recorded in this workspace."
      />
      <div className="activity-feed">
        {ws.events.map((e) => (
          <a key={e.id} href={"#/" + e.target}>
            <time>{e.time} IST</time>
            <span className="timeline-dot" />
            <span className="grow">
              <strong>{e.title}</strong>
              <small>{e.detail}</small>
            </span>
            <ChevronRight size={16} />
          </a>
        ))}
      </div>
    </>
  );
}
function Profile({ ws, record }: { ws: Workspace; record: RecordChange }) {
  const [error, setError] = useState("");
  return (
    <>
      <PageHeading
        title="Profile & CV"
        description="Candidate evidence and the preferences used for this search."
      />
      <div className="detail-grid">
        <section>
          <h2>CV review</h2>
          <div className="file-line">
            <FileText size={22} />
            <div>
              <strong>{ws.cvName || "Candidate profile · Version 2"}</strong>
              <small>
                {ws.cvName ? "Selected on this device" : "Sample profile"}
              </small>
            </div>
          </div>
          <p>
            This preview remembers only the selected filename. Document contents
            stay on your device.
          </p>
          <label className="outline-button upload">
            <Upload size={15} />
            Choose a CV
            <input
              type="file"
              accept=".pdf,.docx"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (!file) return;
                if (
                  !/\.(pdf|docx)$/i.test(file.name) ||
                  file.size > 10 * 1024 * 1024
                ) {
                  setError("Choose a PDF or DOCX up to 10 MB.");
                  return;
                }
                setError("");
                record(
                  { cvName: file.name },
                  "CV filename selected",
                  "Profile · Local selection",
                  "profile",
                );
              }}
            />
          </label>
          {error && <p role="alert">{error}</p>}
        </section>
        <aside className="facts">
          <h2>Search preferences</h2>
          <dl>
            <dt>Work location</dt>
            <dd>Remote from India</dd>
            <dt>Priorities</dt>
            {preferences.map((p) => (
              <dd key={p}>{p}</dd>
            ))}
          </dl>
        </aside>
      </div>
    </>
  );
}
function SearchDialog({ onClose }: { onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null),
    field = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  useEffect(() => {
    const el = dialog.current;
    el?.showModal();
    field.current?.focus();
    return () => el?.close();
  }, []);
  const candidates = [
    ...Object.entries(paths).map(([name, path]) => ({
      name,
      note: "Page",
      path,
    })),
    ...roles.map((r) => ({
      name: r.title,
      note: r.company,
      path: "jobs/" + r.id,
    })),
    ...roles.map((r) => ({
      name: r.company,
      note: "Company",
      path: "companies/" + r.id,
    })),
  ];
  const results = candidates
    .filter((r) =>
      (r.name + " " + r.note).toLowerCase().includes(query.toLowerCase()),
    )
    .slice(0, 9);
  return (
    <dialog
      className="search-dialog"
      ref={dialog}
      aria-label="Search workspace"
      onCancel={onClose}
      onClick={(e) => {
        if (e.target === dialog.current) onClose();
      }}
    >
      <div className="search-box">
        <div className="search-input">
          <Search size={19} />
          <input
            aria-label="Search pages, jobs and companies"
            ref={field}
            value={query}
            placeholder="Search pages, jobs and companies"
            onChange={(e) => setQuery(e.target.value)}
          />
          <button
            className="icon-button"
            onClick={onClose}
            aria-label="Close search"
          >
            <X size={18} />
          </button>
        </div>
        <div className="search-results">
          {results.map((r) => (
            <a href={"#/" + r.path} key={r.path} onClick={onClose}>
              <strong>{r.name}</strong>
              <small>{r.note}</small>
            </a>
          ))}
          {!results.length && (
            <Empty text="No matching pages, jobs or companies." />
          )}
        </div>
      </div>
    </dialog>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
