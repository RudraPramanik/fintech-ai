import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ChallengeInput } from "@/components/ChallengeInput";
import { ChatWindow } from "@/components/ChatWindow";
import { DateOfBirthInput } from "@/components/inputs/DateOfBirthInput";

describe("challenge mapping and chat separation", () => {
  it("maps date_of_birth challenge to DOB input", () => {
    render(
      <ChallengeInput
        challenge={{
          challenge_id: "c1",
          challenge_type: "date_of_birth",
          question: "What is your date of birth?",
          input_type: "date",
          format: "DD/MM/YY",
        }}
        onSubmit={vi.fn()}
      />,
    );
    expect(screen.getByTestId("active-challenge-type")).toHaveTextContent(
      "date_of_birth",
    );
    expect(screen.getByLabelText("Day")).toBeInTheDocument();
  });

  it("does not call verification from chat send", async () => {
    const user = userEvent.setup();
    const onSend = vi.fn();
    render(
      <ChatWindow
        messages={[]}
        onSend={onSend}
      />,
    );
    await user.type(screen.getByLabelText(/message/i), "skip this challenge");
    await user.click(screen.getByRole("button", { name: /send/i }));
    expect(onSend).toHaveBeenCalledWith("skip this challenge");
  });

  it("blocks incomplete DOB as clarification path", async () => {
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
});
