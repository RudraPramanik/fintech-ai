"use client";

type Props = {
  authorizationIssued: boolean;
  authorizationToken?: string | null;
};

/**
 * Simulated PIN reset screen. Visibility MUST be driven by backend
 * authorization_issued — never by local "verified" claims.
 */
export function PinResetDemo({
  authorizationIssued,
  authorizationToken = null,
}: Props) {
  if (!authorizationIssued) {
    return (
      <section
        className="panel panel-muted"
        aria-labelledby="pin-reset-heading"
        data-testid="pin-reset-hidden"
      >
        <h2 id="pin-reset-heading" className="panel-title">
          PIN reset
        </h2>
        <p className="panel-copy">
          The simulated PIN reset screen appears only after the backend issues
          authorization. Local UI claims cannot unlock it.
        </p>
      </section>
    );
  }

  return (
    <section
      className="panel panel-success"
      aria-labelledby="pin-reset-heading"
      data-testid="pin-reset-authorized"
    >
      <h2 id="pin-reset-heading" className="panel-title">
        Simulated PIN reset
      </h2>
      <p className="panel-copy">
        Backend authorization confirmed. This demo does not collect or log a real
        banking PIN — the controls below are non-functional placeholders.
      </p>
      {authorizationToken ? (
        <p className="field-hint" data-testid="auth-token-hint">
          Demo token received (truncated for display).
        </p>
      ) : null}
      <div className="pin-demo-placeholders" aria-hidden="true">
        <div className="field-input opacity-60">••••</div>
        <div className="field-input opacity-60">••••</div>
        <button type="button" className="btn-primary" disabled>
          Set new PIN (demo only)
        </button>
      </div>
    </section>
  );
}
