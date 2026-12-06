export type ChallengeType =
  | "date_of_birth"
  | "registered_name"
  | "last_transaction_amount"
  | "nid_number"
  | "passport_number"
  | string;

export type ChallengeDescriptor = {
  challenge_id: string;
  challenge_type: ChallengeType;
  question: string;
  input_type: string;
  format: string | null;
};

export type SessionStatus = {
  session_id: string;
  purpose: string;
  status: string;
  expires_at: string;
  otp_verified: boolean;
  required_challenges: number;
  completed_challenges: number;
  locked_out: boolean;
  authorization_issued: boolean;
  current_challenge: ChallengeDescriptor | null;
};

export type StartRecoveryResponse = {
  session_id: string;
  purpose: string;
  status: string;
  expires_at: string;
  demo_otp: string | null;
};

export type OtpVerifyResponse = {
  session_id: string;
  status: string;
  otp_verified: boolean;
  message: string;
};

export type AnswerResponse = {
  session_id: string;
  outcome: string;
  status: string;
  message: string;
  current_challenge: ChallengeDescriptor | null;
  authorization_issued: boolean;
};

export type AuthorizeDemoResponse = {
  session_id: string;
  authorization_token: string;
  expires_at: string;
  status: string;
};

export type ConversationResponse = {
  assistant_message: string;
  intent: string;
  session_context: SessionStatus;
  fallback: boolean;
  tool_traces?: unknown[];
};

export type VerificationOutcome = "success" | "failure" | "incomplete" | "info";

/** Discriminated conversation timeline messages for the unified recovery harness. */
export type ConversationMessage =
  | {
      id: string;
      type: "assistant";
      content: string;
    }
  | {
      id: string;
      type: "user";
      content: string;
    }
  | {
      id: string;
      type: "system_status";
      content: string;
    }
  | {
      id: string;
      type: "verification_result";
      content: string;
      outcome: VerificationOutcome;
    }
  | {
      id: string;
      type: "authorization_result";
      content: string;
      issued: boolean;
    };

/** @deprecated Prefer ConversationMessage — kept as alias for gradual migration. */
export type ChatMessage = ConversationMessage;

export type ApiErrorBody = {
  detail?:
    | string
    | {
        code?: string;
        message?: string;
      };
};

export const DEMO_CUSTOMERS = [
  { id: "cust-001", label: "Rudra Himangshoo (cust-001)" },
  { id: "cust-002", label: "Ayesha Rahman (cust-002)" },
  { id: "cust-003", label: "Karim Hasan (cust-003)" },
] as const;
