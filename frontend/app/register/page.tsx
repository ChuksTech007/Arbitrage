"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, setToken } from "@/lib/api";

export default function Register() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setErr("");
    try {
      const r = await api("/api/auth/register", { method: "POST", body: JSON.stringify({ email, password }) });
      setToken(r.token);
      router.push("/settings");
    } catch (ex: any) {
      setErr(ex.message);
    }
  }

  return (
    <form className="card auth-card" onSubmit={submit}>
      <div className="auth-mark">OI</div>
      <h1>Create a free account</h1>
      <p className="lede">No subscription. Registration is only for personal features.</p>
      <div className="field">
        <label>Email</label>
        <input value={email} onChange={(e) => setEmail(e.target.value)} type="email" required autoComplete="email" />
      </div>
      <div className="field">
        <label>Password (min 8 characters)</label>
        <input value={password} onChange={(e) => setPassword(e.target.value)} type="password" minLength={8} required autoComplete="new-password" />
      </div>
      {err && <p className="error">{err}</p>}
      <button className="btn" type="submit">
        Register
      </button>
      <p className="muted">
        Already registered? <Link href="/login">Sign in</Link>
      </p>
    </form>
  );
}
