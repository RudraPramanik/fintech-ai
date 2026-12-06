import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { PinResetDemo } from "@/components/PinResetDemo";
import { RecoveryApp } from "@/components/RecoveryApp";

vi.mock("@/lib/api", () => {
  return {
    ApiClientError: class ApiClientError extends Error {
      status: number;
      code?: string;
      constructor(message: string, status: number, code?: string) {
        super(message);
        this.status = status;
        this.code = code;
      }
    },
    api: {
      start: vi.fn(),
      verifyOtp: vi.fn(),
      getChallenge: vi.fn(),
      submitAnswer: vi.fn(),
      getStatus: vi.fn(),
      authorizeDemo: vi.fn(),
      conversation: vi.fn(),
    },
  };
});

import { api, ApiClientError } from "@/lib/api";

const baseStatus = {
  session_id: "sess-1",
  purpose: "PIN_RESET",
  status: "IDENTITY_PENDING",
  expires_at: "2099-01-01T00:00:00Z",
  otp_verified: true,
  required_challenges: 3,
  completed_challenges: 1,
  locked_out: false,
  authorization_issued: false,
  current_challenge: {
    challenge_id: "c1",
    challenge_type: "registered_name",
    question: "What is your registered full name?",
    input_type: "text",
    format: null,
  },
};

describe("PIN reset authorization gate", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("hides authorized PIN reset without backend authorization", () => {
    render(<PinResetDemo authorizationIssued={false} />);
    expect(screen.getByTestId("pin-reset-hidden")).toBeInTheDocument();
    expect(screen.queryByTestId("pin-reset-authorized")).not.toBeInTheDocument();
  });

  it("shows authorized PIN reset only when backend flag is true", () => {
    render(
      <PinResetDemo authorizationIssued authorizationToken="demo-token" />,
    );
    expect(screen.getByTestId("pin-reset-authorized")).toBeInTheDocument();
  });

  it("ignores local authorization claim and expired sessions", async () => {
    const user = userEvent.setup();
    vi.mocked(api.start).mockResolvedValue({
      session_id: "sess-1",
      purpose: "PIN_RESET",
      status: "OTP_PENDING",
      expires_at: "2099-01-01T00:00:00Z",
      demo_otp: "123456",
    });
    vi.mocked(api.getStatus).mockResolvedValue({
      ...baseStatus,
      status: "OTP_PENDING",
      otp_verified: false,
      completed_challenges: 0,
      current_challenge: null,
    });

    const view = render(<RecoveryApp />);
    await user.click(view.getByRole("button", { name: /start pin recovery/i }));
    await waitFor(() => {
      expect(view.getByTestId("pin-reset-hidden")).toBeInTheDocument();
    });

    await user.click(view.getByTestId("tamper-local-auth"));
    expect(view.getByTestId("local-claim-note")).toBeInTheDocument();
    expect(view.getByTestId("pin-reset-hidden")).toBeInTheDocument();
    expect(view.queryByTestId("pin-reset-authorized")).not.toBeInTheDocument();
  });

  it("surfaces expired session handling from API errors", async () => {
    const user = userEvent.setup();
    vi.mocked(api.start).mockResolvedValue({
      session_id: "sess-1",
      purpose: "PIN_RESET",
      status: "OTP_PENDING",
      expires_at: "2099-01-01T00:00:00Z",
      demo_otp: "123456",
    });
    vi.mocked(api.getStatus)
      .mockResolvedValueOnce({
        ...baseStatus,
        status: "OTP_PENDING",
        otp_verified: false,
        completed_challenges: 0,
        current_challenge: null,
      })
      .mockRejectedValueOnce(
        new ApiClientError("Session expired", 410, "session_expired"),
      );

    const view = render(<RecoveryApp />);
    await user.click(view.getByRole("button", { name: /start pin recovery/i }));
    await waitFor(() => expect(view.getByTestId("demo-otp")).toBeInTheDocument());
    await user.click(view.getByRole("button", { name: /refresh status/i }));
    await waitFor(() => {
      expect(view.getByTestId("app-error")).toHaveTextContent(/expired/i);
    });
  });

  it("irrelevant chat does not change active challenge type", async () => {
    const user = userEvent.setup();
    const dobStatus = {
      ...baseStatus,
      current_challenge: {
        challenge_id: "c2",
        challenge_type: "date_of_birth",
        question: "What is your date of birth?",
        input_type: "date",
        format: "DD/MM/YY",
      },
    };
    vi.mocked(api.start).mockResolvedValue({
      session_id: "sess-1",
      purpose: "PIN_RESET",
      status: "IDENTITY_PENDING",
      expires_at: "2099-01-01T00:00:00Z",
      demo_otp: null,
    });
    vi.mocked(api.getStatus).mockResolvedValue(dobStatus);
    vi.mocked(api.conversation).mockResolvedValue({
      assistant_message: "Let's stay on PIN recovery.",
      intent: "irrelevant",
      fallback: false,
      session_context: dobStatus,
    });

    const view = render(<RecoveryApp />);
    await user.click(view.getByRole("button", { name: /start pin recovery/i }));
    await waitFor(() => {
      expect(view.getByTestId("active-challenge-type")).toHaveTextContent(
        "date_of_birth",
      );
    });
    await user.type(view.getByTestId("recovery-chat-input"), "talk about football");
    await user.click(view.getByRole("button", { name: /send/i }));
    await waitFor(() => {
      expect(view.getByText(/stay on pin recovery/i)).toBeInTheDocument();
    });
    expect(api.submitAnswer).not.toHaveBeenCalled();
    expect(view.getByTestId("active-challenge-type")).toHaveTextContent(
      "date_of_birth",
    );
  });
});
