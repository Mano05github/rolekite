import { useCallback, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { ChevronDown, Menu, Search, X } from "lucide-react";
import { Activity, Applications, Assistant, Today } from "./work";
import { Companies, Jobs, Profile } from "./views";
import { Settings } from "./Settings";
import { api, go, label, tabs } from "./client";
import type { Session, Tab, User, Workspace } from "./client";
import { Brand, Login, Modal } from "./ui";
import "./live.css";
function route() {
  const [, raw = "", id = ""] = location.hash.split("/");
  const n = tabs.find((t) => t.toLowerCase() === raw.toLowerCase()) || "Today";
  return { tab: n, id: decodeURIComponent(id) };
}
function Desk({ u, logout }: { u: User; logout: () => Promise<void> }) {
  const [r, setRoute] = useState(route),
    [w, setW] = useState<Workspace | null>(null),
    [error, err] = useState(""),
    [menu, setMenu] = useState(false),
    [search, setSearch] = useState(false),
    [q, setQ] = useState(""),
    [network, setNet] = useState(false);
  const seq = useRef(0),
    req = useRef(0),
    main = useRef<HTMLElement>(null),
    menuRef = useRef<HTMLButtonElement>(null);
  const load = useCallback(async () => {
    const n = ++req.current;
    try {
      const next = await api<Workspace>("workspace");
      if (n === req.current) {
        setW(next);
        seq.current = next.events[0]?.seq || 0;
        setNet(false);
      }
    } catch (e) {
      setNet(true);
      err((e as Error).message);
    }
  }, []);
  useEffect(() => {
    let es: EventSource | undefined;
    let timer: ReturnType<typeof setInterval> | undefined;
    let gone = false;
    void load().then(() => {
      if (gone) return;
      es = new EventSource("/api/events?after=" + seq.current);
      let pending = false;
      es.onmessage = () => {
        if (!pending) {
          pending = true;
          setTimeout(() => {
            pending = false;
            if (!gone) void load();
          }, 120);
        }
      };
      es.onerror = () => setNet(true);
      es.onopen = () => setNet(false);
      timer = setInterval(() => {
        if (!document.hidden) void load();
      }, 20000);
    });
    return () => {
      gone = true;
      es?.close();
      clearInterval(timer);
    };
  }, [load]);
  useEffect(() => {
    const hash = () => {
      setRoute(route());
      setMenu(false);
      setSearch(false);
      err("");
      window.scrollTo(0, 0);
      main.current?.focus();
    };
    const hot = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        setSearch((x) => !x);
      }
      if (e.key === "Escape") {
        setMenu(false);
        menuRef.current?.focus();
      }
    };
    window.addEventListener("hashchange", hash);
    window.addEventListener("keydown", hot);
    return () => {
      window.removeEventListener("hashchange", hash);
      window.removeEventListener("keydown", hot);
    };
  }, []);
  const permitted = tabs.filter((t) => t !== "Settings" || u.role === "admin");
  const tab = permitted.includes(r.tab) ? r.tab : "Today";
  const change = async (url: string, method = "POST", payload?: unknown) => {
    try {
      err("");
      await api(url, method, payload);
      await load();
      return true;
    } catch (e) {
      const msg = (e as Error).message;
      err(msg);
      window.dispatchEvent(new CustomEvent("meridian-error", { detail: msg }));
      return false;
    }
  };
  const nav = (s: Tab) => (
    <a
      aria-current={tab === s ? "page" : undefined}
      key={s}
      href={"#/" + s}
      onClick={() => setMenu(false)}
    >
      {label(s)}
    </a>
  );
  const matches = w
    ? [
        ...permitted.map((t) => ({ text: label(t), dest: t })),
        ...w.job.map((j) => ({
          text: j.title + " · " + j.company,
          dest: "Jobs/" + j.id,
        })),
        ...w.company.map((c) => ({ text: c.name, dest: "Companies/" + c.id })),
      ]
        .filter((v) => v.text.toLowerCase().includes(q.toLowerCase()))
        .slice(0, 14)
    : [];
  return (
    <>
      <a
        className="skip"
        href="#main"
        onClick={(e) => {
          e.preventDefault();
          main.current?.focus();
        }}
      >
        Skip to content
      </a>
      <header className="mast">
        <a className="home" aria-label="Meridian home" href="#/Today">
          <Brand />
        </a>
        <nav className="mainnav" aria-label="Main destinations">
          {permitted.slice(0, 5).map(nav)}
        </nav>
        <div className="tools">
          <button
            className="icon"
            onClick={() => {
              setQ("");
              setSearch(true);
            }}
            aria-label="Search workspace"
          >
            <Search size={18} />
          </button>
          <button
            className="workspace-menu"
            ref={menuRef}
            onClick={() => setMenu(!menu)}
            aria-expanded={menu}
            aria-label="Workspace menu"
          >
            <span>Workspace</span>
            <ChevronDown size={14} />
            <Menu className="mobilemenu" size={19} />
          </button>
        </div>
        {menu && (
          <nav className="flyout" aria-label="Workspace tools">
            <div className="mobnav">{permitted.slice(0, 5).map(nav)}</div>
            {permitted.slice(5).map(nav)}
            <button onClick={logout}>Sign out</button>
          </nav>
        )}
      </header>
      <main id="main" ref={main} tabIndex={-1} className="canvas">
        {network && (
          <div className="notice" role="status">
            Reconnecting to workspace…
          </div>
        )}
        {error && (
          <div className="alert" role="alert">
            <span>{error}</span>
            <button
              className="icon"
              onClick={() => err("")}
              aria-label="Dismiss message"
            >
              <X size={16} />
            </button>
          </div>
        )}
        {!w ? (
          <p>Loading workspace…</p>
        ) : tab === "Today" ? (
          <Today w={w} change={change} />
        ) : tab === "Jobs" ? (
          <Jobs w={w} id={r.id} change={change} />
        ) : tab === "Companies" ? (
          <Companies w={w} id={r.id} change={change} />
        ) : tab === "Applications" ? (
          <Applications w={w} id={r.id} change={change} />
        ) : tab === "Assistant" ? (
          <Assistant w={w} id={r.id} change={change} />
        ) : tab === "Activity" ? (
          <Activity w={w} change={change} />
        ) : tab === "Profile" ? (
          <Profile w={w} change={change} />
        ) : (
          <Settings />
        )}
      </main>
      {search && (
        <Modal title="Search workspace" close={() => setSearch(false)}>
          <label className="field">
            Page, role or company
            <input autoFocus value={q} onChange={(e) => setQ(e.target.value)} />
          </label>
          {matches.map((v, i) => (
            <a
              className="listrow"
              href={"#/" + v.dest}
              key={i}
              onClick={() => setSearch(false)}
            >
              {v.text}
            </a>
          ))}
        </Modal>
      )}
    </>
  );
}
function App() {
  const [s, set] = useState<Session | null>(null),
    [err, error] = useState("");
  const refresh = useCallback(async () => {
    try {
      set(await api<Session>("session"));
      error("");
    } catch (e) {
      error((e as Error).message);
    }
  }, []);
  useEffect(() => {
    void refresh();
    window.addEventListener("meridian-session", refresh);
    return () => window.removeEventListener("meridian-session", refresh);
  }, [refresh]);
  if (err && !s)
    return (
      <main className="auth-shell">
        <Brand />
        <h1>Workspace unavailable</h1>
        <p>{err}</p>
        <button className="btn" onClick={refresh}>
          Reconnect
        </button>
      </main>
    );
  if (!s)
    return (
      <main className="auth-shell">
        <Brand />
        <p role="status">Opening workspace…</p>
      </main>
    );
  return s.user ? (
    <Desk
      key={s.user.id}
      u={s.user}
      logout={async () => {
        await api("logout", "POST");
        go("Today");
        await refresh();
      }}
    />
  ) : (
    <Login session={s} done={refresh} />
  );
}
createRoot(document.getElementById("root")!).render(<App />);
