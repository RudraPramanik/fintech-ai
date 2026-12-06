"use client";

import { FormEvent, useState } from "react";
import type { ChatMessage as ChatMessageType } from "@/lib/types";
import { ChatMessage } from "./ChatMessage";

type Props = {
  messages: ChatMessageType[];
  disabled?: boolean;
  loading?: boolean;
  onSend: (message: string) => Promise<void> | void;
};

export function ChatWindow({
  messages,
  disabled = false,
  loading = false,
  onSend,
}: Props) {
  const [draft, setDraft] = useState("");

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const text = draft.trim();
    if (!text || disabled || loading) return;
    setDraft("");
    await onSend(text);
  }

  return (
    <section className="panel chat-panel" aria-labelledby="chat-heading">
      <h2 id="chat-heading" className="panel-title">
        Recovery assistant
      </h2>
      <p className="panel-copy">
        Chat is for guidance only. OTP and identity answers must use the dedicated
        forms — chat never verifies or authorizes.
      </p>
      <div className="chat-log" role="log" aria-live="polite">
        {messages.length === 0 ? (
          <p className="field-hint">Ask for help with the current recovery step.</p>
        ) : (
          messages.map((message) => (
            <ChatMessage key={message.id} message={message} />
          ))
        )}
      </div>
      <form className="chat-composer" onSubmit={handleSubmit}>
        <label htmlFor="chat-input" className="sr-only">
          Message
        </label>
        <input
          id="chat-input"
          className="field-input"
          value={draft}
          disabled={disabled || loading}
          placeholder="Ask a question…"
          onChange={(e) => setDraft(e.target.value)}
        />
        <button
          type="submit"
          className="btn-secondary"
          disabled={disabled || loading || !draft.trim()}
        >
          {loading ? "Sending…" : "Send"}
        </button>
      </form>
    </section>
  );
}
