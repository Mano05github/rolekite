import { useEffect, useState } from "react";
import { Bookmark, Plus, Search } from "lucide-react";
import { api, asForm, date, go } from "./client";
import type { Change, Doc, Job, Workspace } from "./client";
import {
  Action,
  Area,
  Empty,
  Field,
  Form,
  Head,
  Link,
  Modal,
  Select,
  Tag,
  Upload,
} from "./ui";

export function JobsRows({ list, change }: { list: Job[]; change: Change }) {
  return (
    <div className="joblist">
      {list.map((j) => (
        <article className="jobrow" key={j.id}>
          <a href={"#/Jobs/" + j.id}>
            <strong>{j.title}</strong>
            <small>
              {j.company} · {j.country || "Employer country unverified"}
            </small>
          </a>
          <div>
            <span className="pay">{j.pay}</span>
            <Tag v={j.open ? j.eligibility : "Closed"} />
          </div>
          <button
            className="icon"
            aria-label={(j.saved ? "Unsave " : "Save ") + j.title}
            aria-pressed={j.saved}
            onClick={() =>
              change("jobs/" + j.id + "/save", "PUT", { saved: !j.saved })
            }
          >
            <Bookmark size={17} fill={j.saved ? "currentColor" : "none"} />
          </button>
        </article>
      ))}
    </div>
  );
}
export function Jobs({
  w,
  id,
  change,
}: {
  w: Workspace;
  id: string;
  change: Change;
}) {
  const [filter, setFilter] = useState("All"),
    [query, setQuery] = useState(""),
    [modal, setModal] = useState(""),
    [source, setSource] = useState(""),
    [linked, setLinked] = useState("");
  useEffect(() => {
    if (id.startsWith("import-")) {
      setLinked(id.slice(7));
      setModal("posting");
    } else {
      setLinked("");
    }
  }, [id]);
  const [detail, setDetail] = useState<
    | (Job & { history: { id: string; updated: number; posting: string }[] })
    | null
  >(null);
  const [list, setList] = useState<Job[]>([]),
    [next, setNext] = useState<string | null>(null),
    [fetchError, setFetchError] = useState("");
  const selectedSummary = w.job.find((j) => j.id === id);
  const version = w.events[0]?.seq || 0;
  const params = new URLSearchParams({
    q: query,
    eligibility: ["All", "Saved"].includes(filter) ? "" : filter,
    saved: String(filter === "Saved"),
    limit: "35",
  }).toString();
  useEffect(() => {
    let current = true;
    const t = setTimeout(() => {
      api<{ items: Job[]; next: string | null }>("jobs?" + params)
        .then((p) => {
          if (current) {
            setList(p.items);
            setNext(p.next);
            setFetchError("");
          }
        })
        .catch((e) => {
          if (current) setFetchError(e.message);
        });
    }, 120);
    return () => {
      current = false;
      clearTimeout(t);
    };
  }, [params, version]);
  useEffect(() => {
    let live = true;
    setDetail(null);
    if (selectedSummary)
      api<
        Job & { history: { id: string; updated: number; posting: string }[] }
      >("jobs/" + id)
        .then((d) => {
          if (live) setDetail(d);
        })
        .catch((e) => {
          if (live) setFetchError(e.message);
        });
    return () => {
      live = false;
    };
  }, [id, selectedSummary?.rev]);
  async function more() {
    if (!next) return;
    try {
      const p = await api<{ items: Job[]; next: string | null }>(
        "jobs?" + params + "&cursor=" + next,
      );
      setList((a) => [
        ...a,
        ...p.items.filter((j) => !a.some((o) => o.id === j.id)),
      ]);
      setNext(p.next);
    } catch (e) {
      setFetchError((e as Error).message);
    }
  }
  const selected = detail?.id === id ? detail : selectedSummary;
  const board = (f: HTMLFormElement) => change("sources", "POST", asForm(f));
  if (selected) {
    const j = selected;
    return (
      <>
        <Link tab="Jobs">All jobs</Link>
        <Head
          title={j.title}
          desc={j.company + " · " + (j.country || "Country unverified")}
        >
          <Tag v={j.open ? j.eligibility : "Closed"} />
        </Head>
        <div className="split">
          <section>
            <h2>Hiring terms</h2>
            <p>{j.reason}</p>
            <h3>Employer posting</h3>
            <blockquote>
              {j.posting || fetchError || "Loading employer evidence…"}
            </blockquote>
            {detail && detail.history.length > 1 && (
              <details>
                <summary>Posting history · {detail.history.length}</summary>
                {detail.history.map((h) => (
                  <div key={h.id}>
                    <small>{date(h.updated)} IST</small>
                    <blockquote>{h.posting}</blockquote>
                  </div>
                ))}
              </details>
            )}
            <a
              className="textlink"
              href={j.url}
              target="_blank"
              rel="noreferrer"
            >
              Open original posting ↗
            </a>
            <h3>Evidence of fit</h3>
            {Object.entries(j.requirements).length ? (
              Object.entries(j.requirements).map(([skill, proof]) => (
                <p key={skill}>
                  <b>{skill}</b> ·{" "}
                  {w.claim.find((c) => c.id === proof)?.text ||
                    "No confirmed claim"}
                </p>
              ))
            ) : (
              <p>No recognized requirements to compare.</p>
            )}
          </section>
          <aside className="aside">
            <h2>Application</h2>
            <dl>
              <dt>Published pay</dt>
              <dd>{j.pay}</dd>
              <dt>India pay applicability</dt>
              <dd>{j.compensation?.scope || "Unspecified"}</dd>
              <dt>Settlement currency</dt>
              <dd>{j.compensation?.settlement || "Unconfirmed"}</dd>
              <dt>Ranking</dt>
              <dd>
                {j.rank ?? "—"} / 100 · {j.coverage ?? 0}% evidence coverage
              </dd>
              <dt>Last observed</dt>
              <dd>{date(j.seen)} IST</dd>
            </dl>
            <Action
              disabled={!j.open || j.eligibility === "Excluded"}
              onClick={async () => {
                if (await change("jobs/" + j.id + "/packet", "POST", {}))
                  go("Applications");
              }}
            >
              Prepare application
            </Action>
            <Link tab="Assistant" id={j.id}>
              Ask about this role
            </Link>
          </aside>
        </div>
      </>
    );
  }
  return (
    <>
      <Head title="Jobs" desc="Openings, hiring terms and evidence of fit.">
        <div className="buttons">
          <button className="subbtn" onClick={() => setModal("boards")}>
            Employer boards · {w.source.length}
          </button>
          <button className="btn" onClick={() => setModal("posting")}>
            <Plus size={16} />
            Import posting
          </button>
        </div>
      </Head>
      <div className="toolbar">
        <label className="query">
          <Search size={16} />
          <input
            aria-label="Find a role"
            placeholder="Find a role or employer"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </label>
        <Select
          label="Show"
          name="filter"
          options={[
            "All",
            "Eligible",
            "Clarify",
            "Conditional",
            "Excluded",
            "Saved",
            "Closed",
          ]}
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        />
      </div>
      {fetchError && (
        <p className="error" role="alert">
          {fetchError}
        </p>
      )}
      {list.length ? (
        <JobsRows list={list} change={change} />
      ) : (
        <Empty title="No openings in this view">
          Import an employer posting or add a board to your search.
        </Empty>
      )}
      {next && (
        <Action quiet onClick={more}>
          Load more openings
        </Action>
      )}
      {modal === "posting" && (
        <Modal title="Import employer posting" close={() => setModal("")}>
          <Form
            button="Check hiring terms"
            onSend={async (f) => {
              if (
                await change("jobs", "POST", {
                  ...asForm(f),
                  company_id: linked,
                })
              ) {
                setModal("");
                go("Jobs");
                return true;
              }
            }}
          >
            <Field name="title" required>
              Role title
            </Field>
            <Field
              name="company"
              defaultValue={w.company.find((c) => c.id === linked)?.name}
              required
            >
              Employer
            </Field>
            <Field name="country">Employer headquarters country</Field>
            <Field name="url" type="url" required>
              Official posting URL
            </Field>
            <Area name="posting" required minLength={20}>
              Posting text, including location and employment terms
            </Area>
          </Form>
        </Modal>
      )}
      {modal === "boards" && (
        <Modal title="Employer boards" close={() => setModal("")}>
          {w.source.map((s) => (
            <div className="pair" key={s.id}>
              <span>
                {s.company} · {s.provider}/{s.board}
              </span>
              <button
                className="textlink"
                onClick={() => change("sources/" + s.id, "DELETE")}
              >
                Remove
              </button>
            </div>
          ))}
          <Form
            button="Save board"
            onSend={async (f) => {
              if (await board(f)) {
                f.reset();
                setSource("Board saved.");
                return true;
              }
            }}
          >
            <Select
              name="provider"
              label="Provider"
              options={["greenhouse", "lever", "ashby"]}
            />
            <Field name="board" required>
              Board identifier
            </Field>
            <Field name="company" required>
              Employer name
            </Field>
            <Field name="country">Employer headquarters country</Field>
          </Form>
          <p role="status">{source}</p>
          <Action
            onClick={async () => {
              if (await change("discovery", "POST", {})) setModal("");
            }}
          >
            Run discovery
          </Action>
        </Modal>
      )}
    </>
  );
}
const next: Record<string, string[]> = {
  Researching: ["Note sent", "Closed"],
  "Note sent": ["Connected", "Reply", "Closed"],
  Connected: ["Follow-up sent", "Reply", "Closed"],
  "Follow-up sent": ["Reply", "Closed"],
  Reply: ["Referral", "Closed"],
  Referral: ["Closed"],
};
export function Companies({
  w,
  id,
  change,
}: {
  w: Workspace;
  id: string;
  change: Change;
}) {
  const [adding, set] = useState(false);
  const c = w.company.find((x) => x.id === id);
  return (
    <>
      {c && <Link tab="Companies">All companies</Link>}
      <Head
        title={c?.name || "Companies"}
        desc={
          c
            ? "Research and outreach"
            : "Track a company from its first signal to a hiring conversation."
        }
      >
        {!c && (
          <button className="btn" onClick={() => set(true)}>
            <Plus size={16} />
            Add or import companies
          </button>
        )}
      </Head>
      {!c && w.launch_feed && (
        <Action quiet onClick={() => change("startups", "POST", {})}>
          Discover recent Product Hunt launches
        </Action>
      )}
      {c ? (
        <div className="split">
          <section>
            <div className="pair">
              <h2>Company signal</h2>
              <Tag v={c.origin} />
            </div>
            <blockquote>{c.signal}</blockquote>
            <a
              className="textlink"
              href={c.url}
              target="_blank"
              rel="noreferrer"
            >
              Open source ↗
            </a>
            <h3>Connection note</h3>
            <p>{c.note || "Research queued. Check Activity for progress."}</p>
            <h3>Follow-up draft</h3>
            <p>{c.follow || "Awaiting research."}</p>
            {c.contact_url && (
              <a
                className="textlink"
                target="_blank"
                rel="noreferrer"
                href={c.contact_url}
              >
                Open {c.contact_name || "contact"} on LinkedIn ↗
              </a>
            )}
            <h3>Interaction history</h3>
            {c.history.length ? (
              c.history.map((h, i) => (
                <p key={i}>
                  {date(h.at)} · {h.stage} {h.note}
                </p>
              ))
            ) : (
              <p>No contact recorded.</p>
            )}
          </section>
          <aside className="aside">
            <Tag v={c.status} />
            {next[c.status] && (
              <Form
                button="Record interaction"
                onSend={async (f) =>
                  change("companies/" + c.id + "/outreach", "POST", {
                    ...asForm(f),
                    rev: c.rev,
                  })
                }
              >
                <Select
                  name="status"
                  label="What happened?"
                  options={next[c.status]}
                />
                <Area name="note">Notes or reply</Area>
              </Form>
            )}
            <Link tab="Jobs" id={"import-" + c.id}>
              Link a referred opening
            </Link>
          </aside>
        </div>
      ) : w.company.length ? (
        w.company.map((c) => (
          <a className="listrow" key={c.id} href={"#/Companies/" + c.id}>
            <div>
              <strong>{c.name}</strong>
              <small>
                {c.origin} · {c.signal.slice(0, 100)}
              </small>
            </div>
            <Tag v={c.status} />
          </a>
        ))
      ) : (
        <Empty title="Start a company watchlist">
          Save a launch, funding announcement, YC profile or employer page.
        </Empty>
      )}
      {adding && (
        <Modal title="Add company leads" close={() => set(false)}>
          <details>
            <summary>Import a CSV watchlist</summary>
            <p>
              Required columns are name, url and signal. Add origin,
              contact_name and contact_url when available.
            </p>
            <Form
              button="Import CSV"
              onSend={async (f) => {
                if (await change("companies/import", "POST", new FormData(f)))
                  set(false);
              }}
            >
              <Field name="file" type="file" accept=".csv" required>
                Company list
              </Field>
            </Form>
          </details>
          <Form
            button="Research company"
            onSend={async (f) => {
              if (await change("companies", "POST", asForm(f))) {
                set(false);
                return true;
              }
            }}
          >
            <Field name="name" required>
              Company name
            </Field>
            <Select
              name="origin"
              label="Discovery source"
              options={[
                "Y Combinator",
                "Product Hunt",
                "Crunchbase",
                "Employer",
                "Referral",
                "Other",
              ]}
            />
            <Field name="url" type="url" required>
              Source URL
            </Field>
            <Area name="signal" required minLength={5}>
              What did you find?
            </Area>
            <Field name="contact_name">Professional contact (optional)</Field>
            <Field name="contact_url" type="url">
              LinkedIn profile (optional)
            </Field>
          </Form>
        </Modal>
      )}
    </>
  );
}
export function Profile({ w, change }: { w: Workspace; change: Change }) {
  const [review, set] = useState<Doc | null>(null),
    [err, setErr] = useState(""),
    [erase, setErase] = useState(false);
  async function open(d: Doc) {
    try {
      set(await api<Doc>("documents/" + d.id));
      setErr("");
    } catch (e) {
      setErr((e as Error).message);
    }
  }
  const pref = w.preferences[0];
  return (
    <>
      <Head
        title="Profile & CV"
        desc="Review what Meridian can use as evidence about you."
      />
      <div className="split">
        <section>
          <h2>CV versions</h2>
          {w.document.map((d) => (
            <div className="listrow" key={d.id}>
              <div>
                <strong>{d.name}</strong>
                <small>{date(d.updated)} IST</small>
              </div>
              <Tag v={d.status} />
              <a className="textlink" href={"/api/documents/" + d.id + "/file"}>
                Download CV
              </a>
              {["active", "review"].includes(d.status) && (
                <button className="textlink" onClick={() => open(d)}>
                  Review claims
                </button>
              )}
            </div>
          ))}
          <h3>Upload a CV</h3>
          <Upload change={change} />
          <p className="error" role="status">
            {err}
          </p>
          <h3>Workspace data</h3>
          <div className="buttons">
            <a className="subbtn" href="/api/export">
              Export records
            </a>
            <button className="textlink" onClick={() => setErase(true)}>
              Erase workspace data
            </button>
          </div>
        </section>
        <aside className="aside">
          <h2>Search preferences</h2>
          <Form
            button="Save preferences"
            onSend={(f) =>
              change("preferences", "PUT", {
                ...asForm(f),
                daily: new FormData(f).has("daily"),
              })
            }
          >
            <Area
              name="focus"
              defaultValue={pref?.focus || ""}
              aria-describedby="focus-hint"
              onInput={(e) => {
                const field = e.currentTarget;
                field.setCustomValidity(
                  Array.from(field.value).length > 2000
                    ? "Preferred role or skills must be 2,000 characters or fewer."
                    : "",
                );
              }}
            >
              Preferred role or skills
            </Area>
            <small id="focus-hint">
              Separate roles and skills with commas or new lines. Up to 2,000
              characters.
            </small>
            <label className="check">
              <input
                type="checkbox"
                name="daily"
                defaultChecked={pref?.daily}
              />
              Run discovery daily
            </label>
            <Field
              name="time"
              type="time"
              defaultValue={pref?.time || "08:00"}
              required
            >
              Time in India
            </Field>
          </Form>
        </aside>
      </div>
      {review && (
        <Modal title={"Review " + review.name} close={() => set(null)}>
          <p>
            Confirm the passages you want to use. Edit any inaccurate claim and
            choose which examples may be shared in outreach.
          </p>
          <Form
            button="Confirm profile"
            onSend={async (f) => {
              const data = new FormData(f);
              const claims = (review.passages || []).flatMap((_, i) =>
                data.has("keep" + i)
                  ? [
                      {
                        index: i,
                        text: data.get("text" + i),
                        shareable: data.has("share" + i),
                      },
                    ]
                  : [],
              );
              if (
                await change("documents/" + review.id + "/confirm", "POST", {
                  rev: review.rev,
                  claims,
                })
              ) {
                set(null);
                return true;
              }
            }}
          >
            {review.passages?.map((p, i) => {
              const old = w.claim.find(
                (c) => c.document_id === review.id && c.passage_index === i,
              );
              return (
                <fieldset className="claim" key={i}>
                  <legend>{p.anchor}</legend>
                  <label className="check">
                    <input
                      type="checkbox"
                      name={"keep" + i}
                      defaultChecked={
                        review.status === "active" ? !!old : p.suggested
                      }
                    />
                    Include this claim
                  </label>
                  <Area name={"text" + i} defaultValue={old?.text || p.text}>
                    Claim text
                  </Area>
                  <label className="check">
                    <input
                      type="checkbox"
                      name={"share" + i}
                      defaultChecked={old?.shareable}
                    />
                    Shareable in outreach
                  </label>
                </fieldset>
              );
            })}
          </Form>
        </Modal>
      )}
      {erase && (
        <Modal
          title="Erase private workspace data"
          close={() => setErase(false)}
        >
          <p>
            This deletes your documents, claims, conversations, jobs,
            applications and runs. Your login stays active.
          </p>
          <Form
            button="Erase data"
            onSend={async (f) => {
              if (await change("erase", "POST", asForm(f))) {
                setErase(false);
                return true;
              }
            }}
          >
            <Field name="confirmation" required>
              Type DELETE WORKSPACE
            </Field>
          </Form>
        </Modal>
      )}
    </>
  );
}
