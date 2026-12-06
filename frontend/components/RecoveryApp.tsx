"use client";

import { useCallback, useMemo, useState } from "react";
import { ApiClientError, api } from "@/lib/api";
import { DEMO_CUSTOMERS, type ChatMessage, type SessionStatus } from "@/lib/types";
import { ChallengeInput } from "./ChallengeInput";
import { ChatWindow } from "./ChatWindow";
import { OtpInput } from "./inputs/OtpInput";
import { PinResetDemo } from "./PinResetDemo";
import { VerificationStatus } from "./VerificationStatus";

type BusyKey = "start" | "otp" | "answer" | "chat" | "status" | "authorize" | null;

function newId() {
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export function RecoveryApp() {
  const [customerId, setCustomerId] = useState<string>(DEMO_CUSTOMERS[0].id);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [status, setStatus] = useState<SessionStatus | null>(null);
  const [demoOtp, setDemoOtp] = useState<string | null>(null);
  const [authToken, setAuthToken] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<BusyKey>(null);
  // Intentionally unused for gating — proves local claims cannot unlock PIN reset.
  const [localClaimAuthorized, setLocalClaimAuthorized] = useState(false);

  const blocked = useMemo(() => {
    if (!status) return false;
    return status.locked_out || status.status === "EXPIRED";
  }, [status]);

  const showOtp =
    Boolean(status) &&
    !status!.otp_verified &&
    !blocked &&
    ["OTP_PENDING", "STARTED"].includes(status!.status);

  const showChallenge =
    Boolean(status?.otp_verified) &&
    !status?.authorization_issued &&
    !blocked &&
    Boolean(status?.current_challenge);

  const applyError = useCallback((err: unknown) => {
    if (err instanceof ApiClientError) {
      setError(err.message);
      if (err.code === "session_expired" || /expir/i.test(err.message)) {
        setStatus((prev) =>
          prev ? { ...prev, status: "EXPIRED" } : prev,
        );
      }
      return;
    }
    setError(err instanceof Error ? err.message : "Something went wrong");
  }, []);

  const refreshStatus = useCallback(
    async (sid: string) => {
      setBusy("status");
      try {
        const next = await api.getStatus(sid);
        setStatus(next);
        setError(null);
        if (next.authorization_issued && !authToken) {
          try {
            setBusy("authorize");
            const auth = await api.authorizeDemo(sid);
            setAuthToken(auth.authorization_token);
          } catch {
            // Auto-issuance may already have set the flag; authorize-demo is optional polish.
          }
        }
        return next;
      } catch (err) {
        applyError(err);
        return null;
      } finally {
        setBusy(null);
      }
    },
    [applyError, authToken],
  );

  async function handleStart() {
    setBusy("start");
    setError(null);
    setNotice(null);
    setAuthToken(null);
    setLocalClaimAuthorized(false);
    setMessages([]);
    try {
      const started = await api.start(customerId);
      setSessionId(started.session_id);
      setDemoOtp(started.demo_otp);
      const next = await api.getStatus(started.session_id);
      setStatus(next);
      setMessages([
        {
          id: newId(),
          role: "system",
          content:
            "Session started. Use the OTP field, then identity forms. Chat is guidance only.",
        },
      ]);
    } catch (err) {
      applyError(err);
    } finally {
      setBusy(null);
    }
  }

  async function handleOtp(otp: string) {
    if (!sessionId || blocked) return;
    setBusy("otp");
    setError(null);
    try {
      const result = await api.verifyOtp(sessionId, otp);
      setNotice(result.message);
      await refreshStatus(sessionId);
    } catch (err) {
      applyError(err);
    } finally {
      setBusy(null);
    }
  }

  async function handleAnswer(answer: string) {
    if (!sessionId || !status?.current_challenge || blocked) return;
    const challengeId = status.current_challenge.challenge_id;
    setBusy("answer");
    setError(null);
    try {
      const result = await api.submitAnswer(sessionId, challengeId, answer);
      setNotice(result.message);
      if (result.authorization_issued) {
        setStatus((prev) =>
          prev
            ? {
                ...prev,
                authorization_issued: true,
                status: result.status,
                current_challenge: result.current_challenge,
              }
            : prev,
        );
        try {
          const auth = await api.authorizeDemo(sessionId);
          setAuthToken(auth.authorization_token);
        } catch {
          // ignore
        }
      }
      await refreshStatus(sessionId);
    } catch (err) {
      applyError(err);
      await refreshStatus(sessionId);
    } finally {
      setBusy(null);
    }
  }

  async function handleChat(message: string) {
    if (!sessionId || blocked) return;
    const priorChallenge = status?.current_challenge?.challenge_id ?? null;
    setMessages((prev) => [
      ...prev,
      { id: newId(), role: "user", content: message },
    ]);
    setBusy("chat");
    setError(null);
    try {
      const result = await api.conversation(sessionId, message);
      setMessages((prev) => [
        ...prev,
        { id: newId(), role: "assistant", content: result.assistant_message },
      ]);
      // Chat may refresh sanitized context display but must not invent challenge changes.
      setStatus(result.session_context);
      if (
        priorChallenge &&
        result.session_context.current_challenge?.challenge_id !== priorChallenge &&
        !result.session_context.authorization_issued
      ) {
        // If somehow drifted, re-fetch authoritative status.
        await refreshStatus(sessionId);
      }
    } catch (err) {
      applyError(err);
    } finally {
      setBusy(null);
    }
  }

  async function handleRetryStatus() {
    if (!sessionId) return;
    await refreshStatus(sessionId);
  }

  return (
    <div className="recovery-shell">
      <header className="hero">
        <p className="brand">Harbor Ledger</p>
        <h1>PIN recovery demo</h1>
        <p className="hero-copy">
          Conversational guidance with backend-controlled OTP and identity checks.
        </p>
      </header>

      <section className="panel start-panel">
        <h2 className="panel-title">Start session</h2>
        <label htmlFor="customer-select" className="field-label">
          Demo customer
        </label>
        <select
          id="customer-select"
          className="field-input"
          value={customerId}
          disabled={busy !== null}
          onChange={(e) => setCustomerId(e.target.value)}
        >
          {DEMO_CUSTOMERS.map((customer) => (
            <option key={customer.id} value={customer.id}>
              {customer.label}
            </option>
          ))}
        </select>
        <div className="action-row">
          <button
            type="button"
            className="btn-primary"
            onClick={handleStart}
            disabled={busy !== null}
          >
            {busy === "start" ? "Starting…" : "Start PIN recovery"}
          </button>
          <button
            type="button"
            className="btn-secondary"
            onClick={handleRetryStatus}
            disabled={!sessionId || busy !== null}
          >
            Refresh status
          </button>
          <button
            type="button"
            className="btn-ghost"
            data-testid="tamper-local-auth"
            onClick={() => setLocalClaimAuthorized(true)}
          >
            Claim authorized locally (ignored)
          </button>
        </div>
        {localClaimAuthorized ? (
          <p className="field-hint" data-testid="local-claim-note">
            Local claim set to true — PIN reset still requires backend authorization.
          </p>
        ) : null}
        {error ? (
          <p className="field-error" role="alert" data-testid="app-error">
            {error}
            {sessionId ? (
              <>
                {" "}
                <button type="button" className="linkish" onClick={handleRetryStatus}>
                  Retry
                </button>
              </>
            ) : null}
          </p>
        ) : null}
      </section>

      <VerificationStatus status={status} demoOtp={demoOtp} notice={notice} />

      <div className="recovery-grid">
        <ChatWindow
          messages={messages}
          disabled={!sessionId || blocked}
          loading={busy === "chat"}
          onSend={handleChat}
        />

        <div className="forms-column">
          {showOtp ? (
            <section className="panel" aria-labelledby="otp-heading">
              <h2 id="otp-heading" className="panel-title">
                OTP verification
              </h2>
              <OtpInput
                disabled={blocked}
                loading={busy === "otp"}
                onSubmit={handleOtp}
              />
            </section>
          ) : null}

          {showChallenge && status?.current_challenge ? (
            <ChallengeInput
              challenge={status.current_challenge}
              disabled={blocked}
              loading={busy === "answer"}
              onSubmit={handleAnswer}
            />
          ) : null}

          <PinResetDemo
            authorizationIssued={Boolean(status?.authorization_issued)}
            authorizationToken={authToken}
          />
        </div>
      </div>
    </div>
  );
}
