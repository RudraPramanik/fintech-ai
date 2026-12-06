"use client";

import { FormEvent, useState } from "react";
import { passportSchema } from "@/lib/schemas";

type Props = {
  disabled?: boolean;
  loading?: boolean;
  onSubmit: (value: string) => Promise<void> | void;
};

export function PassportInput({
  disabled = false,
  loading = false,
  onSubmit,
}: Props) {
  const [value, setValue] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const parsed = passportSchema.safeParse(value);
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? "Invalid passport");
      return;
    }
    setError(null);
    await onSubmit(String(parsed.data));
    setValue("");
  }

  return (
    <form className="stack-form" onSubmit={handleSubmit} noValidate>
      <label htmlFor="passport-input" className="field-label">
        Passport number
      </label>
      <input
        id="passport-input"
        className="field-input"
        value={value}
        disabled={disabled || loading}
        onChange={(e) => {
          setValue(e.target.value.replace(/[^A-Za-z0-9]/g, ""));
          setError(null);
        }}
        aria-invalid={Boolean(error)}
      />
      {error ? (
        <p className="field-error" role="alert">
          {error}
        </p>
      ) : (
        <p className="field-hint">Alphanumeric string — case is preserved for the backend.</p>
      )}
      <button type="submit" className="btn-primary" disabled={disabled || loading}>
        {loading ? "Checking…" : "Submit passport"}
      </button>
    </form>
  );
}
