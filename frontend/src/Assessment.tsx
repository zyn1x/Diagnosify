import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { api, save, useData, type Page, type Vital } from "./api";
import { Button } from "./ui/button";

type Symptom = {
  name: string;
  code: string;
  category?: string;
  feature?: string;
  nhamcs?: boolean;
  options?: Record<string, string>;
  multiple?: boolean;
  alert?: boolean;
  urgent_options?: string[];
};
type Finding = {
  symptom: string;
  state: string;
  values?: string[];
  value_labels?: string[];
  name?: string;
  severity?: string;
  duration?: string;
  frequency?: string;
  onset?: string;
  location?: string;
  aggravating?: string;
  relieving?: string;
  associated?: string;
};
type SurveyResult =
  | { status: "unsupported" | "unavailable" }
  | {
      status: "available";
      version: string;
      vitals: string[];
      symptoms: string[];
      history: string[];
      groups: { name: string; score: number }[];
    };
type Result = {
  id: number;
  status: string;
  answers?: { prompt: string; text: string }[];
  findings: Finding[];
  vitals: Vital[];
  research?: {
    version: string;
    feature_count: number;
    nhamcs?: SurveyResult;
    candidates: { condition: string; score: number }[];
  };
};
export const units: Record<string, string[]> = {
  temperature: ["°C", "°F"],
  heart_rate: ["bpm"],
  respiratory_rate: ["/min"],
  oxygen: ["%"],
  systolic: ["mmHg"],
  diastolic: ["mmHg"],
  glucose: ["mg/dL", "mmol/L"],
  height: ["cm", "in"],
  weight: ["kg", "lb"],
};
export function Measurements() {
  return (
    <div className="grid2">
      {Object.entries(units).map(([name, list]) => (
        <div key={name} className="flex items-end gap-2">
          <label className="grow capitalize">
            {(
              {
                heart_rate: "Heart rate",
                oxygen: "Oxygen saturation",
                systolic: "Systolic blood pressure",
                diastolic: "Diastolic blood pressure",
                glucose: "Blood glucose",
              } as Record<string, string>
            )[name] || name.replaceAll("_", " ")}
            <input type="number" step="any" min="0" name={name} />
          </label>
          <label>
            Unit
            <select name={name + "Unit"} aria-label={name + " unit"}>
              {list.map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
        </div>
      ))}
    </div>
  );
}
export function measurements(form: FormData) {
  return Object.keys(units)
    .filter((k) => form.get(k))
    .map((kind) => ({
      kind,
      value: Number(form.get(kind)),
      unit: form.get(kind + "Unit"),
    }));
}
const details = [
  "severity",
  "duration",
  "frequency",
  "onset",
  "location",
  "aggravating",
  "relieving",
  "associated",
] as const;
const common = [
  "cough",
  "fever",
  "headache",
  "sore-throat",
  "E_181",
  "chills",
  "nausea",
  "dizziness",
  "breathing-difficulty",
  "chest-discomfort",
  "E_69",
  "E_104",
  "E_79",
  "E_124",
];
function priority(code: string) {
  const i = common.indexOf(code);
  return i === -1 ? 100 : i;
}
export function Selection({
  items,
  selected,
  change,
  history = false,
}: {
  items: Symptom[];
  selected: Finding[];
  change: (v: Finding[]) => void;
  history?: boolean;
}) {
  const [search, filter] = useState("");
  const [expanded, expand] = useState(false);
  const matching = items
    .filter((s) =>
      (s.name + " " + s.code)
        .toLowerCase()
        .includes(search.trim().toLowerCase()),
    )
    .sort((a, b) => priority(a.code) - priority(b.code));
  const shown = expanded || search ? matching : matching.slice(0, 10);
  return (
    <div className="stack">
      <label>
        {history ? "Search medical history" : "Search symptoms"}
        <input
          type="search"
          placeholder={
            history ? "e.g. diabetes or smoking" : "e.g. cough or pain"
          }
          value={search}
          onChange={(e) => filter(e.target.value)}
        />
      </label>
      <div className="flex flex-wrap gap-2">
        {shown.map((s) => {
          const on = selected.some((f) => f.symptom === s.code);
          return (
            <Button
              key={s.code}
              type="button"
              aria-pressed={on}
              variant={on ? "default" : "outline"}
              className="text-left"
              onClick={() =>
                change(
                  on
                    ? selected.filter((f) => f.symptom !== s.code)
                    : [...selected, { symptom: s.code, state: "present" }],
                )
              }
            >
              {s.name}
              {s.category === "other" && !s.alert && (
                <small className="text-current">
                  {" "}
                  · {s.nhamcs ? "NHAMCS only" : "log only"}
                </small>
              )}
            </Button>
          );
        })}
        {!matching.length && <p>No matches. Try another term.</p>}
        {!search && matching.length > 10 && (
          <Button
            variant="ghost"
            type="button"
            onClick={() => expand(!expanded)}
          >
            {expanded ? "Show fewer" : "Browse all " + matching.length}
          </Button>
        )}
      </div>
      {selected.map((f) => {
        const item = items.find((s) => s.code === f.symptom);
        if (!item) return null;
        const options = Object.entries(item.options || {});
        const update = (patch: Partial<Finding>) =>
          change(
            selected.map((s) =>
              s.symptom === f.symptom ? { ...s, ...patch } : s,
            ),
          );
        return (
          <fieldset className="stack line min-w-0" key={f.symptom}>
            <legend>{item.name}</legend>
            <div className="flex items-end gap-2">
              <label className="grow">
                Status
                <select
                  value={f.state}
                  onChange={(e) =>
                    update({ state: e.target.value, values: [] })
                  }
                >
                  {["present", "absent", "unknown", "unasked"].map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
              </label>
              <Button
                type="button"
                variant="outline"
                aria-label={"Remove " + item.name}
                onClick={() =>
                  change(selected.filter((s) => s.symptom !== f.symptom))
                }
              >
                Remove
              </Button>
            </div>
            {f.state === "present" && options.length > 0 && (
              <label>
                {item.multiple
                  ? "Select one or more values (Ctrl or ⌘ for multiple)"
                  : "Select a value"}
                <select
                  multiple={item.multiple}
                  required
                  value={item.multiple ? f.values || [] : f.values?.[0] || ""}
                  onChange={(e) =>
                    update({
                      values: Array.from(
                        e.target.selectedOptions,
                        (o) => o.value,
                      ),
                    })
                  }
                >
                  {!item.multiple && <option value="">Choose…</option>}
                  {options.map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
            )}
            {!history && (
              <details>
                <summary className="cursor-pointer">Additional details</summary>
                <div className="grid2 mt-3">
                  {details.map((k) => (
                    <label className="capitalize" key={k}>
                      {k}
                      <input
                        value={f[k] || ""}
                        onChange={(e) => update({ [k]: e.target.value })}
                      />
                    </label>
                  ))}
                </div>
              </details>
            )}
          </fieldset>
        );
      })}
    </div>
  );
}
export function Proposals({ confirm }: { confirm: (codes: string[]) => void }) {
  const [text, set] = useState("");
  const run = useMutation({
    mutationFn: () => api<{ proposals: string[] }>("extract/", { text }),
  });
  return (
    <details>
      <summary className="cursor-pointer">
        Describe symptoms with Gemini
      </summary>
      <div className="stack mt-3">
        <label>
          Use synthetic text only. This text will be sent to Gemini.
          <textarea
            maxLength={1500}
            value={text}
            onChange={(e) => {
              set(e.target.value);
              run.reset();
            }}
          />
        </label>
        <Button
          type="button"
          variant="outline"
          disabled={!text || run.isPending}
          onClick={() => run.mutate()}
        >
          Extract suggestions
        </Button>
        {run.error && <p role="alert">{run.error.message}</p>}
        {run.data && (
          <>
            <p>{run.data.proposals.join(", ") || "No matching symptoms"}</p>
            <Button
              type="button"
              disabled={!run.data.proposals.length}
              onClick={() => {
                confirm(run.data.proposals);
                run.reset();
              }}
            >
              Confirm listed symptoms
            </Button>
          </>
        )}
      </div>
    </details>
  );
}
export function Check() {
  const [selected, change] = useState<Finding[]>([]);
  const catalogue = useData<Page<Symptom>>("symptoms/?all=1");
  const consent = useData<{ research: boolean }>("consent/");
  const [restore, setRestore] = useState(false);
  const past = useData<Page<Result>>("assessments/", restore);
  const navigate = useNavigate();
  const items = catalogue.data?.results || [];
  const history = items.filter((s) => s.category === "history");
  const symptoms = items.filter((s) => s.category !== "history");
  const urgent = selected.some((f) => {
    const entry = items.find((s) => s.code === f.symptom);
    return (
      f.state === "present" &&
      (entry?.alert ||
        f.values?.some((v) => entry?.urgent_options?.includes(v)))
    );
  });
  const positive = selected.filter(
    (f) =>
      f.state === "present" &&
      items.some((i) => i.code === f.symptom && i.feature),
  );
  const submit = useMutation({
    mutationFn: (form: FormData) =>
      api<Result>("assessments/", {
        direct: true,
        compare_nhamcs: form.has("compare_nhamcs"),
        findings: selected,
        vitals: measurements(form),
      }),
    onSuccess: async (result) => {
      await save();
      navigate("/results/" + result.id);
    },
  });
  return (
    <form
      className="stack"
      onSubmit={(e) => {
        e.preventDefault();
        if (!urgent && selected.length)
          submit.mutate(new FormData(e.currentTarget));
      }}
    >
      <div className="row">
        <h1>Symptom checker</h1>
        <span className="chip">Adult research demo</span>
      </div>
      <p>
        Use synthetic data only. For a possible emergency, contact local
        emergency services immediately.
      </p>
      <section className="card stack">
        <h2>What have you noticed?</h2>
        {catalogue.error ? (
          <p role="alert">{catalogue.error.message}</p>
        ) : !catalogue.data ? (
          <p>Loading catalogue…</p>
        ) : (
          <>
            <Proposals
              confirm={(codes) =>
                change([
                  ...selected,
                  ...codes
                    .filter((c) => !selected.some((f) => f.symptom === c))
                    .map((symptom) => ({ symptom, state: "present" })),
                ])
              }
            />
            {urgent && (
              <p role="alert">
                Stop this check-in. Contact local emergency services
                immediately.
              </p>
            )}
            <Selection items={symptoms} selected={selected} change={change} />
            <small>
              {symptoms.filter((i) => i.feature).length} modeled symptom fields
              · Other observations are saved separately. Unselected items remain
              unasked.
            </small>
          </>
        )}
      </section>
      <section className="card stack">
        <div className="row">
          <h2>Medical history</h2>
          <small>{history.length} fields · Optional</small>
        </div>
        <p>
          Confirm relevant history for this assessment. Free-text notes and
          medication lists stay outside the model.
        </p>
        <details
          onToggle={(e) => {
            if (e.currentTarget.open) setRestore(true);
          }}
        >
          <summary className="cursor-pointer">Review previous history</summary>
          {past.data?.results[0] ? (
            <div className="flex flex-wrap gap-2 mt-2">
              {past.data.results[0].findings
                .filter((f) => history.some((h) => h.code === f.symptom))
                .map((f) => (
                  <Button
                    type="button"
                    key={f.symptom}
                    disabled={selected.some((i) => i.symptom === f.symptom)}
                    onClick={() =>
                      change([
                        ...selected,
                        {
                          symptom: f.symptom,
                          state: f.state,
                          values: f.values,
                        },
                      ])
                    }
                  >
                    Confirm {f.name} · {f.state}
                  </Button>
                ))}
              <small>
                Only structured answers from your last check-in appear here.
              </small>
            </div>
          ) : (
            <p>{past.isLoading ? "Loading…" : "No previous check-in."}</p>
          )}
        </details>
        <Selection
          items={history}
          selected={selected}
          change={change}
          history
        />
      </section>
      <section className="card stack">
        <div className="row">
          <h2>Body vitals</h2>
          <small>Optional</small>
        </div>
        <p>
          All measurements are saved for trends. DDXPlus scores use symptoms and
          history only, alongside your profile.
        </p>
        <Measurements />
        <label className="flex items-center gap-2">
          <input type="checkbox" name="compare_nhamcs" className="w-auto" />
          Compare with the NHAMCS research model
        </label>
        <small>
          For eligible assessments, this separate model estimates broad US
          emergency department coding groups. Enter at least two of temperature,
          pulse, breathing rate, systolic pressure, diastolic pressure and
          oxygen saturation.
        </small>
        <details>
          <summary className="cursor-pointer">
            Supported NHAMCS symptoms and history
          </summary>
          <p>
            Include at least one of these symptoms.{" "}
            {symptoms
              .filter((s) => s.nhamcs)
              .map((s) => s.name)
              .join(" · ")}
          </p>
          <p>
            Optional history includes{" "}
            {history
              .filter((s) => s.nhamcs)
              .map((s) => s.name)
              .join(" · ")}
            .
          </p>
        </details>
      </section>
      <section className="card stack">
        <h2>{positive.length} modeled fields selected</h2>
        <p>
          Rankings require an adult age in your{" "}
          <Link to="/profile">profile</Link>, at least three reported fields
          including a symptom, and a sufficiently strong model score. Leave
          unknown information blank.
        </p>
        {urgent ? (
          <p>
            Assessment stopped. Contact local emergency services immediately.
          </p>
        ) : !consent.data?.research ? (
          <Link to="/privacy">Enable research consent to save</Link>
        ) : (
          <Button disabled={!selected.length || submit.isPending}>
            {submit.isPending ? "Saving…" : "Save assessment"}
          </Button>
        )}
        {submit.error && <p role="alert">{submit.error.message}</p>}
      </section>
    </form>
  );
}
function Followup({ id }: { id: number }) {
  const path = "assessments/" + id + "/followup/";
  const query = useData<{
    question?: { id: number; prompt: string };
    remaining: number;
  }>(path);
  const q = query.data?.question;
  const send = useMutation({
    mutationFn: (answer: string) => api(path, { id: q?.id, answer }),
    onSuccess: () => save(),
  });
  if (query.error) return <p role="alert">{query.error.message}</p>;
  if (!q)
    return <p>{query.isLoading ? "Loading…" : "No further questions."}</p>;
  return (
    <form
      key={q.id}
      className="stack"
      onSubmit={(e) => {
        e.preventDefault();
        send.mutate(String(new FormData(e.currentTarget).get("answer")));
      }}
    >
      <label>
        {q.prompt}
        <input required maxLength={250} name="answer" />
      </label>
      <small>
        Up to {query.data?.remaining} questions remaining. Enter “unknown” if
        unsure.
      </small>
      <Button disabled={send.isPending}>Save answer</Button>
      {send.error && <p role="alert">{send.error.message}</p>}
    </form>
  );
}
function SurveyPanel({
  result,
  findings,
}: {
  result: SurveyResult;
  findings: Finding[];
}) {
  return (
    <section className="card stack">
      <h2>NHAMCS research comparison</h2>
      {result.status === "available" ? (
        <>
          <p>
            These scores estimate which primary code group a US emergency
            department might record. They do not estimate personal disease risk
            or change DDXPlus scores.
          </p>
          <p>
            On eligible 2022 visits the top group matched 42.9% of records.
            Several groups were rarely identified. Do not use this for medical
            decisions.
          </p>
          <small>
            Age · {result.symptoms.length} symptom(s) · {result.history.length}{" "}
            history item(s) · {result.vitals.length} measurements
          </small>
          <details>
            <summary className="cursor-pointer">Inputs used</summary>
            <p>
              {[...result.symptoms, ...result.history]
                .map((k) => findings.find((f) => f.symptom === k)?.name || k)
                .join(" · ")}
            </p>
            <p>
              {result.vitals.map((k) => k.replaceAll("_", " ")).join(" · ")}
            </p>
            <small>NHAMCS 2016–2022 · {result.version}</small>
          </details>
          {result.groups.map((group) => (
            <div className="row line" key={group.name}>
              <span>{group.name}</span>
              <b>{(100 * group.score).toFixed(1)}%</b>
            </div>
          ))}
        </>
      ) : (
        <p>
          {result.status === "unsupported"
            ? "Comparison requires age 18–94, a mapped symptom and at least two supported measurements with compatible values."
            : "The NHAMCS model is unavailable."}
        </p>
      )}
    </section>
  );
}

export function Results() {
  const { id } = useParams();
  const [search, setSearch] = useState("");
  const { data, error } = useData<Result>("assessments/" + id + "/");
  if (!data) return <p>{error?.message || "Loading…"}</p>;
  return (
    <div className="stack">
      <h1>Assessment summary</h1>
      {data.status === "questionnaire" && (
        <section className="card">
          <Followup id={data.id} />
        </section>
      )}
      {data.research?.nhamcs && (
        <SurveyPanel result={data.research.nhamcs} findings={data.findings} />
      )}
      {data.research?.candidates?.length ? (
        <article className="card stack">
          <h2>Ranked research estimates</h2>
          <p>
            These percentages divide the model’s score among 47 synthetic
            labels. They are not your probability of disease. Multiple
            conditions, other diagnoses and no illness are not modeled.
          </p>
          <small>
            {data.research.feature_count} input tokens ·{" "}
            {data.research.version.slice(0, 8)} · No clinical validation
          </small>
          <label>
            Search all {data.research.candidates.length} conditions
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </label>
          {!data.research.candidates.some((c) =>
            c.condition.toLowerCase().includes(search.toLowerCase()),
          ) && <p>No matching condition in this model.</p>}
          {data.research.candidates.map(
            (c, i) =>
              c.condition.toLowerCase().includes(search.toLowerCase()) && (
                <Link
                  className="line"
                  key={c.condition}
                  to={"/diseases?name=" + encodeURIComponent(c.condition)}
                >
                  <div className="row">
                    <span>
                      {i + 1}. {c.condition}
                    </span>
                    <b>
                      {c.score < 0.0001 ? "<0.01" : (100 * c.score).toFixed(2)}%
                    </b>
                  </div>
                  <div
                    className="mt-2 h-1 rounded"
                    style={{ background: "var(--border)" }}
                  >
                    <div
                      className="h-1 rounded"
                      style={{
                        background: "var(--accent)",
                        width: 100 * c.score + "%",
                      }}
                    />
                  </div>
                </Link>
              ),
          )}
        </article>
      ) : null}
      <section className="card stack">
        <h2 className="capitalize">{data.status.replaceAll("_", " ")}</h2>
        {data.status === "emergency" ? (
          <p role="alert">Contact local emergency services immediately.</p>
        ) : (
          !data.research?.candidates?.length && (
            <p>
              No disease estimate.{" "}
              {data.status === "model_unavailable"
                ? "The partial-report model is unavailable."
                : data.status === "low_confidence"
                  ? "The strongest score was below the research cutoff."
                  : "This record does not meet model requirements."}
            </p>
          )
        )}
        {data.status === "profile_required" && (
          <Link to="/profile">Complete your profile before starting again</Link>
        )}
        {data.findings.map((f) => (
          <div className="row line" key={f.symptom}>
            {f.name || f.symptom.replaceAll("-", " ")}{" "}
            {(f.value_labels || f.values || []).join(", ")}
            <b>{f.state}</b>
          </div>
        ))}
        {data.answers?.map((a) => (
          <p key={a.prompt}>
            {a.prompt} · {a.text}
          </p>
        ))}
        {data.vitals.map((v) => (
          <p key={v.id}>
            {v.kind} · {v.value} {v.unit}
          </p>
        ))}
        <a
          download={"assessment-" + id + ".json"}
          href={
            "data:application/json;charset=utf-8," +
            encodeURIComponent(JSON.stringify(data, null, 2))
          }
        >
          Export summary
        </a>
      </section>
    </div>
  );
}
type ReplayData = {
  version: string;
  status: string;
  uncertainty: number;
  candidates: { condition: string; score: number }[];
};
export function Replay() {
  const past =
    useData<Page<{ id: number; case: number; result: ReplayData }>>(
      "predictions/",
    );
  const run = useMutation({
    mutationFn: (n: number) => api<ReplayData>("replay/", { case: n }),
    onSuccess: () => past.refetch(),
  });
  return (
    <div className="stack">
      <h1>Research model replay</h1>
      {past.data?.count ? (
        <details className="card">
          <summary>Recent synthetic replays</summary>
          {past.data.results.map((r) => (
            <div className="row line" key={r.id}>
              Case {r.case + 1}
              <span>
                {r.result.candidates[0]?.condition || "Abstained"} ·{" "}
                {r.result.version.slice(0, 8)}
              </span>
            </div>
          ))}
        </details>
      ) : null}
      <form
        className="card stack"
        onSubmit={(e) => {
          e.preventDefault();
          run.mutate(Number(new FormData(e.currentTarget).get("case")));
        }}
      >
        <p>
          Demonstration only · Complete synthetic DDXPlus records. These model
          scores are unrelated to your assessment and have no clinical
          interpretation.
        </p>
        <label>
          Synthetic record
          <select name="case">
            {Array.from({ length: 10 }, (_, i) => (
              <option key={i} value={i}>
                Case {i + 1}
              </option>
            ))}
          </select>
        </label>
        <Button disabled={run.isPending}>Run synthetic case</Button>
        {run.error && <p role="alert">{run.error.message}</p>}
        {run.data && (
          <>
            <h2>
              {run.data.status === "abstained"
                ? "Insufficient confidence"
                : "Ranked synthetic candidates"}
            </h2>
            {run.data.candidates.map((c) => (
              <Link
                className="row line"
                key={c.condition}
                to={"/diseases?name=" + encodeURIComponent(c.condition)}
              >
                {c.condition}
                <b>{c.score.toPrecision(3)}</b>
              </Link>
            ))}
            <small>
              Uncertainty (1 − top score) {run.data.uncertainty.toPrecision(3)}{" "}
              · Model {run.data.version}
            </small>
          </>
        )}
      </form>
    </div>
  );
}
