import { lazy, Suspense, useEffect, useRef, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { ArrowUpRight, Check, X } from "lucide-react";
import { api, asForm, go } from "./client";
import type { Change, Session, Tab } from "./client";
import type { Pose } from "./Robot";
const Robot = lazy(() => import("./Robot"));
export function Mascot({ pose = "idle" }: { pose?: Pose }) {
  return (
    <Suspense
      fallback={
        <div className="robot">
          <div className="robot-poster" />
        </div>
      }
    >
      <Robot pose={pose} />
    </Suspense>
  );
}
export function Brand() {
  return (
    <span className="brand">
      <i aria-hidden="true" />
      Meridian
    </span>
  );
}
export function Link({
  tab,
  id = "",
  children,
}: {
  tab: Tab;
  id?: string;
  children: ReactNode;
}) {
  return (
    <a className="textlink" href={"#/" + tab + (id ? "/" + id : "")}>
      {children}
      <ArrowUpRight size={14} />
    </a>
  );
}
export function Action({
  children,
  onClick,
  disabled = false,
  quiet = false,
}: {
  children: ReactNode;
  onClick: () => Promise<unknown> | void;
  disabled?: boolean;
  quiet?: boolean;
}) {
  const [wait, set] = useState(false);
  return (
    <button
      className={quiet ? "subbtn" : "btn"}
      disabled={disabled || wait}
      onClick={async () => {
        set(true);
        try {
          await onClick();
        } finally {
          set(false);
        }
      }}
    >
      {children}
    </button>
  );
}
export function Field({
  name,
  children,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement> & {
  name: string;
  children: ReactNode;
}) {
  return (
    <label className="field">
      {children}
      <input name={name} {...props} />
    </label>
  );
}
export function Area({
  name,
  children,
  ...props
}: React.TextareaHTMLAttributes<HTMLTextAreaElement> & {
  name: string;
  children: ReactNode;
}) {
  return (
    <label className="field">
      {children}
      <textarea name={name} rows={4} {...props} />
    </label>
  );
}
export function Select({
  name,
  label,
  options,
  ...props
}: {
  name: string;
  label: string;
  options: string[];
} & React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <label className="field">
      {label}
      <select name={name} {...props}>
        {options.map((x) => (
          <option key={x}>{x}</option>
        ))}
      </select>
    </label>
  );
}
export function Form({
  onSend,
  button,
  children,
}: {
  onSend: (form: HTMLFormElement) => Promise<boolean | void>;
  button: string;
  children: ReactNode;
}) {
  const [busy, set] = useState(false);
  return (
    <form
      className="form"
      onSubmit={async (e: FormEvent<HTMLFormElement>) => {
        e.preventDefault();
        if (busy) return;
        set(true);
        try {
          await onSend(e.currentTarget);
        } finally {
          set(false);
        }
      }}
    >
      {children}
      <button className="btn primary" disabled={busy}>
        {busy ? "Working…" : button}
      </button>
    </form>
  );
}
export function Modal({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [message, setMessage] = useState("");
  useEffect(() => {
    const d = ref.current;
    d?.showModal();
    const onError = (e: Event) => setMessage((e as CustomEvent<string>).detail);
    window.addEventListener("meridian-error", onError);
    return () => {
      d?.close();
      window.removeEventListener("meridian-error", onError);
    };
  }, []);
  return (
    <dialog
      ref={ref}
      aria-label={title}
      onCancel={close}
      onClick={(e) => {
        if (e.target === e.currentTarget) close();
      }}
    >
      <div className="modal-top">
        <h2>{title}</h2>
        <button className="icon" aria-label="Close dialog" onClick={close}>
          <X size={18} />
        </button>
      </div>
      {message && (
        <p className="error" role="alert">
          {message}
        </p>
      )}
      {children}
    </dialog>
  );
}
export function Head({
  title,
  desc,
  children,
}: {
  title: string;
  desc?: string;
  children?: ReactNode;
}) {
  return (
    <header className="page-head">
      <div>
        <h1>{title}</h1>
        {desc && <p>{desc}</p>}
      </div>
      {children}
    </header>
  );
}
export function Empty({
  title,
  children,
}: {
  title: string;
  children?: ReactNode;
}) {
  return (
    <div className="empty">
      <h3>{title}</h3>
      {children && <p>{children}</p>}
    </div>
  );
}
export function Tag({ v }: { v: string }) {
  return (
    <span
      className={
        "tag " +
        ([
          "Eligible",
          "Approved",
          "Applied",
          "done",
          "active",
          "passed",
        ].includes(v)
          ? "good"
          : [
                "Clarify",
                "Conditional",
                "partial",
                "review",
                "Awaiting review",
                "failed",
                "Needs revision",
              ].includes(v)
            ? "warn"
            : "")
      }
    >
      {v === "Eligible" && <Check size={13} />} {v}
    </span>
  );
}
export function Login({
  session,
  done,
}: {
  session: Session;
  done: () => Promise<void>;
}) {
  const [signup, set] = useState(false),
    [error, err] = useState("");
  const create = session.setup || signup;
  return (
    <div className="auth-shell">
      <div className="auth-bar">
        <Brand />
        <span>Private workspace</span>
      </div>
      <main className="auth-grid">
        <section className="auth-panel">
          <h1>{create ? "Create your workspace" : "Welcome back"}</h1>
          <p>
            {create
              ? "Keep your CV, shortlist and applications in one place."
              : "Sign in to continue your job search."}
          </p>
          <Form
            button={create ? "Create workspace" : "Sign in"}
            onSend={async (f) => {
              err("");
              try {
                await api(create ? "register" : "login", "POST", asForm(f));
                await done();
                return true;
              } catch (e) {
                err((e as Error).message);
              }
            }}
          >
            <Field name="email" type="email" required autoComplete="username">
              Email address
            </Field>
            <Field
              name="password"
              type="password"
              required
              minLength={create ? 12 : 1}
              autoComplete={create ? "new-password" : "current-password"}
            >
              {create ? "Password (12 characters or more)" : "Password"}
            </Field>
            {create && (session.bootstrap_required || !session.setup) && (
              <Field name="invite" type="password" required>
                {session.setup ? "Bootstrap token" : "Invitation"}
              </Field>
            )}
          </Form>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          {!session.setup && (
            <button className="textlink" onClick={() => set(!signup)}>
              {signup
                ? "Use an existing account"
                : "Use a workspace invitation"}
            </button>
          )}
          {session.oidc && (
            <a className="textlink" href="/api/sso">
              Sign in with your organization
            </a>
          )}
        </section>
        <div className="auth-art">
          <Mascot />
        </div>
      </main>
    </div>
  );
}
export function Upload({
  change,
  search = false,
  after,
}: {
  change: Change;
  search?: boolean;
  after?: () => void;
}) {
  return (
    <Form
      button={search ? "Read CV and start search" : "Read CV"}
      onSend={async (f) => {
        const data = new FormData(f);
        data.set("search", String(search));
        if (await change("documents", "POST", data)) {
          f.reset();
          after?.();
          go("Profile");
          return true;
        }
        return false;
      }}
    >
      <Field name="file" type="file" accept=".pdf,.docx,.txt" required>
        CV file <small>PDF, DOCX or text · up to 10 MB</small>
      </Field>
    </Form>
  );
}
