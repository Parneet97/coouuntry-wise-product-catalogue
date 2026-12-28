import { ArrowLeft, Eye, EyeOff, LogIn, ShieldCheck } from "lucide-react";
import { FormEvent, useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";

import { CountryCode } from "../components/domain";
import { Logo } from "../components/layout/Logo";
import { Button, Field } from "../components/ui";
import { ApiError } from "../lib/api";
import { homeFor, useAuth } from "../lib/auth";

// Seeded demo accounts (backend/app/seed.py) — shown so reviewers can try each role.
const DEMO = [
  { email: "superadmin@example.com", label: "Super Admin", hint: "All countries", code: null },
  { email: "ghana.admin@example.com", label: "Ghana Admin", hint: "Country Admin", code: "GH" },
  { email: "kenya.admin@example.com", label: "Kenya Admin", hint: "Country Admin", code: "KE" },
  { email: "uganda.admin@example.com", label: "Uganda Admin", hint: "Country Admin", code: "UG" },
];
const DEMO_PASSWORD = "Password@123";

export default function Login() {
  const { user, signIn } = useAuth();
  const navigate = useNavigate();
  const from = (useLocation().state as { from?: string } | null)?.from;
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [errors, setErrors] = useState<{ email?: string; password?: string; form?: string }>({});
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to={homeFor(user)} replace />;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const next: typeof errors = {};
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) next.email = "Enter a valid email address";
    if (!password) next.password = "Enter your password";
    setErrors(next);
    if (Object.keys(next).length) return;
    setBusy(true);
    try {
      const u = await signIn(email.trim(), password);
      navigate(from && !from.startsWith("/login") ? from : homeFor(u), { replace: true });
    } catch (err) {
      setErrors({ form: err instanceof ApiError ? err.message : "Sign-in failed. Please try again." });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-[1fr_1.1fr]">
      {/* brand panel */}
      <div className="relative hidden overflow-hidden bg-brand-950 p-10 text-white lg:flex lg:flex-col">
        <div aria-hidden className="pointer-events-none absolute inset-0 opacity-[0.07]"
          style={{ backgroundImage: "radial-gradient(circle at 1px 1px, #fff 1px, transparent 0)", backgroundSize: "22px 22px" }} />
        <div aria-hidden className="pointer-events-none absolute -bottom-40 -left-24 h-[28rem] w-[28rem] rounded-full bg-spice-400/20 blur-3xl" />
        <Link to="/" className="relative"><Logo inverted /></Link>
        <div className="relative mt-auto max-w-md">
          <ShieldCheck className="h-8 w-8 text-spice-300" />
          <h2 className="mt-5 text-3xl font-semibold leading-tight tracking-tight">One catalogue, three countries, every change checked.</h2>
          <p className="mt-4 text-[15px] leading-relaxed text-brand-100/75">
            Country admins request what their market sells. The Super Admin approves it before it goes live on the public catalogue.
          </p>
        </div>
      </div>

      {/* form */}
      <div className="flex flex-col px-5 py-8 sm:px-10">
        <Link to="/" className="inline-flex items-center gap-1.5 self-start text-sm text-ink-500 hover:text-ink-800">
          <ArrowLeft className="h-4 w-4" /> Public catalogue
        </Link>
        <div className="mx-auto my-auto w-full max-w-sm py-10">
          <div className="lg:hidden"><Logo /></div>
          <h1 className="mt-8 text-2xl font-semibold tracking-tight lg:mt-0">Sign in</h1>
          <p className="mt-1.5 text-sm text-ink-500">For Super Admins and Country Admins.</p>

          <form onSubmit={submit} noValidate className="mt-8 space-y-4">
            {errors.form && (
              <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">{errors.form}</div>
            )}
            <Field label="Email" htmlFor="email" error={errors.email}>
              <input id="email" type="email" autoComplete="username" value={email} autoFocus
                onChange={(e) => setEmail(e.target.value)} className={`input h-11 ${errors.email ? "input-error" : ""}`}
                placeholder="you@example.com" />
            </Field>
            <Field label="Password" htmlFor="password" error={errors.password}>
              <div className="relative">
                <input id="password" type={show ? "text" : "password"} autoComplete="current-password" value={password}
                  onChange={(e) => setPassword(e.target.value)} className={`input h-11 pr-10 ${errors.password ? "input-error" : ""}`} />
                <button type="button" onClick={() => setShow((s) => !s)} aria-label={show ? "Hide password" : "Show password"}
                  className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1.5 text-ink-400 hover:text-ink-700">
                  {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </Field>
            <Button type="submit" variant="primary" loading={busy} icon={LogIn} className="h-11 w-full">Sign in</Button>
          </form>

          <div className="mt-10">
            <div className="flex items-center gap-3 text-xs font-medium text-ink-400">
              <span className="h-px flex-1 bg-ink-200" /> Demo accounts <span className="h-px flex-1 bg-ink-200" />
            </div>
            <div className="mt-4 grid grid-cols-2 gap-2">
              {DEMO.map((d) => (
                <button key={d.email} type="button"
                  onClick={() => { setEmail(d.email); setPassword(DEMO_PASSWORD); setErrors({}); }}
                  className="rounded-lg border border-ink-200 bg-white p-3 text-left transition hover:border-brand-300 hover:bg-brand-50/40">
                  <span className="flex items-center gap-1.5 text-sm font-medium text-ink-900">
                    {d.code && <CountryCode code={d.code} />}{d.label}
                  </span>
                  <span className="mt-0.5 block text-xs text-ink-500">{d.hint}</span>
                </button>
              ))}
            </div>
            <p className="mt-3 text-center text-xs text-ink-400">Fills in the form. Password for all: {DEMO_PASSWORD}</p>
          </div>
        </div>
      </div>
    </div>
  );
}
