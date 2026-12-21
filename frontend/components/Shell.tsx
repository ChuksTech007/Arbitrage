"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { api, setToken } from "@/lib/api";
import { Icon } from "./icons";

const NAV = [
  {
    label: "Discover",
    items: [
      { href: "/", label: "Dashboard", icon: "grid" },
      { href: "/surebets", label: "Surebets", icon: "target" },
      { href: "/value-bets", label: "Value Bets", icon: "trend" },
      { href: "/middles", label: "Middles", icon: "layers" },
    ],
  },
  {
    label: "Markets",
    items: [
      { href: "/comparison", label: "Odds Comparison", icon: "compare" },
      { href: "/matches", label: "Matches", icon: "ball" },
      { href: "/live", label: "Live", icon: "live" },
    ],
  },
  {
    label: "Tools",
    items: [
      { href: "/calculator", label: "Calculator", icon: "calc" },
      { href: "/history", label: "History & Analytics", icon: "chart" },
    ],
  },
  {
    label: "Account",
    items: [
      { href: "/alerts", label: "Alerts", icon: "bell" },
      { href: "/settings", label: "Settings", icon: "settings" },
    ],
  },
];

type Me = {
  email: string;
  is_admin: boolean;
  preferred_theme: string;
  unread_notifications: number;
};

function titleFor(path: string) {
  if (path.startsWith("/matches/") && path !== "/matches") return "Match Centre";
  if (path.startsWith("/admin")) return "Monitoring";
  for (const g of NAV) {
    const hit = g.items.find((i) => i.href === path);
    if (hit) return hit.label;
  }
  if (path === "/login") return "Sign in";
  if (path === "/register") return "Register";
  return "Odds Intelligence";
}

function groupFor(path: string) {
  if (path.startsWith("/admin")) return "Admin";
  if (path.startsWith("/matches/")) return "Markets";
  for (const g of NAV) {
    if (g.items.some((i) => i.href === path)) return g.label;
  }
  return "Workspace";
}

export function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const [theme, setTheme] = useState("dark");
  const [me, setMe] = useState<Me | null>(null);
  const [navOpen, setNavOpen] = useState(false);

  useEffect(() => {
    const stored = localStorage.getItem("oi_theme") || "dark";
    setTheme(stored);
    document.documentElement.setAttribute("data-theme", stored);
    api("/api/auth/me")
      .then((u) => {
        setMe(u);
        if (u.preferred_theme) {
          setTheme(u.preferred_theme);
          document.documentElement.setAttribute("data-theme", u.preferred_theme);
        }
      })
      .catch(() => setMe(null));
  }, [path]);

  useEffect(() => {
    setNavOpen(false);
  }, [path]);

  useEffect(() => {
    document.body.style.overflow = navOpen ? "hidden" : "";
    return () => {
      document.body.style.overflow = "";
    };
  }, [navOpen]);

  function applyTheme(next: "dark" | "light") {
    if (next === theme) return;
    setTheme(next);
    localStorage.setItem("oi_theme", next);
    document.documentElement.setAttribute("data-theme", next);
    if (me) api("/api/account/settings", { method: "PUT", body: JSON.stringify({ preferred_theme: next }) }).catch(() => null);
  }

  function logout() {
    setToken(null);
    setMe(null);
    router.push("/");
  }

  const crumb = useMemo(() => ({ group: groupFor(path), title: titleFor(path) }), [path]);
  const auth = path === "/login" || path === "/register";
  const initial = me?.email?.[0]?.toUpperCase() || "G";

  return (
    <div className={auth ? "app auth-mode" : "app"}>
      <div className="sim-banner" role="status">
        <span className="pill">DEMO</span>
        <span>
          Simulated odds<span className="long"> for demonstration</span> — not live Nigerian bookmaker prices.
        </span>
      </div>
      <header className="topbar">
        <button
          className="menu-btn"
          type="button"
          aria-label={navOpen ? "Close navigation" : "Open navigation"}
          aria-expanded={navOpen}
          aria-controls="app-sidebar"
          onClick={() => setNavOpen((v) => !v)}
        >
          <Icon name={navOpen ? "close" : "menu"} />
        </button>
        <Link href="/" className="brand-mark">
          <span className="logo">OI</span>
          <span className="brand-copy">
            <strong>Odds Intelligence</strong>
            <span className="tag">Nigerian football</span>
          </span>
        </Link>
        <div className="topbar-crumb">
          {crumb.group} / <b>{crumb.title}</b>
        </div>
        <div className="topbar-actions">
          <div className="theme-switch" role="group" aria-label="Colour theme">
            <button type="button" aria-pressed={theme === "dark"} onClick={() => applyTheme("dark")} title="Dark theme">
              <Icon name="moon" size={14} />
              <span className="label">Dark</span>
            </button>
            <button type="button" aria-pressed={theme === "light"} onClick={() => applyTheme("light")} title="Light theme">
              <Icon name="sun" size={14} />
              <span className="label">Light</span>
            </button>
          </div>
          <Link href="/alerts" className="icon-btn" aria-label="Alerts">
            <Icon name="bell" />
            {!!me?.unread_notifications && <span className="ping" />}
          </Link>
          {me ? (
            <div className="user-chip" title={me.email}>
              <span className="avatar">{initial}</span>
              <span className="user-email">{me.email}</span>
            </div>
          ) : (
            <Link className="btn small" href="/login">
              Sign in
            </Link>
          )}
        </div>
      </header>
      <div className="shell">
        <div className={`nav-backdrop${navOpen ? " open" : ""}`} onClick={() => setNavOpen(false)} />
        <aside id="app-sidebar" className={`sidebar${navOpen ? " open" : ""}`}>
          <div className="nav-groups">
            {NAV.map((g) => (
              <div className="nav-group" key={g.label}>
                <h2>{g.label}</h2>
                {g.items.map((item) => (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={path === item.href ? "active" : ""}
                    aria-current={path === item.href ? "page" : undefined}
                  >
                    <Icon name={item.icon} />
                    {item.label}
                    {item.href === "/alerts" && me?.unread_notifications ? <span className="nav-count">{me.unread_notifications}</span> : null}
                  </Link>
                ))}
              </div>
            ))}
            {me?.is_admin && (
              <div className="nav-group">
                <h2>Admin</h2>
                <Link href="/admin" className={path.startsWith("/admin") ? "active" : ""} aria-current={path.startsWith("/admin") ? "page" : undefined}>
                  <Icon name="shield" />
                  Monitoring
                </Link>
              </div>
            )}
          </div>
          <div className="sidebar-foot">
            <p className="foot-note">You place every bet yourself on the bookmaker&apos;s site. Odds move — always re-check before staking.</p>
            {me ? (
              <button className="btn ghost small" type="button" onClick={logout}>
                Sign out
              </button>
            ) : (
              <Link className="btn small" href="/login">
                Sign in
              </Link>
            )}
          </div>
        </aside>
        <main className={auth ? "main main-auth" : "main"}>{children}</main>
      </div>
    </div>
  );
}
