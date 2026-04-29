import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

export default function Login() {
  const [mode, setMode] = useState("signin");
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const { login, register } = useAuth();
  const nav = useNavigate();

  const isCreate = mode === "create";

  const updateForm = (key, value) => {
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const validate = () => {
    if (isCreate && !form.name.trim()) return "Full name is required.";
    if (!form.email.trim()) return "Gmail or email is required.";
    if (!form.email.includes("@") || !form.email.includes(".")) {
      return "Enter a valid Gmail or email address.";
    }
    if (form.password.length < 6) return "Password must be at least 6 characters.";
    return "";
  };

  const handleSubmit = async () => {
    const validationError = validate();
    if (validationError) {
      setError(validationError);
      return;
    }

    setLoading(true);
    setError("");

    try {
      if (isCreate) {
        await register({
          name: form.name.trim(),
          email: form.email.trim(),
          password: form.password,
        });
      } else {
        await login({
          email: form.email.trim(),
          password: form.password,
        });
      }
      nav("/", { replace: true });
    } catch (e) {
      setError(
        e?.response?.data?.error ||
          (isCreate
            ? "Account could not be created."
            : "Sign in failed. Check email and password.")
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-sp-bg p-4 text-white">
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-1/3 left-1/2 h-96 w-96 -translate-x-1/2 -translate-y-1/2 rounded-full bg-sp-accent/5 blur-3xl" />
        <div className="absolute top-2/3 left-1/3 h-64 w-64 rounded-full bg-sp-teal/5 blur-3xl" />
      </div>

      <div className="relative w-full max-w-md">
        <div className="mb-8 text-center">
          <div className="mx-auto mb-3 grid h-12 w-12 place-items-center rounded-2xl bg-gradient-to-br from-sp-accent to-sp-teal text-xl">
            SP
          </div>
          <h1 className="text-2xl font-semibold">StudentPlus AI</h1>
          <p className="mt-1 text-sm text-sp-muted">
            {isCreate ? "Create your student account" : "Sign in to continue"}
          </p>
        </div>

        <div className="card space-y-4">
          <div className="grid grid-cols-2 rounded-2xl bg-slate-950/50 p-1">
            <button
              onClick={() => {
                setMode("signin");
                setError("");
              }}
              className={`rounded-xl py-2 text-sm font-semibold ${
                !isCreate ? "bg-cyan-500 text-slate-950" : "text-slate-300"
              }`}
            >
              Sign In
            </button>
            <button
              onClick={() => {
                setMode("create");
                setError("");
              }}
              className={`rounded-xl py-2 text-sm font-semibold ${
                isCreate ? "bg-cyan-500 text-slate-950" : "text-slate-300"
              }`}
            >
              Create Account
            </button>
          </div>

          {isCreate && (
            <div>
              <p className="mb-1.5 text-xs text-sp-muted">Full Name</p>
              <input
                className="input-field"
                type="text"
                placeholder="Your name"
                value={form.name}
                onChange={(e) => updateForm("name", e.target.value)}
              />
            </div>
          )}

          <div>
            <p className="mb-1.5 text-xs text-sp-muted">Gmail / Email</p>
            <input
              className="input-field"
              type="email"
              placeholder="name@gmail.com"
              value={form.email}
              onChange={(e) => updateForm("email", e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
            />
          </div>

          <div>
            <p className="mb-1.5 text-xs text-sp-muted">Password</p>
            <input
              className="input-field"
              type="password"
              placeholder="Minimum 6 characters"
              value={form.password}
              onChange={(e) => updateForm("password", e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
            />
          </div>

          {error && (
            <div className="rounded-2xl border border-red-400/20 bg-red-400/10 px-4 py-3 text-sm text-red-200">
              {error}
            </div>
          )}

          <button
            onClick={handleSubmit}
            disabled={loading}
            className="btn-primary w-full justify-center disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading
              ? isCreate
                ? "Creating..."
                : "Signing in..."
              : isCreate
              ? "Create Account"
              : "Sign In"}
          </button>

          <p className="text-center text-xs text-sp-muted">
            {isCreate
              ? "Already have an account? Choose Sign In."
              : "New user? Choose Create Account first."}
          </p>
        </div>
      </div>
    </div>
  );
}
