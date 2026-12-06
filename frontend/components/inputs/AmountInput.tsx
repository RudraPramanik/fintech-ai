"use client";

import { FormEvent, useState } from "react";
import { amountSchema } from "@/lib/schemas";

type Props = {
  disabled?: boolean;
  loading?: boolean;
  onSubmit: (value: string) => Promise<void> | void;
};

export function AmountInput({ disabled = false, loading = false, onSubmit }: Props) {
  const [value, setValue] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const parsed = amountSchema.safeParse(value);
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? "Invalid amount");
      return;
    }
    setError(null);
    await onSubmit(parsed.data);
    setValue("");
  }

  return (
    <form className="stack-form" onSubmit={handleSubmit} noValidate>
      <label htmlFor="amount-input" className="field-label">
        Last transaction amount
      </label>
      <input
        id="amount-input"
        inputMode="decimal"
        className="field-input"
        value={value}
        disabled={disabled || loading}
        onChange={(e) => {
          const next = e.target.value.replace(/[^\d.]/g, "");
          setValue(next);
          setError(null);
        }}
        aria-invalid={Boolean(error)}
      />
      {error ? (
        <p className="field-error" role="alert">
          {error}
        </p>
      ) : (
        <p className="field-hint">Letters are rejected. Use digits and an optional decimal.</p>
      )}
      <button type="submit" className="btn-primary" disabled={disabled || loading}>
        {loading ? "Checking…" : "Submit amount"}
      </button>
    </form>
  );
}
