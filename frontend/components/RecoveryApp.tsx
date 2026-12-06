"use client";

import { useCallback, useMemo, useState } from "react";
import { ApiClientError, api } from "@/lib/api";
import {
  DEMO_CUSTOMERS,
  type ChallengeDescriptor,
  type ConversationMessage,
  type SessionStatus,
  type VerificationOutcome,
} from "@/lib/types";
import type { AnswerControl } from "./AdaptiveComposer";
import { ChatWindow } from "./ChatWindow";
import { PinResetDemo } from "./PinResetDemo";
import { VerificationStatus } from "./VerificationStatus";

type BusyKey = "start" | "otp" | "answer" | "chat" | "status" | "authorize" | null;

function newId() {
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function outcomeFromAnswer(outcome: string): VerificationOutcome {
  const normalized = outcome.toLowerCase();
  // Backend API vocabulary is correct | incorrect | incomplete.
  // Keep success/passed as defensive aliases for older mocks/clients.
  if (
    normalized === "correct" ||
    normalized.includes("success") ||
    normalized === "passed"
  ) {
    return "success";
  }
  if (normalized.includes("incomplete") || normalized.includes("clarif")) {
    return "incomplete";
  }
  if (normalized.includes("fail") || normalized.includes("incorrect")) {
    return "failure";
  }
  return "info";
}

function maskOtp(otp: string) {
  if (otp.length <= 2) return "•".repeat(otp.length);
  return `${"•".repeat(Math.max(0, otp.length - 2))}${otp.slice(-2)}`;
}

export function RecoveryApp() {
  const [customerId, setCustomerId] = useState<string>(DEMO_CUSTOMERS[0].id);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [status, setStatus] = useState<SessionStatus | null>(null);
  const [demoOtp, setDemoOtp] = useState<string | null>(null);
  const [authToken, setAuthToken] = useState<string | null>(null);
  const [messages, setMessages] = useState<ConversationMessage[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<BusyKey>(null);
  const [otpSubmitOpen, setOtpSubmitOpen] = useState(false);
  const [activeChallengeId, setActiveChallengeId] = useState<string | null>(null);
  // Intentionally unused for gating — proves local claims cannot unlock PIN reset.
  const [localClaimAuthorized, setLocalClaimAuthorized] = useState(false);

  const blocked = useMemo(() => {
    if (!status) return false;
    return status.locked_out || status.status === "EXPIRED";
  }, [status]);

  const answerControl: AnswerControl = useMemo(() => {
    if (!status || status.authorization_issued) return null;
    if (!status.otp_verified) return { kind: "otp" };
    if (status.current_challenge) {
      return { kind: "challenge", challenge: status.current_challenge };
    }
    return null;
  }, [status]);

  const answerDisabled = useMemo(() => {
    if (!answerControl) return true;
    if (blocked) return true;
    if (busy === "otp" || busy === "answer") return true;
    if (answerControl.kind === "otp") return !otpSubmitOpen;
    return (
      !activeChallengeId ||
      activeChallengeId !== answerControl.challenge.challenge_id
    );
  }, [answerControl, blocked, busy, otpSubmitOpen, activeChallengeId]);

  const applyError = useCallback((err: unknown) => {
    if (err instanceof ApiClientError) {
      setError(err.message);
      if (err.code === "session_expired" || /expir/i.test(err.message)) {
        setStatus((prev) =>
          prev ? { ...prev, status: "EXPIRED" } : prev,
        );
        setOtpSubmitOpen(false);
        setActiveChallengeId(null);
        setMessages((prev) =>
          prev.concat({
            id: newId(),
            type: "system_status",
            content: "This recovery session has expired.",
          }),
        );
      }
      return;
    }
    setError(err instanceof Error ? err.message : "Something went wrong");
  }, []);

  const appendIdentityPrompt = useCallback(
    (challenge: ChallengeDescriptor) => {
      setActiveChallengeId(challenge.challenge_id);
      setMessages((prev) => {
        const already = prev.some(
          (m) =>
            m.type === "assistant" &&
            m.content === challenge.question,
        );
        if (already) return prev;
        return [
          ...prev,
          {
            id: newId(),
            type: "assistant",
            content: challenge.question,
          },
        ];
      });
    },
    [],
  );

  const maybeIssueAuthorization = useCallback(
    async (sid: string, next: SessionStatus) => {
      if (!next.authorization_issued) return;
      setOtpSubmitOpen(false);
      setActiveChallengeId(null);
      setMessages((prev) => {
        const hasAuth = prev.some((m) => m.type === "authorization_result");
        if (hasAuth) return prev;
        return [
          ...prev,
          {
            id: newId(),
            type: "authorization_result",
            content:
              "Backend authorization issued. You may continue to the simulated PIN reset.",
            issued: true,
          },
        ];
      });
      if (authToken) return;
      try {
        setBusy("authorize");
        const auth = await api.authorizeDemo(sid);
        setAuthToken(auth.authorization_token);
      } catch {
        // Auto-issuance may already have set the flag; authorize-demo is optional polish.
      }
    },
    [authToken],
  );

  const syncChallengeFromStatus = useCallback(
    (next: SessionStatus) => {
      if (
        next.otp_verified &&
        next.current_challenge &&
        !next.authorization_issued &&
        !next.locked_out &&
        next.status !== "EXPIRED"
      ) {
        appendIdentityPrompt(next.current_challenge);
      } else if (!next.current_challenge || next.authorization_issued) {
        setActiveChallengeId(null);
      }
    },
    [appendIdentityPrompt],
  );

  const refreshStatus = useCallback(
    async (sid: string) => {
      setBusy("status");
      try {
        const next = await api.getStatus(sid);
        setStatus(next);
        setError(null);
        if (next.locked_out || next.status === "EXPIRED") {
          setOtpSubmitOpen(false);
          setActiveChallengeId(null);
        }
        await maybeIssueAuthorization(sid, next);
        return next;
      } catch (err) {
        applyError(err);
        return null;
      } finally {
        setBusy(null);
      }
    },
    [applyError, maybeIssueAuthorization],
  );

  async function handleStart() {
    setBusy("start");
    setError(null);
    setNotice(null);
    setAuthToken(null);
    setLocalClaimAuthorized(false);
    setMessages([]);
    setOtpSubmitOpen(false);
    setActiveChallengeId(null);
    try {
      const started = await api.start(customerId);
      setSessionId(started.session_id);
      setDemoOtp(started.demo_otp);
      const next = await api.getStatus(started.session_id);
      setStatus(next);

      const initial: ConversationMessage[] = [
        {
          id: newId(),
          type: "system_status",
          content:
            "Recovery session started. Reply to security prompts in this chat, or ask the assistant for help.",
        },
      ];

      if (!next.otp_verified && !next.locked_out && next.status !== "EXPIRED") {
        setOtpSubmitOpen(true);
        initial.push({
          id: newId(),
          type: "assistant",
          content:
            "Please enter the one-time password we sent you in this chat.",
        });
        setMessages(initial);
      } else if (next.current_challenge && next.otp_verified) {
        setMessages(initial);
        appendIdentityPrompt(next.current_challenge);
      } else {
        setMessages(initial);
      }

      await maybeIssueAuthorization(started.session_id, next);
    } catch (err) {
      applyError(err);
    } finally {
      setBusy(null);
    }
  }

  async function handleOtp(otp: string) {
    if (!sessionId || blocked || busy === "otp") return;
    if (!otpSubmitOpen || status?.otp_verified) return;

    setBusy("otp");
    setError(null);
    setOtpSubmitOpen(false);
    setMessages((prev) => [
      ...prev,
      { id: newId(), type: "user", content: maskOtp(otp) },
    ]);

    try {
      const result = await api.verifyOtp(sessionId, otp);
      setNotice(result.message);
      setMessages((prev) => [
        ...prev,
        {
          id: newId(),
          type: "verification_result",
          content: result.message,
          outcome: result.otp_verified ? "success" : "failure",
        },
      ]);

      if (!result.otp_verified) {
        setOtpSubmitOpen(true);
      }

      const next = await api.getStatus(sessionId);
      setStatus(next);
      if (result.otp_verified && next) {
        syncChallengeFromStatus(next);
        await maybeIssueAuthorization(sessionId, next);
      }
    } catch (err) {
      setOtpSubmitOpen(true);
      applyError(err);
    } finally {
      setBusy(null);
    }
  }

  async function handleAnswer(challengeId: string, answer: string) {
    if (!sessionId || blocked) return;
    if (busy === "answer") return;
    if (activeChallengeId !== challengeId) return;
    if (status?.current_challenge?.challenge_id !== challengeId) return;

    setBusy("answer");
    setError(null);
    setActiveChallengeId(null);
    setMessages((prev) => [
      ...prev,
      { id: newId(), type: "user", content: answer },
    ]);

    try {
      const result = await api.submitAnswer(sessionId, challengeId, answer);
      setNotice(result.message);
      const outcome = outcomeFromAnswer(result.outcome);
      const succeeded = outcome === "success";

      setMessages((prev) => [
        ...prev,
        {
          id: newId(),
          type: "verification_result",
          content: result.message,
          outcome,
        },
      ]);

      if (!succeeded) {
        setActiveChallengeId(challengeId);
      }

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
        setActiveChallengeId(null);
        setMessages((prev) => {
          if (prev.some((m) => m.type === "authorization_result")) return prev;
          return [
            ...prev,
            {
              id: newId(),
              type: "authorization_result",
              content:
                "Backend authorization issued. You may continue to the simulated PIN reset.",
              issued: true,
            },
          ];
        });
        try {
          const auth = await api.authorizeDemo(sessionId);
          setAuthToken(auth.authorization_token);
        } catch {
          // ignore
        }
      }

      const next = await api.getStatus(sessionId);
      if (next) {
        setStatus(next);
        if (next.locked_out || next.status === "EXPIRED") {
          setActiveChallengeId(null);
          setOtpSubmitOpen(false);
        } else if (succeeded) {
          syncChallengeFromStatus(next);
        }
        await maybeIssueAuthorization(sessionId, next);
      }
    } catch (err) {
      setActiveChallengeId(challengeId);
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
      { id: newId(), type: "user", content: message },
    ]);
    setBusy("chat");
    setError(null);
    try {
      const result = await api.conversation(sessionId, message);
      setMessages((prev) => [
        ...prev,
        {
          id: newId(),
          type: "assistant",
          content: result.assistant_message,
        },
      ]);
      // Chat may refresh sanitized context for the header but must not invent challenges.
      setStatus(result.session_context);
      if (
        priorChallenge &&
        result.session_context.current_challenge?.challenge_id !==
          priorChallenge &&
        !result.session_context.authorization_issued
      ) {
        await refreshStatus(sessionId);
      }
      // Never advance verification from chat alone.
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
          One recovery assistant chat — security prompts, your replies, and
          backend-controlled verification.
        </p>
      </header>

      <VerificationStatus status={status} demoOtp={demoOtp} notice={notice} />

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
            Local claim set to true — PIN reset still requires backend
            authorization.
          </p>
        ) : null}
        {error ? (
          <p className="field-error" role="alert" data-testid="app-error">
            {error}
            {sessionId ? (
              <>
                {" "}
                <button
                  type="button"
                  className="linkish"
                  onClick={handleRetryStatus}
                >
                  Retry
                </button>
              </>
            ) : null}
          </p>
        ) : null}
      </section>

      <ChatWindow
        messages={messages}
        disabled={!sessionId || blocked}
        askLoading={busy === "chat"}
        answerLoading={busy === "otp" || busy === "answer"}
        answerControl={answerControl}
        answerDisabled={answerDisabled}
        onAsk={handleChat}
        onOtpAnswer={handleOtp}
        onChallengeAnswer={handleAnswer}
      />

      <PinResetDemo
        authorizationIssued={Boolean(status?.authorization_issued)}
        authorizationToken={authToken}
      />
    </div>
  );
}
