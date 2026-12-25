import { useState } from "react";
import { Link } from "react-router-dom";
import {
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { useMutation } from "@tanstack/react-query";
import {
  api,
  useData,
  save,
  type Page,
  type RecordItem,
  type Vital,
} from "./api";
import { Button } from "./ui/button";
import { Measurements, measurements, units } from "./Assessment";

function Pager({
  page,
  next,
  set,
}: {
  page: number;
  next?: string | null;
  set: (v: number) => void;
}) {
  return (
    <div className="row">
      {page > 1 && (
        <Button variant="outline" onClick={() => set(page - 1)}>
          Previous
        </Button>
      )}
      {next && (
        <Button variant="outline" onClick={() => set(page + 1)}>
          Next
        </Button>
      )}
    </div>
  );
}
export function Records({ assessments = false }) {
  const [kind, select] = useState(assessments ? "assessments" : "history");
  const [page, set] = useState(1);
  const path = kind + "/";
  const list = useData<Page<RecordItem>>(path + "?page=" + page);
  const create = useMutation({
    mutationFn: (data: FormData) => api(path, Object.fromEntries(data)),
    onSuccess: () => {
      set(1);
      return save();
    },
  });
  return (
    <div className="stack">
      <h1>{assessments ? "Assessment history" : "Medical history"}</h1>
      {!assessments && (
        <>
          <div className="row">
            {["history", "medications", "allergies"].map((k) => (
              <Button
                key={k}
                variant={kind === k ? "default" : "outline"}
                className="capitalize"
                onClick={() => {
                  select(k);
                  set(1);
                }}
              >
                {k}
              </Button>
            ))}
          </div>
          <form
            key={kind}
            className="card stack"
            onSubmit={async (e) => {
              e.preventDefault();
              const form = e.currentTarget;
              await create.mutateAsync(new FormData(form));
              form.reset();
            }}
          >
            <small>Patient-reported · Unverified</small>
            {kind === "history" && (
              <label>
                Category
                <select name="category">
                  {["illness", "chronic", "family", "surgery"].map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
              </label>
            )}
            {kind === "medications" && (
              <label>
                Use
                <select name="current">
                  <option value="true">Current</option>
                  <option value="false">Previous</option>
                </select>
              </label>
            )}
            <label>
              Name
              <input required name="name" maxLength={160} />
            </label>
            <label>
              Notes
              <textarea name="notes" maxLength={1200} />
            </label>
            <Button disabled={create.isPending}>Add record</Button>
            {create.error && <p role="alert">{create.error.message}</p>}
          </form>
        </>
      )}
      {list.error ? (
        <p role="alert">{list.error.message}</p>
      ) : !list.data ? (
        <p>Loading…</p>
      ) : !list.data.count ? (
        <p>No records yet.</p>
      ) : (
        list.data.results.map((r) =>
          assessments ? (
            <Link className="card row" key={r.id} to={"/results/" + r.id}>
              {new Date(r.created).toLocaleString()}
              <span>{r.status.replaceAll("_", " ")}</span>
            </Link>
          ) : (
            <article key={r.id} className="card row">
              <div>
                <h2>{r.name}</h2>
                <p>
                  {r.category ||
                    (kind === "medications"
                      ? r.current
                        ? "Current"
                        : "Previous"
                      : "")}{" "}
                  {r.notes}
                </p>
              </div>
              <Button
                variant="outline"
                onClick={async () => {
                  if (confirm("Delete this entry?")) {
                    await api(path + r.id + "/", undefined, "DELETE");
                    await save();
                  }
                }}
              >
                Delete
              </Button>
            </article>
          ),
        )
      )}
      <Pager page={page} next={list.data?.next} set={set} />
    </div>
  );
}

export function Analytics() {
  const [kind, select] = useState("temperature");
  const [page, set] = useState(1);
  const list = useData<Page<Vital>>("vitals/?kind=" + kind + "&page=" + page);
  const add = useMutation({
    mutationFn: async (form: FormData) => {
      const entries = measurements(form);
      if (!entries.length) throw Error("Enter at least one measurement.");
      await api("measurements/", entries);
      select(entries[0].kind);
      set(1);
      await save();
    },
  });
  return (
    <div className="stack">
      <h1>Health analytics</h1>
      <article className="card stack">
        <label>
          Trend · {units[kind][0]}
          <select
            value={kind}
            onChange={(e) => {
              select(e.target.value);
              set(1);
            }}
          >
            {Object.keys(units).map((k) => (
              <option key={k} value={k}>
                {k.replaceAll("_", " ")}
              </option>
            ))}
          </select>
        </label>
        {!list.data ? (
          <p>{list.error?.message || "Loading…"}</p>
        ) : !list.data.count ? (
          <p>No measurements for this metric.</p>
        ) : (
          <>
            <ResponsiveContainer width="100%" height={220}>
              <LineChart
                data={list.data.results
                  .slice()
                  .reverse()
                  .map((v) => ({
                    date: new Date(v.measured).toLocaleString(),
                    value: +v.normalized.toFixed(3),
                  }))}
              >
                <CartesianGrid strokeDasharray="3 4" />
                <XAxis dataKey="date" minTickGap={50} />
                <YAxis domain={["auto", "auto"]} />
                <Tooltip />
                <Line dataKey="value" stroke="#0a998e" strokeWidth={3} />
              </LineChart>
            </ResponsiveContainer>
            {list.data.results.map((v) => (
              <div key={v.id} className="row line">
                <small>{new Date(v.measured).toLocaleString()}</small>
                <b>
                  {v.value} {v.unit}
                </b>
              </div>
            ))}
          </>
        )}
        <Pager page={page} next={list.data?.next} set={set} />
      </article>
      <form
        className="card stack"
        onSubmit={async (e) => {
          e.preventDefault();
          const f = e.currentTarget;
          add.mutate(new FormData(f), { onSuccess: () => f.reset() });
        }}
      >
        <h2>Record measurements</h2>
        <Measurements />
        <Button disabled={add.isPending}>Save measurements</Button>
        {add.error && <p role="alert">{add.error.message}</p>}
        {add.isSuccess && <p role="status">Measurements saved</p>}
      </form>
    </div>
  );
}
