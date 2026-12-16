import { useEffect, useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  FileText,
  Paperclip,
  Send,
} from "lucide-react";
import { asForm, date, go } from "./client";
import type { Change, Workspace } from "./client";
import {
  Action,
  Area,
  Empty,
  Field,
  Form,
  Head,
  Link,
  Mascot,
  Modal,
  Select,
  Tag,
  Upload,
} from "./ui";
import { JobsRows } from "./views";
export function Today({ w, change }: { w: Workspace; change: Change }) {
  const [rem, setRem] = useState(false);
  const active = w.runs.find((r) =>
      ["working", "running", "queued"].includes(r.status),
    ),
    pending = w.application.filter((a) => a.status === "Awaiting review"),
    cv = w.document.find((d) => d.status === "review"),
    eligible = w.job.filter((j) => j.open && j.eligibility === "Eligible"),
    due = w.reminder
      .filter((d) => !d.done)
      .sort((a, b) => a.due.localeCompare(b.due));
  const shortlist = w.job
    .filter((j) => j.open && j.eligibility !== "Excluded")
    .sort(
      (a, b) =>
        Number(b.eligibility === "Eligible") -
          Number(a.eligibility === "Eligible") ||
        (b.rank ?? b.fit ?? -1) - (a.rank ?? a.fit ?? -1),
    )
    .slice(0, 5);
  return (
    <>
      <section className="desk">
        <div className="desk-stamp">
          {new Intl.DateTimeFormat("en-GB", {
            weekday: "long",
            day: "numeric",
            month: "long",
            timeZone: "Asia/Kolkata",
          }).format(new Date())}
        </div>
        <div className="desk-hero">
          <Mascot
            pose={active ? "working" : pending.length ? "review" : "idle"}
          />
        </div>
        <div className="desk-copy">
          <h1>
            Your job
            <br />
            <span>search</span>
          </h1>
          <p>
            {w.job.length
              ? eligible.length + " openings confirm permanent work from India."
              : "Find remote roles you can do from India."}
          </p>
          <button
            className="btn"
            onClick={() => go(w.document.length ? "Jobs" : "Assistant")}
          >
            {w.document.length ? "Browse openings" : "Start with your CV"}
            <ArrowRight size={15} />
          </button>
        </div>
        <div className="desk-state">
          <i />
          {active
            ? active.stage
            : pending.length
              ? "Application awaiting review"
              : "Assistant ready"}
        </div>
      </section>
      <div className="split dashboard">
        <section>
          <div className="pair">
            <h2>Shortlist</h2>
            <Link tab="Jobs">All jobs</Link>
          </div>
          {shortlist.length ? (
            <JobsRows list={shortlist} change={change} />
          ) : (
            <Empty title="Your shortlist is empty">
              Add an employer board or import an opening to check its hiring
              terms. <Link tab="Jobs">Open jobs</Link>
            </Empty>
          )}
        </section>
        <aside className="aside">
          <h2>For your review</h2>
          {cv && <Link tab="Profile">Confirm claims from {cv.name}</Link>}
          {pending.map((a) => (
            <Link key={a.id} tab="Applications" id={a.id}>
              {a.company} · {a.title}
            </Link>
          ))}
          {!cv && !pending.length && <p>No pending reviews.</p>}
          <div className="pair">
            <h3>Reminders</h3>
            <button className="textlink" onClick={() => setRem(true)}>
              Add
            </button>
          </div>
          {due.map((d) => (
            <div className="pair" key={d.id}>
              <span>
                {d.title}
                <small>{d.due}</small>
              </span>
              <button
                className="textlink"
                onClick={() =>
                  change("reminders/" + d.id + "/complete", "POST", {})
                }
              >
                Done
              </button>
            </div>
          ))}
          {!due.length && <p>No reminders scheduled.</p>}
          <Link tab="Activity">Run history</Link>
        </aside>
      </div>
      {rem && (
        <Modal title="Add reminder" close={() => setRem(false)}>
          <Form
            button="Save reminder"
            onSend={async (f) => {
              if (await change("reminders", "POST", asForm(f))) setRem(false);
            }}
          >
            <Field name="title" required>
              Reminder
            </Field>
            <Field name="due" type="date" required>
              Due date
            </Field>
          </Form>
        </Modal>
      )}
    </>
  );
}
const transitions: Record<string, string[]> = {
  Approved: ["Applied"],
  Applied: ["Assessment", "Interview", "Offer", "Rejected", "Withdrawn"],
  Assessment: ["Interview", "Offer", "Rejected", "Withdrawn"],
  Interview: ["Interview", "Offer", "Rejected", "Withdrawn"],
  Offer: ["Accepted", "Declined"],
};
export function Applications({
  w,
  id,
  change,
}: {
  w: Workspace;
  id: string;
  change: Change;
}) {
  const [ok, set] = useState(false);
  const a = w.application.find((x) => x.id === id);
  useEffect(() => set(false), [id, a?.digest]);
  const proc = w.runs.find(
    (r) =>
      r.kind === "packet" && ["queued", "running", "failed"].includes(r.status),
  );
  if (!a)
    return (
      <>
        <Head
          title="Applications"
          desc="Prepared materials, delivery confirmations and interview stages."
        />
        {proc && (
          <p className="notice">
            {proc.error || proc.stage} <Link tab="Activity">View run</Link>
          </p>
        )}
        {w.application.length ? (
          w.application.map((a) => (
            <a className="listrow" key={a.id} href={"#/Applications/" + a.id}>
              <div>
                <strong>{a.title}</strong>
                <small>{a.company}</small>
              </div>
              <Tag v={a.status} />
            </a>
          ))
        ) : (
          <Empty title="No application packets yet">
            Open a job after confirming your CV, then select Prepare
            application.
          </Empty>
        )}
      </>
    );
  return (
    <>
      <Link tab="Applications">All applications</Link>
      <Head title={a.title} desc={a.company}>
        <Tag v={a.status} />
      </Head>
      <div className="split">
        <section>
          <h2>Candidate evidence</h2>
          {a.lines.map((l, i) => (
            <p key={i}>{l}</p>
          ))}
          <h3>Application letter</h3>
          <blockquote>{a.letter}</blockquote>
          <div className="buttons">
            <a
              className="subbtn"
              href={"/api/applications/" + id + "/download/cv"}
            >
              Download CV
            </a>
            <a
              className="subbtn"
              href={"/api/applications/" + id + "/download/letter"}
            >
              Download letter
            </a>
          </div>
          <h3>Screening answers</h3>
          {Object.entries(a.answers || {}).map(([q, v]) => (
            <p key={q}>
              <b>{q}</b>
              <br />
              {v}
            </p>
          ))}
          {["Awaiting review", "Approved"].includes(a.status) && (
            <details>
              <summary>Add or revise an answer</summary>
              <Form
                button="Save answer for review"
                onSend={async (f) => {
                  const v = asForm(f);
                  if (
                    await change("applications/" + id + "/answers", "PUT", {
                      rev: a.rev,
                      answers: {
                        ...a.answers,
                        [String(v.question)]: String(v.answer),
                      },
                    })
                  )
                    f.reset();
                }}
              >
                <Field name="question" required>
                  Employer question
                </Field>
                <Area name="answer" required>
                  Your answer
                </Area>
              </Form>
            </details>
          )}
          <h3>History</h3>
          {a.history?.length ? (
            a.history.map((h, i) => (
              <p key={i}>
                {date(h.at)} · {h.status} · {h.note}
              </p>
            ))
          ) : (
            <p>No external delivery recorded.</p>
          )}
        </section>
        <aside className="aside">
          <h2>Delivery</h2>
          <p className="long">{a.destination}</p>
          <Link tab="Jobs" id={a.job_id}>
            Check hiring evidence
          </Link>
          {a.status === "Awaiting review" && (
            <>
              <label className="check">
                <input
                  type="checkbox"
                  checked={ok}
                  onChange={(e) => set(e.target.checked)}
                />
                I reviewed this revision and destination.
              </label>
              <Action
                disabled={!ok}
                onClick={() =>
                  change("applications/" + id + "/approve", "POST", {
                    rev: a.rev,
                    digest: a.digest,
                  })
                }
              >
                Approve packet
              </Action>
            </>
          )}
          {a.status === "Approved" && (
            <a
              href={a.destination}
              target="_blank"
              rel="noreferrer"
              className="btn primary"
            >
              Open employer form <ArrowUpRight size={15} />
            </a>
          )}
          {a.integrated && a.status === "Approved" && (
            <Action
              onClick={() =>
                change("applications/" + id + "/submit", "POST", {
                  rev: a.rev,
                  digest: a.digest,
                })
              }
            >
              Submit approved packet to employer
            </Action>
          )}
          {a.status === "Delivery unconfirmed" && (
            <Action
              onClick={() =>
                change("applications/" + id + "/reconcile", "POST", {})
              }
            >
              Check delivery receipt
            </Action>
          )}
          {transitions[a.status] && (
            <Form
              button="Record outcome"
              onSend={(f) =>
                change("applications/" + id + "/stage", "POST", {
                  ...asForm(f),
                  rev: a.rev,
                })
              }
            >
              <Select
                name="status"
                label="New stage"
                options={transitions[a.status]}
              />
              <Area name="note" required={a.status === "Approved"}>
                {a.status === "Approved"
                  ? "Submission confirmation or attestation"
                  : "Notes"}
              </Area>
            </Form>
          )}
          {a.status === "Needs revision" && (
            <Action
              onClick={() => change("jobs/" + a.job_id + "/packet", "POST", {})}
            >
              Prepare a new revision
            </Action>
          )}
        </aside>
      </div>
    </>
  );
}
export function Assistant({
  w,
  id,
  change,
}: {
  w: Workspace;
  id: string;
  change: Change;
}) {
  const [q, set] = useState(""),
    [upload, open] = useState(false);
  const job = w.job.find((j) => j.id === id);
  const running = w.runs.find(
    (r) => r.kind === "chat" && ["running", "queued"].includes(r.status),
  );
  const turns = [...w.message].sort((a, b) => a.updated - b.updated);
  async function ask(text: string) {
    if (
      text.trim() &&
      (await change("messages", "POST", {
        question: text.trim(),
        job_id: job?.id || "",
      }))
    )
      set("");
  }
  return (
    <>
      <Head
        title="Career assistant"
        desc={
          job
            ? job.title + " · " + job.company
            : "Work with your CV, your job search and your applications."
        }
      >
        <button className="btn" onClick={() => open(true)}>
          <Paperclip size={15} />
          Upload CV
        </button>
      </Head>
      <div className="chat-layout">
        <section className="chat-main">
          {!turns.length ? (
            <>
              <h2>What are you working on?</h2>
              <div className="suggestions">
                {[
                  "Find jobs on my boards",
                  "How many openings are eligible?",
                  job
                    ? "Prepare my application for this role"
                    : "Which of my skills match my search?",
                ].map((x) => (
                  <button className="subbtn" key={x} onClick={() => ask(x)}>
                    {x}
                  </button>
                ))}
              </div>
            </>
          ) : (
            turns.map((m) => (
              <article key={m.id} className={"turn " + m.role}>
                <small>
                  {m.role === "user" ? "You" : "Meridian"} · {date(m.updated)}
                </small>
                <p>{m.text}</p>
                {m.citations?.length > 0 && (
                  <details>
                    <summary>Sources · {m.citations.length}</summary>
                    {m.citations.map((c, i) => (
                      <div key={i}>
                        <a className="textlink" href={"#/" + c.target}>
                          [{i + 1}] {c.label}
                        </a>
                        <blockquote>{c.text}</blockquote>
                      </div>
                    ))}
                  </details>
                )}
              </article>
            ))
          )}
          {running && <p role="status">{running.stage}…</p>}
          <form
            className="composer"
            onSubmit={(e) => {
              e.preventDefault();
              void ask(q);
            }}
          >
            <label htmlFor="question">Your question</label>
            <div>
              <textarea
                id="question"
                value={q}
                onChange={(e) => set(e.target.value)}
                rows={2}
                placeholder="Ask about a role, your CV or an application"
              />
              <button
                className="icon"
                disabled={!q.trim() || !!running}
                aria-label="Send question"
              >
                <Send size={19} />
              </button>
            </div>
          </form>
        </section>
        <aside className="assistant-aside">
          <Mascot pose={running ? "working" : "idle"} />
          <div className="pair">
            <FileText size={17} />
            <span>
              {w.document.find((d) => d.status === "active")?.name ||
                "No confirmed CV"}
            </span>
          </div>
          <small>
            {w.models_ready
              ? "Chat deployment active"
              : "Workspace search available · chat model unassigned"}
          </small>
        </aside>
      </div>
      {upload && (
        <Modal title="Upload CV and find jobs" close={() => open(false)}>
          <p>You can correct the extracted claims before discovery starts.</p>
          <Upload change={change} search after={() => open(false)} />
        </Modal>
      )}
    </>
  );
}
export function Activity({ w, change }: { w: Workspace; change: Change }) {
  return (
    <>
      <Head
        title="Activity"
        desc="Workflow progress, retries and recorded outcomes."
      />
      <div className="split">
        <section>
          <h2>Runs</h2>
          {w.runs.map((r) => (
            <article key={r.id} className="run">
              <div className="pair">
                <strong>{r.kind}</strong>
                <Tag v={r.status} />
              </div>
              <small>
                {date(r.created)} IST · attempt {r.attempt}
              </small>
              <p>{r.error || r.stage}</p>
              <details>
                <summary>Run history</summary>
                {w.events
                  .filter((e) => e.run_id === r.id)
                  .reverse()
                  .map((e) => (
                    <p key={e.seq}>
                      {date(e.at)} · {e.summary}
                    </p>
                  ))}
              </details>
              {["failed", "partial", "cancelled"].includes(r.status) ? (
                <Action
                  quiet
                  onClick={() => change("runs/" + r.id + "/retry", "POST", {})}
                >
                  Retry run
                </Action>
              ) : (
                ["queued", "running"].includes(r.status) && (
                  <Action
                    quiet
                    onClick={() =>
                      change("runs/" + r.id + "/cancel", "POST", {})
                    }
                  >
                    Cancel run
                  </Action>
                )
              )}
            </article>
          ))}
          {!w.runs.length && <Empty title="No runs yet" />}
        </section>
        <aside className="aside">
          <h2>Timeline</h2>
          {w.events.slice(0, 25).map((e) => (
            <div className="event" key={e.seq}>
              <time>{date(e.at)}</time>
              <a href={"#/" + (e.target || "Activity")}>{e.summary}</a>
            </div>
          ))}
        </aside>
      </div>
    </>
  );
}
