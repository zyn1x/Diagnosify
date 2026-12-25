import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { api, useData, save, type Page, type RecordItem } from "./api";
import { Button } from "./ui/button";

type Report = RecordItem & {
  labs: {
    id: number;
    original: string;
    page: number;
    confirmed: boolean;
    measured: string | null;
  }[];
};
export function Reports() {
  const [page, set] = useState(1);
  const list = useData<Page<Report>>("reports/?page=" + page);
  const navigate = useNavigate();
  const upload = useMutation({
    mutationFn: (body: FormData) => api<Report>("reports/", body),
    onSuccess: async (r) => {
      await save();
      navigate("/reports/" + r.id);
    },
  });
  return (
    <div className="stack">
      <h1>Medical reports</h1>
      <form
        className="card stack"
        onSubmit={(e) => {
          e.preventDefault();
          upload.mutate(new FormData(e.currentTarget));
        }}
      >
        <h2>Upload a report</h2>
        <p>
          Use synthetic PDF, PNG or JPEG documents only. Maximum 5 MiB and 8
          pages. Extraction runs locally.
        </p>
        <label>
          Report file
          <input
            required
            type="file"
            name="file"
            accept=".pdf,.jpg,.jpeg,.png"
          />
        </label>
        <Button disabled={upload.isPending}>
          {upload.isPending ? "Uploading…" : "Upload report"}
        </Button>
        {upload.error && <p role="alert">{upload.error.message}</p>}
      </form>
      {list.data?.results.map((r) => (
        <Link className="card row" key={r.id} to={"/reports/" + r.id}>
          Report {r.id} · {new Date(r.created).toLocaleDateString()}
          <span>{r.status}</span>
        </Link>
      ))}
      {list.error ? (
        <p role="alert">{list.error.message}</p>
      ) : !list.data ? (
        <p>Loading…</p>
      ) : (
        !list.data.count && <p>No reports yet.</p>
      )}
      <div className="row">
        {page > 1 && <Button onClick={() => set(page - 1)}>Previous</Button>}
        {list.data?.next && <Button onClick={() => set(page + 1)}>Next</Button>}
      </div>
    </div>
  );
}
export function Review() {
  const { id } = useParams();
  const path = "reports/" + id + "/";
  const navigate = useNavigate();
  const { data, error } = useData<Report>(path, true, 3000);
  const verify = useMutation({
    mutationFn: (ids: number[]) => api(path + "verify/", { ids }),
    onSuccess: () => save(),
  });
  if (!data) return <p>{error?.message || "Loading…"}</p>;
  return (
    <div className="stack">
      <h1>Review report {id}</h1>
      <section className="card stack">
        <div className="row">
          <span className="chip">{data.status.replaceAll("_", " ")}</span>
          <a href={"/api/v1/" + path + "download/"}>Download original</a>
        </div>
        {data.status === "verified" && (
          <a
            download="reviewed-labs.json"
            href={
              "data:application/json;charset=utf-8," +
              encodeURIComponent(
                JSON.stringify(
                  data.labs.filter((l) => l.confirmed),
                  null,
                  2,
                ),
              )
            }
          >
            Export confirmed results
          </a>
        )}
        {data.status === "review" && (
          <p>
            Check each line against your original. Select only matching values.
            Unchecked results will remain unverified.
          </p>
        )}
        {data.status === "unrecognized" && (
          <p>No supported lines found. No measurements were inferred.</p>
        )}
        {data.status.includes("failed") && (
          <p role="alert">
            Processing failed. Check the local worker and try another upload.
          </p>
        )}
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            verify.mutate(
              new FormData(e.currentTarget).getAll("lab").map(Number),
            );
          }}
        >
          {data.labs.map((l) => (
            <label key={l.id} className="line">
              <input
                name="lab"
                type="checkbox"
                defaultChecked={l.confirmed}
                disabled={data.status !== "review"}
                value={l.id}
              />{" "}
              {l.original} · Page {l.page} ·{" "}
              {l.confirmed ? "Patient confirmed" : "Unverified"}
            </label>
          ))}

          {data.status === "review" && (
            <Button disabled={verify.isPending}>Confirm selected values</Button>
          )}
          {verify.error && <p role="alert">{verify.error.message}</p>}
        </form>
        <Button
          variant="outline"
          onClick={async () => {
            if (confirm("Delete report and results?")) {
              await api(path, undefined, "DELETE");
              await save();
              navigate("/reports");
            }
          }}
        >
          Delete report
        </Button>
      </section>
    </div>
  );
}
