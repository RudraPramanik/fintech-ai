## 1. Outcome mapping

- [x] 1.1 Update `outcomeFromAnswer` in `RecoveryApp` so API `correct` maps to success, `incorrect` to failure, and `incomplete` to incomplete (keep optional `success`/`passed` aliases)
- [x] 1.2 Confirm `handleAnswer` calls `syncChallengeFromStatus` after a correct outcome and refreshes status so progress counters and the next assistant prompt update

## 2. Tests

- [x] 2.1 Update conversation-harness (and related) mocks that use answer `outcome: "success"` to use `correct` / `incorrect` / `incomplete`
- [x] 2.2 Add or adjust a test that a `correct` answer with a new `current_challenge` prompts the next question and arms the composer; assert progress counters update

## 3. Verify

- [x] 3.1 Run frontend Vitest for recovery/conversation harness coverage
- [x] 3.2 Manually or via browser: OTP → correct identity answer → next challenge prompt appears, challenges progress increments, loop continues until authorization
