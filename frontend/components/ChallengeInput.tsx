"use client";

import type { ChallengeDescriptor } from "@/lib/types";
import { AmountInput } from "./inputs/AmountInput";
import { DateOfBirthInput } from "./inputs/DateOfBirthInput";
import { NameInput } from "./inputs/NameInput";
import { NidInput } from "./inputs/NidInput";
import { PassportInput } from "./inputs/PassportInput";

type Props = {
  challenge: ChallengeDescriptor;
  disabled?: boolean;
  loading?: boolean;
  onSubmit: (answer: string) => Promise<void> | void;
  /** When true, render as an in-timeline chat card instead of a standalone panel. */
  embedded?: boolean;
};

export function ChallengeInput({
  challenge,
  disabled = false,
  loading = false,
  onSubmit,
  embedded = false,
}: Props) {
  const body = (
    <>
      <p className={embedded ? "chat-card-question" : "panel-copy"}>
        {challenge.question}
      </p>
      <p className="field-hint" data-testid="active-challenge-type">
        Active type: {challenge.challenge_type}
      </p>
      {renderInput(challenge, disabled, loading, onSubmit)}
    </>
  );

  if (embedded) {
    return (
      <div
        className="chat-card"
        data-testid="identity-challenge-card"
        data-challenge-id={challenge.challenge_id}
        aria-label="Identity challenge"
      >
        <span className="chat-role">Identity check</span>
        {body}
      </div>
    );
  }

  return (
    <section className="panel" aria-labelledby="challenge-heading">
      <h2 id="challenge-heading" className="panel-title">
        Identity challenge
      </h2>
      {body}
    </section>
  );
}

function renderInput(
  challenge: ChallengeDescriptor,
  disabled: boolean,
  loading: boolean,
  onSubmit: (answer: string) => Promise<void> | void,
) {
  switch (challenge.challenge_type) {
    case "date_of_birth":
      return (
        <DateOfBirthInput
          formatHint={challenge.format}
          disabled={disabled}
          loading={loading}
          onSubmit={onSubmit}
        />
      );
    case "registered_name":
      return (
        <NameInput disabled={disabled} loading={loading} onSubmit={onSubmit} />
      );
    case "last_transaction_amount":
      return (
        <AmountInput disabled={disabled} loading={loading} onSubmit={onSubmit} />
      );
    case "nid_number":
      return (
        <NidInput disabled={disabled} loading={loading} onSubmit={onSubmit} />
      );
    case "passport_number":
      return (
        <PassportInput disabled={disabled} loading={loading} onSubmit={onSubmit} />
      );
    default:
      return (
        <p className="field-error" role="alert">
          Unsupported challenge type from backend: {challenge.challenge_type}
        </p>
      );
  }
}
