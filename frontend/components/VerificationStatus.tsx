import type { SessionStatus } from "@/lib/types";

type Props = {
  status: SessionStatus | null;
  demoOtp?: string | null;
  notice?: string | null;
};

/**
 * Compact header progress strip — OTP, challenge counts, overall status.
 * Must not host verification forms.
 */
export function VerificationStatus({ status, demoOtp, notice }: Props) {
  if (!status) {
    return (
      <section
        className="progress-strip"
        aria-labelledby="status-heading"
        data-testid="progress-strip"
      >
        <h2 id="status-heading" className="sr-only">
          Session status
        </h2>
        <p className="progress-idle">Start a recovery session to begin.</p>
      </section>
    );
  }

  const progressLabel = `${status.completed_challenges} / ${status.required_challenges}`;
  const blocked = status.locked_out || status.status === "EXPIRED";
  const otpLabel = status.otp_verified ? "Verified" : "Pending";

  return (
    <section
      className="progress-strip"
      aria-labelledby="status-heading"
      data-testid="progress-strip"
    >
      <h2 id="status-heading" className="sr-only">
        Session status
      </h2>
      <dl className="progress-strip-grid">
        <div>
          <dt>Status</dt>
          <dd data-testid="session-status">{status.status}</dd>
        </div>
        <div>
          <dt>OTP</dt>
          <dd data-testid="otp-progress">{otpLabel}</dd>
        </div>
        <div>
          <dt>Challenges</dt>
          <dd data-testid="challenge-progress">{progressLabel}</dd>
        </div>
        <div>
          <dt>Authorization</dt>
          <dd data-testid="authorization-flag">
            {status.authorization_issued ? "Issued" : "Not issued"}
          </dd>
        </div>
      </dl>
      {demoOtp ? (
        <p className="demo-otp" data-testid="demo-otp">
          Demo OTP: <strong>{demoOtp}</strong>
        </p>
      ) : null}
      {blocked ? (
        <p className="field-error" role="alert" data-testid="blocked-banner">
          {status.locked_out
            ? "Recovery is locked after too many failed answers."
            : "This session has expired. Start a new recovery session."}
        </p>
      ) : null}
      {notice ? (
        <p className="status-notice" role="status" data-testid="status-notice">
          {notice}
        </p>
      ) : null}
    </section>
  );
}
