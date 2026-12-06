"use client";

import { FormEvent, useState } from "react";
import { nameSchema } from "@/lib/schemas";

type Props = {
  disabled?: boolean;
  loading?: boolean;
  onSubmit: (value: string) => Promise<void> | void;
};

export function NameInput({ disabled = false, loading = false, onSubmit }: Props) {
  const [value, setValue] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const parsed = nameSchema.safeParse(value);
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? "Invalid name");
      return;
    }
    setError(null);
    await onSubmit(parsed.data);
    setValue("");
  }

  return (
    <form className="stack-form" onSubmit={handleSubmit} noValidate>
      <label htmlFor="name-input" className="field-label">
        Registered full name
      </label>
      <input
        id="name-input"
        className="field-input"
        value={value}
        disabled={disabled || loading}
        onChange={(e) => {
          setValue(e.target.value);
          setError(null);
        }}
        aria-invalid={Boolean(error)}
      />
      {error ? (
        <p className="field-error" role="alert">
          {error}
        </p>
      ) : null}
      <button type="submit" className="btn-primary" disabled={disabled || loading}>
        {loading ? "Checking…" : "Submit name"}
      </button>
    </form>
  );
}
