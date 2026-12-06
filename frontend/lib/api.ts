import type {
  AnswerResponse,
  ApiErrorBody,
  AuthorizeDemoResponse,
  ChallengeDescriptor,
  ConversationResponse,
  OtpVerifyResponse,
  SessionStatus,
  StartRecoveryResponse,
} from "./types";

const DEFAULT_BASE = "http://127.0.0.1:8000";

export class ApiClientError extends Error {
  status: number;
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
  }
}

export function getApiBaseUrl(): string {
  return (
    process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || DEFAULT_BASE
  );
}

async function request<T>(
  path: string,
  init?: RequestInit & { timeoutMs?: number },
): Promise<T> {
  const { timeoutMs = 20000, ...rest } = init ?? {};
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(`${getApiBaseUrl()}${path}`, {
      ...rest,
      headers: {
        "Content-Type": "application/json",
        ...(rest.headers ?? {}),
      },
      signal: controller.signal,
    });
    if (!response.ok) {
      let message = `Request failed (${response.status})`;
      let code: string | undefined;
      try {
        const body = (await response.json()) as ApiErrorBody;
        if (typeof body.detail === "string") {
          message = body.detail;
        } else if (body.detail && typeof body.detail === "object") {
          message = body.detail.message || message;
          code = body.detail.code;
        }
      } catch {
        // keep default message
      }
      throw new ApiClientError(message, response.status, code);
    }
    if (response.status === 204) {
      return undefined as T;
    }
    return (await response.json()) as T;
  } catch (err) {
    if (err instanceof ApiClientError) throw err;
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiClientError("Request timed out. Please retry.", 408, "timeout");
    }
    throw new ApiClientError(
      err instanceof Error ? err.message : "Network request failed",
      0,
      "network",
    );
  } finally {
    clearTimeout(timer);
  }
}

export const api = {
  start(customerId: string): Promise<StartRecoveryResponse> {
    return request("/api/pin-recovery/start", {
      method: "POST",
      body: JSON.stringify({ customer_id: customerId }),
    });
  },

  verifyOtp(sessionId: string, otp: string): Promise<OtpVerifyResponse> {
    return request(`/api/pin-recovery/${sessionId}/otp/verify`, {
      method: "POST",
      body: JSON.stringify({ otp }),
    });
  },

  getChallenge(sessionId: string): Promise<ChallengeDescriptor> {
    return request(`/api/pin-recovery/${sessionId}/challenge`);
  },

  submitAnswer(
    sessionId: string,
    challengeId: string,
    answer: string,
  ): Promise<AnswerResponse> {
    return request(`/api/pin-recovery/${sessionId}/answer`, {
      method: "POST",
      body: JSON.stringify({ challenge_id: challengeId, answer }),
    });
  },

  getStatus(sessionId: string): Promise<SessionStatus> {
    return request(`/api/pin-recovery/${sessionId}/status`);
  },

  authorizeDemo(sessionId: string): Promise<AuthorizeDemoResponse> {
    return request(`/api/pin-recovery/${sessionId}/authorize-demo`, {
      method: "POST",
      body: JSON.stringify({}),
    });
  },

  conversation(sessionId: string, message: string): Promise<ConversationResponse> {
    return request(`/api/pin-recovery/${sessionId}/conversation`, {
      method: "POST",
      body: JSON.stringify({ message }),
    });
  },
};
