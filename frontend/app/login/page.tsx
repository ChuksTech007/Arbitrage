"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, setToken } from "@/lib/api";

export default function Login() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setErr("");
    try {
      const r = await api("/api/auth/login", { method: "POST", body: JSON.stringify({ email, password }) });
      setToken(r.token);
      router.push("/");
    } catch (ex: any) {
      setErr(ex.message);
    }
  }

  return (
    <form className="card auth-card" onSubmit={submit}>
      <div className="auth-mark">OI</div>
      <h1>Sign in</h1>
      <p className="lede">Free account unlocks watchlists, alerts, saved calculations, and bet tracking. Browsing stays open to guests.</p>
      <div className="field">
        <label>Email</label>
        <input value={email} onChange={(e) => setEmail(e.target.value)} type="email" required autoComplete="email" />
      </div>
      <div className="field">
        <label>Password</label>
        <input value={password} onChange={(e) => setPassword(e.target.value)} type="password" required autoComplete="current-password" />
      </div>
      {err && <p className="error">{err}</p>}
      <button className="btn" type="submit">
        Sign in
      </button>
      <p className="muted">
        No account? <Link href="/register">Create one</Link>
      </p>
    </form>
  );
}
