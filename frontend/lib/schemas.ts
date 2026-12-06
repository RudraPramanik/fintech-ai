import { z } from "zod";

export const otpSchema = (length: number) =>
  z
    .string()
    .trim()
    .min(1, "OTP is required")
    .regex(new RegExp(`^\\d{${length}}$`), `Enter the ${length}-digit OTP`);

export const nameSchema = z
  .string()
  .trim()
  .min(1, "Name is required")
  .max(120, "Name is too long");

export const amountSchema = z
  .string()
  .trim()
  .min(1, "Amount is required")
  .regex(/^\d+(\.\d{1,2})?$/, "Enter a valid amount (digits and optional decimals)");

export const nidSchema = z
  .string()
  .trim()
  .min(1, "NID is required")
  .regex(/^\d+$/, "NID must be numeric digits")
  .transform((value) => value); // keep as string (leading zeros preserved)

export const passportSchema = z
  .string()
  .trim()
  .min(1, "Passport number is required")
  .regex(/^[A-Za-z0-9]+$/, "Passport must be alphanumeric");

/** Segmented DOB: DD, MM, YY — incomplete if any part missing or wrong width. */
export const dobPartsSchema = z
  .object({
    day: z.string().trim(),
    month: z.string().trim(),
    year: z.string().trim(),
  })
  .superRefine((value, ctx) => {
    const { day, month, year } = value;
    if (!day && !month && !year) {
      ctx.addIssue({
        code: "custom",
        message: "Date of birth is required",
        path: ["day"],
      });
      return;
    }
    if (day.length !== 2 || month.length !== 2 || year.length !== 2) {
      ctx.addIssue({
        code: "custom",
        message: "Enter a complete date as DD/MM/YY",
        path: ["day"],
      });
      return;
    }
    if (!/^\d{2}$/.test(day) || !/^\d{2}$/.test(month) || !/^\d{2}$/.test(year)) {
      ctx.addIssue({
        code: "custom",
        message: "Date of birth must use digits in DD/MM/YY format",
        path: ["day"],
      });
    }
  });

export function formatDob(day: string, month: string, year: string): string {
  return `${day}/${month}/${year}`;
}

export const challengeDescriptorSchema = z.object({
  challenge_id: z.string(),
  challenge_type: z.string(),
  question: z.string(),
  input_type: z.string(),
  format: z.string().nullable().optional(),
});

export const sessionStatusSchema = z.object({
  session_id: z.string(),
  purpose: z.string(),
  status: z.string(),
  expires_at: z.string(),
  otp_verified: z.boolean(),
  required_challenges: z.number(),
  completed_challenges: z.number(),
  locked_out: z.boolean(),
  authorization_issued: z.boolean(),
  current_challenge: challengeDescriptorSchema.nullable(),
});
