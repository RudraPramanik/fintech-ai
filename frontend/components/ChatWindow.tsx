"use client";

import { useEffect, useRef } from "react";
import type { ConversationMessage } from "@/lib/types";
import { AdaptiveComposer, type AnswerControl } from "./AdaptiveComposer";
import { ChatMessage } from "./ChatMessage";

type Props = {
  messages: ConversationMessage[];
  disabled?: boolean;
  askLoading?: boolean;
  answerLoading?: boolean;
  answerControl: AnswerControl;
  answerDisabled?: boolean;
  onAsk: (message: string) => Promise<void> | void;
  onOtpAnswer: (otp: string) => Promise<void> | void;
  onChallengeAnswer: (
    challengeId: string,
    answer: string,
  ) => Promise<void> | void;
};

export function ChatWindow({
  messages,
  disabled = false,
  askLoading = false,
  answerLoading = false,
  answerControl,
  answerDisabled = false,
  onAsk,
  onOtpAnswer,
  onChallengeAnswer,
}: Props) {
  const logRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = logRef.current;
    if (!el) return;
    el.scrollTop = el.scrollHeight;
  }, [messages, askLoading, answerLoading]);

  return (
    <section
      className="panel conversation-shell"
      aria-labelledby="chat-heading"
      data-testid="conversation-shell"
    >
      <h2 id="chat-heading" className="panel-title">
        Recovery assistant
      </h2>
      <p className="panel-copy">
        One chat with the recovery assistant. Reply to security prompts in this
        same box, or ask for help — verification stays on the backend and the
        assistant never authorizes a PIN reset.
      </p>
      <div className="chat-log" role="log" aria-live="polite" ref={logRef}>
        {messages.length === 0 ? (
          <p className="field-hint">
            Start a recovery session to begin the conversation.
          </p>
        ) : (
          messages.map((message) => (
            <ChatMessage key={message.id} message={message} />
          ))
        )}
      </div>
      <AdaptiveComposer
        disabled={disabled}
        askLoading={askLoading}
        answerLoading={answerLoading}
        answerControl={answerControl}
        answerDisabled={answerDisabled}
        onAsk={onAsk}
        onOtpAnswer={onOtpAnswer}
        onChallengeAnswer={onChallengeAnswer}
      />
    </section>
  );
}
