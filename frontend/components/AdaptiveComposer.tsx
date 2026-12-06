"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import {
  amountSchema,
  dobPartsSchema,
  formatDob,
  nameSchema,
  nidSchema,
  otpSchema,
  passportSchema,
} from "@/lib/schemas";
import type { ChallengeDescriptor } from "@/lib/types";

export type AnswerControl =
  | { kind: "otp"; length?: number }
  | { kind: "challenge"; challenge: ChallengeDescriptor }
  | null;

type Props = {
  disabled?: boolean;
  askLoading?: boolean;
  answerLoading?: boolean;
  answerControl: AnswerControl;
  answerDisabled?: boolean;
  onAsk: (message: string) => Promise<void> | void;
  onOtpAnswer: (otp: string) => Promise<void> | void;
  onChallengeAnswer: (
    challengeId: string,
    answer: string,
  ) => Promise<void> | void;
};

const OTP_LENGTH = 6;

function tryParseDob(text: string): string | null {
  const trimmed = text.trim();
  const match = trimmed.match(/^(\d{2})\/(\d{2})\/(\d{2})$/);
  if (!match) return null;
  const parsed = dobPartsSchema.safeParse({
    day: match[1],
    month: match[2],
    year: match[3],
  });
  if (!parsed.success) return null;
  return formatDob(match[1], match[2], match[3]);
}

function looksLikeIncompleteDob(text: string): boolean {
  const trimmed = text.trim();
  if (!trimmed) return false;
  if (/^\d{1,2}(\/\d{0,2})?(\/\d{0,2})?$/.test(trimmed) && trimmed.includes("/")) {
    return tryParseDob(trimmed) === null;
  }
  return false;
}

export function AdaptiveComposer({
  disabled = false,
  askLoading = false,
  answerLoading = false,
  answerControl,
  answerDisabled = false,
  onAsk,
  onOtpAnswer,
  onChallengeAnswer,
}: Props) {
  const [draft, setDraft] = useState("");
  const [error, setError] = useState<string | null>(null);

  const stepKey =
    answerControl?.kind === "challenge"
      ? answerControl.challenge.challenge_id
      : answerControl?.kind ?? "none";

  useEffect(() => {
    setDraft("");
    setError(null);
  }, [stepKey]);

  const loading = askLoading || answerLoading;
  const locked = disabled || loading;

  const placeholder = useMemo(() => {
    if (!answerControl || answerDisabled) {
      return "Message the recovery assistant…";
    }
    if (answerControl.kind === "otp") {
      const length = answerControl.length ?? OTP_LENGTH;
      return `Enter the ${length}-digit OTP, or ask a question…`;
    }
    switch (answerControl.challenge.challenge_type) {
      case "date_of_birth":
        return "Enter DOB as DD/MM/YY, or ask a question…";
      case "registered_name":
        return "Enter your registered name, or ask a question…";
      case "last_transaction_amount":
        return "Enter the amount, or ask a question…";
      case "nid_number":
        return "Enter your NID, or ask a question…";
      case "passport_number":
        return "Enter your passport number, or ask a question…";
      default:
        return "Type your reply…";
    }
  }, [answerControl, answerDisabled]);

  function applyInputFilter(raw: string): string {
    // Keep the composer free-text so help questions still work; Zod decides
    // verification vs conversation on send.
    return raw;
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (locked) return;
    const text = draft.trim();
    if (!text) {
      setError("Enter a message");
      return;
    }

    // No pending verification step, or verification currently closed → conversation only.
    if (!answerControl || answerDisabled) {
      setDraft("");
      setError(null);
      await onAsk(text);
      return;
    }

    if (answerControl.kind === "otp") {
      const length = answerControl.length ?? OTP_LENGTH;
      if (/^\d+$/.test(text)) {
        const parsed = otpSchema(length).safeParse(text);
        if (!parsed.success) {
          setError(parsed.error.issues[0]?.message ?? `Enter the ${length}-digit OTP`);
          return;
        }
        setDraft("");
        setError(null);
        await onOtpAnswer(parsed.data);
        return;
      }
      setDraft("");
      setError(null);
      await onAsk(text);
      return;
    }

    const { challenge } = answerControl;
    let verifiedAnswer: string | null = null;

    switch (challenge.challenge_type) {
      case "date_of_birth": {
        const dob = tryParseDob(text);
        if (dob) {
          verifiedAnswer = dob;
        } else if (looksLikeIncompleteDob(text)) {
          setError("Enter a complete date as DD/MM/YY");
          return;
        }
        break;
      }
      case "registered_name": {
        const parsed = nameSchema.safeParse(text);
        if (parsed.success) verifiedAnswer = parsed.data;
        break;
      }
      case "last_transaction_amount": {
        const parsed = amountSchema.safeParse(text);
        if (parsed.success) verifiedAnswer = parsed.data;
        break;
      }
      case "nid_number": {
        const parsed = nidSchema.safeParse(text);
        if (parsed.success) verifiedAnswer = parsed.data;
        break;
      }
      case "passport_number": {
        const parsed = passportSchema.safeParse(text);
        if (parsed.success) verifiedAnswer = parsed.data;
        break;
      }
      default:
        break;
    }

    setDraft("");
    setError(null);
    if (verifiedAnswer !== null) {
      await onChallengeAnswer(challenge.challenge_id, verifiedAnswer);
    } else {
      await onAsk(text);
    }
  }

  return (
    <div
      className="adaptive-composer"
      data-testid="adaptive-composer"
      data-answer-kind={answerControl?.kind ?? "none"}
    >
      <form className="chat-composer" onSubmit={handleSubmit} noValidate>
        <label htmlFor="chat-input" className="sr-only">
          Message
        </label>
        <input
          id="chat-input"
          className="field-input"
          value={draft}
          disabled={locked}
          placeholder={placeholder}
          aria-invalid={Boolean(error)}
          data-testid="recovery-chat-input"
          onChange={(e) => {
            setDraft(applyInputFilter(e.target.value));
            setError(null);
          }}
        />
        <button
          type="submit"
          className="btn-secondary"
          disabled={locked || !draft.trim()}
        >
          {loading ? "Sending…" : "Send"}
        </button>
      </form>
      {error ? (
        <p className="field-error" role="alert">
          {error}
        </p>
      ) : answerControl?.kind === "challenge" && !answerDisabled ? (
        <p className="field-hint" data-testid="active-challenge-type">
          Active type: {answerControl.challenge.challenge_type}
        </p>
      ) : null}
    </div>
  );
}
