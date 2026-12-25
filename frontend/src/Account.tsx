import { Link, useNavigate, useParams } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { api, cache, useData, type Profile } from "./api";
import { Button } from "./ui/button";
import { useState } from "react";
import { useMutation } from "@tanstack/react-query";

export function Auth() {
  const { action = "login" } = useParams();
  const navigate = useNavigate();
  const titles: Record<string, string> = {
    login: "Welcome back",
    register: "Create an account",
    forgot: "Recover access",
    verify: "Verify your email",
    reset: "Reset password",
  };
  const code = ["verify", "reset"].includes(action);
  const pwd = !["verify", "forgot"].includes(action);
  const schema = z.object({
    email: code ? z.string().optional() : z.email(),
    password: pwd ? z.string().min(8) : z.string().optional(),
    code: code
      ? z
          .string()
          .regex(/^\d+\.[\w-]+$/, "Enter the full code including the dot.")
      : z.string().optional(),
  });
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
    setError,
  } = useForm({ resolver: zodResolver(schema) });
  if (!titles[action]) return <Link to="/">Return home</Link>;
  return (
    <form
      className="card stack auth"
      onSubmit={handleSubmit(async (values) => {
        const [uid, token] = values.code?.split(".") || [];
        try {
          await api("auth/" + action + "/", {
            email: values.email,
            password: values.password,
            uid,
            token,
          });
          cache.clear();
          navigate(
            action === "register"
              ? "/auth/verify"
              : action === "forgot"
                ? "/auth/reset"
                : action === "login"
                  ? "/dashboard"
                  : "/auth/login",
          );
        } catch (e) {
          setError("root", { message: (e as Error).message });
        }
      })}
    >
      <h1>{titles[action]}</h1>
      {code ? (
        <>
          <p>Copy the code from your local development mailbox.</p>
          <label>
            Email code
            <input {...register("code")} />
          </label>
        </>
      ) : (
        <label>
          Email address
          <input autoComplete="email" {...register("email")} />
        </label>
      )}
      {pwd && (
        <label>
          Password
          <input
            type="password"
            autoComplete={
              action === "login" ? "current-password" : "new-password"
            }
            {...register("password")}
          />
        </label>
      )}
      {Object.entries(errors).map(([key, e]) => (
        <p key={key} role="alert">
          {e?.message}
        </p>
      ))}
      <Button disabled={isSubmitting}>
        {action === "login" ? "Sign in" : "Continue"}
      </Button>
      <div className="row">
        <Link to={action === "login" ? "/auth/register" : "/auth/login"}>
          {action === "login" ? "Create account" : "Sign in"}
        </Link>
        {action === "login" && <Link to="/auth/forgot">Forgot password?</Link>}
      </div>
      {action === "login" && (
        <Link to="/auth/verify">Enter verification code</Link>
      )}
    </form>
  );
}
export function Settings({ privacy = false }) {
  const profile = useData<Profile>("profile/");
  const consent = useData<{ research: boolean; external_ai: boolean }>(
    "consent/",
  );
  const [status, set] = useState("");
  const remove = useMutation({
    mutationFn: (password: string) => api("auth/delete/", { password }),
    onSuccess: () => location.replace("/"),
  });
  const p = profile.data;
  const c = consent.data;
  if (profile.error || consent.error)
    return <p role="alert">Could not load settings.</p>;
  if (!p || !c) return <p>Loading settings…</p>;
  return (
    <div className="stack">
      <h1>{privacy ? "Privacy & consent" : "Health profile"}</h1>
      <form
        className="card stack"
        onSubmit={async (e) => {
          e.preventDefault();
          const form = new FormData(e.currentTarget);
          const data = Object.fromEntries(form);
          try {
            await api(
              privacy ? "consent/" : "profile/",
              privacy
                ? {
                    research: form.has("research"),
                    external_ai: form.has("external_ai"),
                  }
                : {
                    ...data,
                    age: data.age || null,
                    height_cm: data.height_cm || null,
                    weight_kg: data.weight_kg || null,
                  },
              privacy ? "POST" : "PATCH",
            );
            await cache.invalidateQueries();
            set("Saved");
          } catch (e) {
            set((e as Error).message);
          }
        }}
      >
        {privacy ? (
          <>
            <p>
              Use synthetic data only. Records stay on your local installation.
              Withdrawing consent blocks new assessments but keeps existing
              records until deletion.
            </p>
            <label>
              <input
                type="checkbox"
                name="research"
                defaultChecked={c.research}
              />{" "}
              Allow local research assessments
            </label>
            <label>
              <input
                type="checkbox"
                name="external_ai"
                defaultChecked={c.external_ai}
              />{" "}
              Send text I explicitly submit for AI processing to Gemini when
              configured
            </label>
          </>
        ) : (
          <>
            <p>Self-reported information · Adults only</p>
            <label>
              Preferred name
              <input name="name" defaultValue={p.name} />
            </label>
            <div className="grid2">
              <label>
                Age
                <input
                  name="age"
                  type="number"
                  min="0"
                  max="130"
                  defaultValue={p.age ?? ""}
                />
              </label>
              <label>
                Sex
                <select name="sex" defaultValue={p.sex}>
                  <option value="U">Unspecified</option>
                  <option value="F">Female</option>
                  <option value="M">Male</option>
                </select>
              </label>
              <label>
                Height (cm)
                <input
                  name="height_cm"
                  type="number"
                  step="any"
                  defaultValue={p.height_cm ?? ""}
                />
              </label>
              <label>
                Weight (kg)
                <input
                  name="weight_kg"
                  type="number"
                  step="any"
                  defaultValue={p.weight_kg ?? ""}
                />
              </label>
            </div>
            <label>
              Lifestyle
              <textarea name="lifestyle" defaultValue={p.lifestyle} />
            </label>
          </>
        )}
        <Button>Save changes</Button>
        <p role="status">{status}</p>
      </form>
      {privacy && (
        <form
          className="card stack"
          onSubmit={(e) => {
            e.preventDefault();
            if (confirm("Permanently delete this account and its records?"))
              remove.mutate(
                String(new FormData(e.currentTarget).get("password")),
              );
          }}
        >
          <h2>Delete account</h2>
          <label>
            Confirm password
            <input type="password" name="password" required />
          </label>
          <Button variant="outline">Delete permanently</Button>
          {remove.error && <p role="alert">{remove.error.message}</p>}
        </form>
      )}
    </div>
  );
}
