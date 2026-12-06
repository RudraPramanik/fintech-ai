"use client";

import { FormEvent, useState } from "react";
import { otpSchema } from "@/lib/schemas";

type Props = {
  length?: number;
  disabled?: boolean;
  loading?: boolean;
  onSubmit: (otp: string) => Promise<void> | void;
};

export function OtpInput({
  length = 6,
  disabled = false,
  loading = false,
  onSubmit,
}: Props) {
  const [value, setValue] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const parsed = otpSchema(length).safeParse(value);
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? "Invalid OTP");
      return;
    }
    setError(null);
    await onSubmit(parsed.data);
    setValue("");
  }

  return (
    <form className="stack-form" onSubmit={handleSubmit} noValidate>
      <label htmlFor="otp-input" className="field-label">
        One-time password
      </label>
      <input
        id="otp-input"
        name="otp"
        inputMode="numeric"
        autoComplete="one-time-code"
        maxLength={length}
        value={value}
        disabled={disabled || loading}
        onChange={(e) => {
          const next = e.target.value.replace(/\D/g, "").slice(0, length);
          setValue(next);
          setError(null);
        }}
        className="field-input tracking-[0.35em]"
        placeholder={"•".repeat(length)}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? "otp-error" : undefined}
      />
      {error ? (
        <p id="otp-error" className="field-error" role="alert">
          {error}
        </p>
      ) : (
        <p className="field-hint">Enter the {length}-digit OTP from the demo start response.</p>
      )}
      <button type="submit" className="btn-primary" disabled={disabled || loading}>
        {loading ? "Verifying…" : "Verify OTP"}
      </button>
    </form>
  );
}
