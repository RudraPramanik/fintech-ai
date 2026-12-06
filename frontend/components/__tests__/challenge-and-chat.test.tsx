import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { AdaptiveComposer } from "@/components/AdaptiveComposer";
import { DateOfBirthInput } from "@/components/inputs/DateOfBirthInput";

describe("single chat composer routing", () => {
  it("routes schema-valid DOB to challenge answer and help text to ask", async () => {
    const user = userEvent.setup();
    const onAsk = vi.fn();
    const onChallengeAnswer = vi.fn();
    const { rerender } = render(
      <AdaptiveComposer
        answerControl={{
          kind: "challenge",
          challenge: {
            challenge_id: "c1",
            challenge_type: "date_of_birth",
            question: "What is your date of birth?",
            input_type: "date",
            format: "DD/MM/YY",
          },
        }}
        onAsk={onAsk}
        onOtpAnswer={vi.fn()}
        onChallengeAnswer={onChallengeAnswer}
      />,
    );

    expect(screen.getByTestId("active-challenge-type")).toHaveTextContent(
      "date_of_birth",
    );
    expect(screen.queryByTestId("composer-mode-answer")).not.toBeInTheDocument();
    expect(screen.queryByTestId("answer-composer")).not.toBeInTheDocument();

    await user.type(screen.getByTestId("recovery-chat-input"), "15/03/92");
    await user.click(screen.getByRole("button", { name: /send/i }));
    expect(onChallengeAnswer).toHaveBeenCalledWith("c1", "15/03/92");
    expect(onAsk).not.toHaveBeenCalled();

    onChallengeAnswer.mockClear();
    rerender(
      <AdaptiveComposer
        answerControl={{
          kind: "challenge",
          challenge: {
            challenge_id: "c1",
            challenge_type: "date_of_birth",
            question: "What is your date of birth?",
            input_type: "date",
            format: "DD/MM/YY",
          },
        }}
        onAsk={onAsk}
        onOtpAnswer={vi.fn()}
        onChallengeAnswer={onChallengeAnswer}
      />,
    );
    await user.type(screen.getByTestId("recovery-chat-input"), "how long do I have?");
    await user.click(screen.getByRole("button", { name: /send/i }));
    expect(onAsk).toHaveBeenCalledWith("how long do I have?");
    expect(onChallengeAnswer).not.toHaveBeenCalled();
  });

  it("does not verify OTP-looking help when mixed with letters", async () => {
    const user = userEvent.setup();
    const onAsk = vi.fn();
    const onOtpAnswer = vi.fn();
    render(
      <AdaptiveComposer
        answerControl={{ kind: "otp" }}
        onAsk={onAsk}
        onOtpAnswer={onOtpAnswer}
        onChallengeAnswer={vi.fn()}
      />,
    );
    await user.type(screen.getByTestId("recovery-chat-input"), "skip this challenge");
    await user.click(screen.getByRole("button", { name: /send/i }));
    expect(onAsk).toHaveBeenCalledWith("skip this challenge");
    expect(onOtpAnswer).not.toHaveBeenCalled();
  });

  it("blocks incomplete DOB as clarification path in standalone input", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    const { container } = render(<DateOfBirthInput onSubmit={onSubmit} />);
    await user.type(screen.getByRole("textbox", { name: "Day" }), "01");
    await user.click(screen.getByRole("button", { name: /submit date/i }));
    expect(onSubmit).not.toHaveBeenCalled();
    expect(container.querySelector('[role="alert"]')).toHaveTextContent(
      /complete date/i,
    );
  });

  it("blocks incomplete DOB locally in the single chat composer", async () => {
    const user = userEvent.setup();
    const onAsk = vi.fn();
    const onChallengeAnswer = vi.fn();
    render(
      <AdaptiveComposer
        answerControl={{
          kind: "challenge",
          challenge: {
            challenge_id: "c1",
            challenge_type: "date_of_birth",
            question: "What is your date of birth?",
            input_type: "date",
            format: "DD/MM/YY",
          },
        }}
        onAsk={onAsk}
        onOtpAnswer={vi.fn()}
        onChallengeAnswer={onChallengeAnswer}
      />,
    );
    await user.type(screen.getByTestId("recovery-chat-input"), "01/03");
    await user.click(screen.getByRole("button", { name: /send/i }));
    expect(onAsk).not.toHaveBeenCalled();
    expect(onChallengeAnswer).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent(/complete date/i);
  });
});
