"use client";

import { FormEvent, useState } from "react";
import { dobPartsSchema, formatDob } from "@/lib/schemas";

type Props = {
  formatHint?: string | null;
  disabled?: boolean;
  loading?: boolean;
  onSubmit: (value: string) => Promise<void> | void;
};

export function DateOfBirthInput({
  formatHint = "DD/MM/YY",
  disabled = false,
  loading = false,
  onSubmit,
}: Props) {
  const [day, setDay] = useState("");
  const [month, setMonth] = useState("");
  const [year, setYear] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const parsed = dobPartsSchema.safeParse({ day, month, year });
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? "Incomplete date");
      return;
    }
    setError(null);
    await onSubmit(formatDob(day, month, year));
    setDay("");
    setMonth("");
    setYear("");
  }

  return (
    <form className="stack-form" onSubmit={handleSubmit} noValidate>
      <p className="field-label">Date of birth ({formatHint || "DD/MM/YY"})</p>
      <div className="flex gap-2">
        <input
          aria-label="Day"
          inputMode="numeric"
          maxLength={2}
          placeholder="DD"
          className="field-input w-16 text-center"
          value={day}
          disabled={disabled || loading}
          onChange={(e) => {
            setDay(e.target.value.replace(/\D/g, "").slice(0, 2));
            setError(null);
          }}
        />
        <span className="self-center text-[var(--ink-muted)]">/</span>
        <input
          aria-label="Month"
          inputMode="numeric"
          maxLength={2}
          placeholder="MM"
          className="field-input w-16 text-center"
          value={month}
          disabled={disabled || loading}
          onChange={(e) => {
            setMonth(e.target.value.replace(/\D/g, "").slice(0, 2));
            setError(null);
          }}
        />
        <span className="self-center text-[var(--ink-muted)]">/</span>
        <input
          aria-label="Year"
          inputMode="numeric"
          maxLength={2}
          placeholder="YY"
          className="field-input w-16 text-center"
          value={year}
          disabled={disabled || loading}
          onChange={(e) => {
            setYear(e.target.value.replace(/\D/g, "").slice(0, 2));
            setError(null);
          }}
        />
      </div>
      {error ? (
        <p className="field-error" role="alert">
          {error}
        </p>
      ) : (
        <p className="field-hint">Partial dates are incomplete — enter all three parts.</p>
      )}
      <button type="submit" className="btn-primary" disabled={disabled || loading}>
        {loading ? "Checking…" : "Submit date"}
      </button>
    </form>
  );
}
