import { Link, useSearchParams } from "react-router-dom";
import { useData, type Page } from "./api";
type Disease = {
  id: number;
  name: string;
  code: string;
  reference: string;
  verified: string;
  [k: string]: string | number;
};
export function Diseases() {
  const [params] = useSearchParams();
  const name = params.get("name");
  const { data, error } = useData<Page<Disease>>(
    "diseases/?all=1&name=" + encodeURIComponent(name || ""),
  );
  const disease = data?.results.find((x) => x.name === name);
  const refs = useData<{ links: string[] }>(
    "diseases/" + disease?.id + "/references/",
    !!disease,
  );
  return (
    <div className="stack">
      <h1>{name || "Condition library"}</h1>
      {!data ? (
        <p>{error?.message || "Loading…"}</p>
      ) : name ? (
        disease ? (
          <article className="card stack">
            <small>
              {disease.code.startsWith("DDX-") ? "Research ID" : "ICD-10-CM"}{" "}
              {disease.code} · Source checked {disease.verified}
            </small>
            {[
              "description",
              "symptoms",
              "causes",
              "risks",
              "investigations",
              "treatments",
              "complications",
            ]
              .filter((k) => disease[k])
              .map((k) => (
                <section key={k}>
                  <h2 className="capitalize">
                    {k === "treatments"
                      ? "Medication and treatment context"
                      : k}
                  </h2>
                  <p>{disease[k]}</p>
                </section>
              ))}
            <p>
              Educational overview only. A clinician must confirm a diagnosis
              and determine which medicines, if any, are appropriate.
            </p>
            <Link to="/medicines">
              Medicine library and Indian pharmacy directory →
            </Link>
            {(refs.data?.links || [disease.reference]).map((url) => (
              <a key={url} href={url} rel="noreferrer" target="_blank">
                Source · {new URL(url).hostname} ↗
              </a>
            ))}
          </article>
        ) : (
          <p>
            No verified entry for this label.{" "}
            <Link to="/diseases">Browse available entries</Link>
          </p>
        )
      ) : (
        data.results.map((d) => (
          <Link
            className="card"
            key={d.id}
            to={"?name=" + encodeURIComponent(d.name)}
          >
            {d.name} · {d.code}
          </Link>
        ))
      )}
    </div>
  );
}

export function Medicines() {
  const medicines = useData<
    Page<{
      name: string;
      category: string;
      indications: string;
      interactions: string;
      contraindications: string;
      side_effects: string;
      prescription_required: boolean;
      reference: string;
      brands: string[];
    }>
  >("medicines/");
  const links =
    useData<Page<{ name: string; url: string; verified: string }>>(
      "pharmacies/",
    );
  return (
    <div className="stack">
      <h1>Medicine library</h1>
      <p>
        Educational references only. Consult a licensed professional about
        medicines and prescription requirements.
      </p>
      {!medicines.data ? (
        <p>{medicines.error?.message || "Loading…"}</p>
      ) : !medicines.data.count ? (
        <section className="card">
          No reviewed medication entries are available.
        </section>
      ) : (
        medicines.data.results.map((m) => (
          <article key={m.name} className="card stack">
            <h2>{m.name}</h2>
            <p>
              {m.category} · {m.brands.join(", ")}
            </p>
            <b>
              {m.prescription_required
                ? "Prescription required"
                : "See local requirements"}
            </b>
            <p>Indications · {m.indications}</p>
            <p>Contraindications · {m.contraindications}</p>
            <p>Interactions · {m.interactions}</p>
            <p>Side effects · {m.side_effects}</p>
            <a href={m.reference} rel="noreferrer">
              Source
            </a>
          </article>
        ))
      )}
      <section className="card stack">
        <h2>Indian pharmacy directory</h2>
        <p>
          External homepages only. No product, pricing or availability
          information.
        </p>
        {links.data?.results.map((l) => (
          <a key={l.url} href={l.url} target="_blank" rel="noreferrer">
            {l.name} ↗ · Checked {l.verified}
          </a>
        ))}
      </section>
    </div>
  );
}
