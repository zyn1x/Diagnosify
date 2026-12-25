import {
  Activity,
  ArrowRight,
  ClipboardList,
  FileText,
  HeartPulse,
  House,
  LogOut,
  Menu,
  Moon,
  Plus,
  ShieldCheck,
  Stethoscope,
  Sun,
  UserRound,
  ChartNoAxesCombined,
  MessagesSquare,
  Pill,
  BookOpen,
  FlaskConical,
} from "lucide-react";
import {
  BrowserRouter,
  Link,
  NavLink,
  Navigate,
  Routes,
  Route,
  useLocation,
} from "react-router-dom";
import { useState } from "react";
import { QueryClientProvider } from "@tanstack/react-query";
import {
  api,
  cache,
  useData,
  type Profile,
  type Session,
  type RecordItem,
  type Page,
  type Vital,
} from "./api";
import { Auth, Settings } from "./Account";
import { Button } from "./ui/button";

import { Check, Results, Replay } from "./Assessment";
import { Reports, Review } from "./Reports";
import { Diseases } from "./Library";
import { Medicines } from "./Library";
import { Assistant } from "./Assistant";
import { lazy, Suspense } from "react";
const Records = lazy(() =>
  import("./Records").then((m) => ({ default: m.Records })),
);
const Analytics = lazy(() =>
  import("./Records").then((m) => ({ default: m.Analytics })),
);
export function Brand() {
  return (
    <Link className="brand" to="/">
      <span>
        <Activity size={23} />
      </span>
      Diagnosify
    </Link>
  );
}
function Wave() {
  return (
    <svg className="wave" viewBox="0 0 500 300" fill="none" aria-hidden="true">
      {Array.from({ length: 35 }, (_, i) => (
        <path
          key={i}
          d={`M0 ${150 + i * 3} C 115 ${40 + i * 6},135 ${340 - i * 7},224 ${110 + i * 2} S 340 ${20 + i * 5},510 ${170 - i * 4}`}
          stroke="currentColor"
          strokeOpacity={0.35 + i / 65}
          strokeWidth="1.4"
        />
      ))}
    </svg>
  );
}
export function Landing() {
  return (
    <section className="hero">
      <Wave />
      <div>
        <span className="tag">
          <FlaskConical size={16} /> Research edition
        </span>
        <h1>
          Your health story,
          <br />
          in one place.
        </h1>
        <p>
          Explore symptoms, review reports and track changes over time in a
          private, local workspace.
        </p>
        <Button asChild>
          <Link to="/auth/register">
            Create account <ArrowRight size={18} />
          </Link>
        </Button>
      </div>
    </section>
  );
}
export function Status({ error }: { error?: Error | null }) {
  return (
    <p role={error ? "alert" : "status"}>
      {error ? error.message : "Loading…"}
    </p>
  );
}
function Dashboard() {
  const user = useData<Profile>("profile/");
  const history = useData<Page<RecordItem>>("assessments/");
  const vitals = useData<Page<Vital>>("vitals/");
  const error = user.error || history.error || vitals.error;
  if (error || !user.data || !history.data || !vitals.data)
    return <Status error={error} />;
  const p = user.data;
  return (
    <div className="stack">
      <div className="row">
        <div>
          <small>
            {new Date().toLocaleDateString("en", {
              weekday: "long",
              month: "long",
              day: "numeric",
            })}
          </small>
          <h1>Welcome{p.name ? ", " + p.name : ""}</h1>
        </div>
        <Link to="/profile" className="chip">
          <UserRound size={17} />
          {p.age
            ? p.age +
              " years · " +
              (p.height_cm ? p.height_cm + " cm" : "Profile")
            : "Complete profile"}
        </Link>
      </div>
      <section className="hero compact">
        <Wave />
        <div>
          <h2>How are you feeling?</h2>
          <p>Record your symptoms and measurements for a research check-in.</p>
          <Button asChild>
            <Link to="/check">
              <Plus size={18} /> New assessment
            </Link>
          </Button>
        </div>
      </section>
      <div className="grid2">
        <article className="card stack">
          <div className="row">
            <h2>Latest vitals</h2>
            <Link to="/analytics">Trends →</Link>
          </div>
          {vitals.data.results
            .filter((v, i, a) => a.findIndex((x) => x.kind === v.kind) === i)
            .slice(0, 4)
            .map((v) => (
              <div className="row line" key={v.id}>
                <span>{v.kind.replaceAll("_", " ")}</span>
                <b>
                  {v.value} {v.unit}
                </b>
              </div>
            ))}
          {!vitals.data.count && (
            <Empty icon={HeartPulse} text="No measurements yet" />
          )}
          <Link to="/analytics">Record a measurement</Link>
        </article>
        <article className="card stack">
          <div className="row">
            <h2>Assessments</h2>
            <Link to="/assessments">View all →</Link>
          </div>
          {history.data.results.slice(0, 4).map((r) => (
            <Link className="row line" key={r.id} to={"/results/" + r.id}>
              {new Date(r.created).toLocaleDateString()}{" "}
              <span>{r.status.replaceAll("_", " ")}</span>
            </Link>
          ))}
          {!history.data.count && (
            <Empty
              icon={ClipboardList}
              text="Your check-ins will appear here"
            />
          )}
          <Link to="/replay">Explore a synthetic model case</Link>
        </article>
      </div>
      <div className="grid2">
        {[
          ["Medical reports", "/reports"],
          ["Medications & history", "/history"],
        ].map(([title, path]) => (
          <Link key={path} className="card row" to={path}>
            {title}
            <ArrowRight size={18} />
          </Link>
        ))}
      </div>
    </div>
  );
}
function Empty({
  icon: Icon,
  text,
}: {
  icon: typeof HeartPulse;
  text: string;
}) {
  return (
    <div className="empty">
      <Icon size={30} />
      <p>{text}</p>
    </div>
  );
}
const navigation = [
  ["Overview", "dashboard", House],
  ["Symptom checker", "check", Stethoscope],
  ["Assessments", "assessments", ClipboardList],
  ["Medical reports", "reports", FileText],
  ["Health analytics", "analytics", ChartNoAxesCombined],
  ["Medical history", "history", HeartPulse],
  ["Model replay", "replay", FlaskConical],
  ["Conditions", "diseases", BookOpen],
  ["Medicines", "medicines", Pill],
  ["Assistant", "assistant", MessagesSquare],
  ["Profile", "profile", UserRound],
  ["Privacy", "privacy", ShieldCheck],
] as const;
function Shell() {
  const [dark, toggle] = useState(localStorage.theme === "dark");
  const [open, menu] = useState(false);
  const session = useData<Session>("session/");
  const path = useLocation().pathname;
  const logged = !!session.data?.email;
  return (
    <div className={(dark ? "dark " : "") + (logged ? "workspace" : "public")}>
      <header>
        <div className="flex items-center gap-3">
          {logged && (
            <button
              className="mobile"
              aria-label="Navigation"
              onClick={() => menu(!open)}
            >
              <Menu />
            </button>
          )}
          <Brand />
        </div>
        <div className="flex items-center gap-4">
          <button
            aria-label="Switch theme"
            onClick={() => {
              localStorage.theme = dark ? "light" : "dark";
              toggle(!dark);
            }}
          >
            {dark ? <Sun /> : <Moon />}
          </button>
          {logged ? (
            <button
              className="chip"
              onClick={async () => {
                await api("auth/logout/", {});
                location.replace("/");
              }}
            >
              <LogOut size={16} />
              Sign out
            </button>
          ) : (
            <Button asChild variant="outline">
              <Link to="/auth/login">Sign in</Link>
            </Button>
          )}
        </div>
      </header>
      {logged && (
        <nav className={open ? "open" : ""}>
          {navigation.map(([label, route, Icon]) => (
            <NavLink onClick={() => menu(false)} key={route} to={"/" + route}>
              <Icon size={19} />
              {label}
            </NavLink>
          ))}
        </nav>
      )}
      <main key={path}>
        {session.error || !session.data ? (
          <Status error={session.error} />
        ) : logged ? (
          <Routes>
            <Route path="/" element={<Navigate to="/dashboard" />} />
            <Route path="/auth/*" element={<Navigate to="/dashboard" />} />
            <Route path="/check" element={<Check />} />
            <Route path="/results/:id" element={<Results />} />
            <Route path="/replay" element={<Replay />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/reports/:id" element={<Review />} />
            <Route path="/diseases" element={<Diseases />} />
            <Route path="/medicines" element={<Medicines />} />
            <Route path="/assistant" element={<Assistant />} />
            <Route
              path="/history"
              element={
                <Suspense fallback="Loading…">
                  <Records />
                </Suspense>
              }
            />
            <Route
              path="/assessments"
              element={
                <Suspense fallback="Loading…">
                  <Records assessments />
                </Suspense>
              }
            />
            <Route
              path="/analytics"
              element={
                <Suspense fallback="Loading…">
                  <Analytics />
                </Suspense>
              }
            />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/profile" element={<Settings />} />
            <Route path="/privacy" element={<Settings privacy />} />
            <Route
              path="*"
              element={
                <Link to="/dashboard">
                  Page unavailable · Return to overview
                </Link>
              }
            />
          </Routes>
        ) : (
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route path="/auth/:action" element={<Auth />} />
            <Route path="*" element={<Navigate to="/auth/login" />} />
          </Routes>
        )}
        <footer>
          <ShieldCheck size={17} /> Educational prototype. Use synthetic data
          only. No clinical diagnosis.
        </footer>
      </main>
    </div>
  );
}
export function App() {
  return (
    <QueryClientProvider client={cache}>
      <BrowserRouter>
        <Shell />
      </BrowserRouter>
    </QueryClientProvider>
  );
}
