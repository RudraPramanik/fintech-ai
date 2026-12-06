"use client";

import { FormEvent, useState } from "react";
import { nidSchema } from "@/lib/schemas";

type Props = {
  disabled?: boolean;
  loading?: boolean;
  onSubmit: (value: string) => Promise<void> | void;
};

export function NidInput({ disabled = false, loading = false, onSubmit }: Props) {
  const [value, setValue] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const parsed = nidSchema.safeParse(value);
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? "Invalid NID");
      return;
    }
    setError(null);
    // Submit as string so leading zeros are preserved.
    await onSubmit(String(parsed.data));
    setValue("");
  }

  return (
    <form className="stack-form" onSubmit={handleSubmit} noValidate>
      <label htmlFor="nid-input" className="field-label">
        NID number
      </label>
      <input
        id="nid-input"
        inputMode="numeric"
        className="field-input"
        value={value}
        disabled={disabled || loading}
        onChange={(e) => {
          setValue(e.target.value.replace(/\D/g, ""));
          setError(null);
        }}
        aria-invalid={Boolean(error)}
      />
      {error ? (
        <p className="field-error" role="alert">
          {error}
        </p>
      ) : (
        <p className="field-hint">Treated as a string — leading zeros are kept.</p>
      )}
      <button type="submit" className="btn-primary" disabled={disabled || loading}>
        {loading ? "Checking…" : "Submit NID"}
      </button>
    </form>
  );
}
