import type { ReactNode } from "react";
import Link from "next/link";
import { Icon } from "./icons";

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="page-head">
      <div>
        <h1>{title}</h1>
        {description && <p>{description}</p>}
      </div>
      {actions}
    </div>
  );
}

export function StatCard({
  value,
  label,
  hint,
  icon,
  tone,
}: {
  value: ReactNode;
  label: string;
  hint?: string;
  icon?: string;
  tone?: "sure" | "value" | "middle" | "live";
}) {
  return (
    <div className={`card stat${tone ? ` tone-${tone}` : ""}`}>
      <div className="stat-top">
        <div className="n">{value}</div>
        {icon && (
          <span className="stat-icon" aria-hidden="true">
            <Icon name={icon} size={17} />
          </span>
        )}
      </div>
      <div className="l">{label}</div>
      {hint && <div className="hint">{hint}</div>}
    </div>
  );
}

export function EmptyState({ title, body, action }: { title: string; body: string; action?: ReactNode }) {
  return (
    <div className="empty">
      <h4>{title}</h4>
      <p>{body}</p>
      {action}
    </div>
  );
}

export function SignInPrompt({ title, body }: { title: string; body: string }) {
  return (
    <EmptyState
      title={title}
      body={body}
      action={
        <Link className="btn" href="/login">
          Sign in
        </Link>
      }
    />
  );
}

export function SkeletonBlock({ rows = 4 }: { rows?: number }) {
  return (
    <div className="card" style={{ display: "grid", gap: 10 }}>
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="skeleton" style={{ height: 12, width: `${88 - i * 8}%` }} />
      ))}
    </div>
  );
}

export function Notice({ children }: { children: ReactNode }) {
  return (
    <div className="notice">
      <Icon name="warn" size={16} />
      <div>{children}</div>
    </div>
  );
}

export function Flash({ children, tone = "ok" }: { children: ReactNode; tone?: "ok" | "err" }) {
  if (!children) return null;
  return <div className={`flash ${tone}`}>{children}</div>;
}

export function Segmented({
  value,
  onChange,
  options,
}: {
  value: string;
  onChange: (v: string) => void;
  options: { value: string; label: string }[];
}) {
  return (
    <div className="tabs" role="tablist">
      {options.map((o) => (
        <button
          key={o.value}
          role="tab"
          aria-selected={value === o.value}
          className={value === o.value ? "active" : ""}
          onClick={() => onChange(o.value)}
          type="button"
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function Toggle({
  checked,
  onChange,
  label,
}: {
  checked: boolean;
  onChange: (v: boolean) => void;
  label: string;
}) {
  return (
    <div className="pref-row">
      <span>{label}</span>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        aria-label={label}
        className={`switch${checked ? " on" : ""}`}
        onClick={() => onChange(!checked)}
      >
        <span className="knob" />
      </button>
    </div>
  );
}

export function TextLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <Link href={href} className="match-title">
      {children}
    </Link>
  );
}
