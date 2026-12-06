import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { AmountInput } from "@/components/inputs/AmountInput";
import { NidInput } from "@/components/inputs/NidInput";
import { OtpInput } from "@/components/inputs/OtpInput";
import { PassportInput } from "@/components/inputs/PassportInput";
import { NameInput } from "@/components/inputs/NameInput";

describe("controlled inputs", () => {
  it("blocks empty OTP submit", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(<OtpInput onSubmit={onSubmit} />);
    await user.click(screen.getByRole("button", { name: /verify otp/i }));
    expect(onSubmit).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent(/otp is required/i);
  });

  it("blocks empty name submit", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    const { container } = render(<NameInput onSubmit={onSubmit} />);
    await user.click(screen.getByRole("button", { name: /submit name/i }));
    expect(onSubmit).not.toHaveBeenCalled();
    expect(container.querySelector('[role="alert"]')).toHaveTextContent(
      /name is required/i,
    );
  });

  it("rejects alphabetic characters in amount field", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(<AmountInput onSubmit={onSubmit} />);
    const input = screen.getByLabelText(/last transaction amount/i);
    await user.type(input, "12ab.5");
    expect(input).toHaveValue("12.5");
  });

  it("keeps NID as a string including leading zeros", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(<NidInput onSubmit={onSubmit} />);
    await user.type(screen.getByLabelText(/nid number/i), "001234");
    await user.click(screen.getByRole("button", { name: /submit nid/i }));
    expect(onSubmit).toHaveBeenCalledWith("001234");
    expect(typeof onSubmit.mock.calls[0][0]).toBe("string");
  });

  it("submits passport as alphanumeric string", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn();
    render(<PassportInput onSubmit={onSubmit} />);
    await user.type(screen.getByLabelText(/passport number/i), "AB12345");
    await user.click(screen.getByRole("button", { name: /submit passport/i }));
    expect(onSubmit).toHaveBeenCalledWith("AB12345");
  });
});
