import { useCallback, useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { api, asForm, date } from "./client";
import { Action, Empty, Field, Form, Head, Modal, Select, Tag } from "./ui";
type Config = {
  id: string;
  label: string;
  provider: string;
  endpoint: string;
  deployment: string;
  api_version: string;
  auth: string;
  capability: string;
  configured: boolean;
  probe: string;
  detail: string;
};
type Registry = {
  configs: Config[];
  bindings: { purpose: string; config_id: string; revision: number }[];
  purposes: string[];
  usage: Record<string, number>;
  audit: { summary: string; at: number }[];
};
export function Settings() {
  const [data, set] = useState<Registry | null>(null),
    [err, error] = useState(""),
    [notice, notify] = useState(""),
    [edit, editing] = useState<Config | "new" | null>(null),
    [invite, setInvite] = useState(""),
    [provider, setProvider] = useState("azure-v1"),
    [auth, setAuth] = useState("key"),
    [which, select] = useState(""),
    [purpose, setPurpose] = useState("all"),
    [removing, setRemoving] = useState<Config | null>(null);
  const load = useCallback(async () => {
    try {
      set(await api<Registry>("admin/models"));
    } catch (e) {
      error((e as Error).message);
    }
  }, []);
  useEffect(() => {
    void load();
  }, [load]);
  async function mutate(
    url: string,
    body: unknown,
    success: string,
    method = "POST",
  ) {
    try {
      error("");
      notify("");
      const result = await api<{
        ok?: boolean;
        detail?: string;
        id?: string;
        invite?: string;
      }>(url, method, body);
      if (result.invite) setInvite(result.invite);
      notify(result.detail || success);
      await load();
      return result.ok !== false;
    } catch (e) {
      error((e as Error).message);
      await load();
      return false;
    }
  }
  const old = edit && edit !== "new" ? edit : null;
  const assigning = data?.configs.find((c) => c.id === which);
  const affected =
    data?.bindings.filter((b) => b.config_id === removing?.id) || [];
  const purposeName = (p: string) => (p === "all" ? "All AI tasks" : p);
  return (
    <>
      <Head
        title="Settings"
        desc="Model deployments, access and usage for this installation."
      >
        <button
          className="btn"
          onClick={() => {
            editing("new");
            setProvider("azure-v1");
            setAuth("key");
          }}
        >
          <Plus size={16} />
          Add deployment
        </button>
      </Head>
      {err && (
        <p className="error" role="alert">
          {err}
        </p>
      )}
      {notice && (
        <p className="notice" role="status">
          {notice}
        </p>
      )}
      <h2>Model deployments</h2>
      {data?.configs.length ? (
        data.configs.map((c) => (
          <section className="deployment" key={c.id}>
            <div className="pair">
              <div>
                <h3>{c.label}</h3>
                <span className="muted">
                  {c.provider} · {c.deployment} · {c.capability}
                </span>
              </div>
              <Tag v={c.probe} />
            </div>
            <p className="mono">{c.endpoint}</p>
            <small>
              {c.api_version && "API " + c.api_version + " · "}
              {c.auth === "identity"
                ? "Managed identity"
                : c.configured
                  ? "Key configured"
                  : "Key missing"}{" "}
              · {(data.usage[c.id] || 0).toLocaleString()} recorded tokens this
              month
            </small>
            {c.detail && <p>{c.detail}</p>}
            <div className="buttons">
              <Action
                quiet
                onClick={() =>
                  mutate("admin/models/" + c.id + "/test", {}, "Test completed")
                }
              >
                Test connection
              </Action>
              <button
                className="subbtn"
                onClick={() => {
                  editing(c);
                  setProvider(c.provider);
                  setAuth(c.auth);
                }}
              >
                New revision / rotate key
              </button>
              {c.probe === "passed" && (
                <button
                  className="btn"
                  onClick={() => {
                    error("");
                    setPurpose(
                      c.capability === "embeddings"
                        ? "embeddings"
                        : c.detail.includes("structured JSON")
                          ? "all"
                          : "chat",
                    );
                    select(c.id);
                  }}
                >
                  Assign deployment
                </button>
              )}
              <button
                className="subbtn"
                aria-label={"Delete " + c.label}
                onClick={() => {
                  error("");
                  setRemoving(c);
                }}
              >
                Delete
              </button>
            </div>
          </section>
        ))
      ) : (
        <Empty title="Connect your first deployment">
          Add a chat model for career questions and an embedding model for
          semantic CV search.
        </Empty>
      )}
      <div className="split">
        <section>
          <h2>Active assignments</h2>
          {data?.bindings.length ? (
            data.bindings.map((b) => (
              <div className="pair" key={b.purpose}>
                <b>{purposeName(b.purpose)}</b>
                <span>
                  {data.configs.find((c) => c.id === b.config_id)?.label} ·
                  revision {b.revision}
                </span>
              </div>
            ))
          ) : (
            <p>No model assignments yet.</p>
          )}
          <h3>Configuration history</h3>
          {data?.audit.map((a, i) => (
            <div className="event" key={i}>
              <time>{date(a.at)}</time>
              <span>{a.summary}</span>
            </div>
          ))}
        </section>
        <aside className="aside">
          <h2>Candidate access</h2>
          <p>
            A one-time invitation creates a separate private workspace and
            expires after 24 hours.
          </p>
          <Action
            quiet
            onClick={() => mutate("admin/invites", {}, "Invitation created")}
          >
            Create invitation
          </Action>
          {invite && (
            <label className="field">
              One-time invitation
              <input
                readOnly
                value={invite}
                onFocus={(e) => e.target.select()}
              />
            </label>
          )}
        </aside>
      </div>
      {edit && (
        <Modal
          title={old ? "Create deployment revision" : "Add model deployment"}
          close={() => editing(null)}
        >
          {err && (
            <p className="error" role="alert">
              {err}
            </p>
          )}
          <Form
            button="Save draft"
            onSend={async (f) => {
              const v = asForm(f);
              if (
                await mutate(
                  "admin/models",
                  {
                    ...v,
                    auth,
                    provider,
                    api_version:
                      provider === "azure-dated" ? v.api_version : "",
                    previous: old?.id || "",
                  },
                  "Draft saved. Test the connection before assigning it.",
                )
              ) {
                editing(null);
                return true;
              }
            }}
          >
            <Field name="label" defaultValue={old?.label} required>
              Display name
            </Field>
            <Select
              name="provider"
              label="Provider adapter"
              value={provider}
              onChange={(e) => {
                setProvider(e.target.value);
                if (e.target.value === "openai-compatible") setAuth("key");
              }}
              options={["azure-v1", "azure-dated", "openai-compatible"]}
            />
            <Field
              name="endpoint"
              type="url"
              required
              defaultValue={old?.endpoint}
              placeholder={
                provider.startsWith("azure")
                  ? "https://your-resource.openai.azure.com"
                  : "https://api.openai.com"
              }
            >
              Endpoint
            </Field>
            <Field name="deployment" required defaultValue={old?.deployment}>
              {provider.startsWith("azure") ? "Deployment name" : "Model ID"}
            </Field>
            {provider === "azure-dated" && (
              <Field
                name="api_version"
                required
                defaultValue={old?.api_version}
              >
                API version
              </Field>
            )}
            <Select
              name="capability"
              label="Capability"
              options={["chat", "embeddings"]}
              defaultValue={old?.capability}
            />
            <Select
              name="auth"
              label="Authentication"
              value={auth}
              onChange={(e) => setAuth(e.target.value)}
              options={
                provider === "openai-compatible" ? ["key"] : ["key", "identity"]
              }
            />
            {auth === "key" && (
              <Field
                type="password"
                name="api_key"
                autoComplete="new-password"
                required={!old}
                placeholder={
                  old ? "Leave blank to reuse on the same endpoint" : ""
                }
              >
                API key
              </Field>
            )}
          </Form>
        </Modal>
      )}
      {assigning && data && (
        <Modal title="Assign tested deployment" close={() => select("")}>
          {err && (
            <p className="error" role="alert">
              {err}
            </p>
          )}
          <Form
            button="Activate assignment"
            onSend={async () => {
              if (
                await mutate(
                  "admin/models/" + which + "/activate",
                  {
                    purpose,
                    ...(purpose === "all" && {
                      expected_bindings: Object.fromEntries(
                        data.bindings
                          .filter((b) => b.purpose !== "embeddings")
                          .map((b) => [b.purpose, b.revision]),
                      ),
                    }),
                    expected:
                      data.bindings.find((b) => b.purpose === purpose)
                        ?.revision || 0,
                  },
                  purpose === "all"
                    ? "Deployment assigned to all AI tasks."
                    : "Assignment activated",
                )
              ) {
                select("");
                return true;
              }
            }}
          >
            <label className="field">
              Purpose
              <select
                name="purpose"
                value={purpose}
                onChange={(e) => setPurpose(e.target.value)}
              >
                {assigning.capability === "embeddings" ? (
                  <option value="embeddings">embeddings</option>
                ) : (
                  <>
                    <option
                      value="all"
                      disabled={!assigning.detail.includes("structured JSON")}
                    >
                      All AI tasks
                    </option>
                    {data.purposes
                      .filter((p) => p !== "embeddings")
                      .map((p) => (
                        <option
                          key={p}
                          value={p}
                          disabled={
                            p !== "chat" &&
                            !assigning.detail.includes("structured JSON")
                          }
                        >
                          {p}
                        </option>
                      ))}
                  </>
                )}
              </select>
            </label>
            {purpose === "all" && (
              <p>
                Use {assigning.label} for chat and every specialist agent. This
                replaces individual task assignments for new workflows. Semantic
                CV search uses its own embeddings deployment.
              </p>
            )}
            {assigning.capability === "chat" &&
              !assigning.detail.includes("structured JSON") && (
                <p>
                  All AI tasks requires a deployment that passes the structured
                  JSON connection test.
                </p>
              )}
          </Form>
        </Modal>
      )}
      {removing && (
        <Modal title="Delete deployment?" close={() => setRemoving(null)}>
          {err && (
            <p className="error" role="alert">
              {err}
            </p>
          )}
          <p>
            Remove <strong>{removing.label}</strong> ({removing.deployment})
            from Meridian? The deployment at your provider stays available.
          </p>
          {affected.length > 0 && (
            <p>
              Assignments to remove:{" "}
              {affected.map((b) => purposeName(b.purpose)).join(", ")}.
            </p>
          )}
          <div className="buttons">
            <button className="subbtn" onClick={() => setRemoving(null)}>
              Cancel
            </button>
            <Action
              onClick={async () => {
                if (
                  await mutate(
                    "admin/models/" + removing.id,
                    {
                      expected_bindings: Object.fromEntries(
                        affected.map((b) => [b.purpose, b.revision]),
                      ),
                    },
                    "Deployment deleted.",
                    "DELETE",
                  )
                )
                  setRemoving(null);
              }}
            >
              Delete deployment
            </Action>
          </div>
        </Modal>
      )}
    </>
  );
}
