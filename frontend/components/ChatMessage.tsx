"use client";

import type { ConversationMessage } from "@/lib/types";

type Props = {
  message: ConversationMessage;
};

export function ChatMessage({ message }: Props) {
  switch (message.type) {
    case "user":
      return (
        <div className="chat-bubble chat-bubble-user" data-role="user" data-type="user">
          <span className="chat-role">You</span>
          <p>{message.content}</p>
        </div>
      );

    case "assistant":
      return (
        <div
          className="chat-bubble chat-bubble-assistant"
          data-role="assistant"
          data-type="assistant"
        >
          <span className="chat-role">Assistant</span>
          <p>{message.content}</p>
        </div>
      );

    case "system_status":
      return (
        <div
          className="chat-system"
          data-role="system"
          data-type="system_status"
          data-testid="system-status-message"
        >
          {message.content}
        </div>
      );

    case "verification_result":
      return (
        <div
          className={`chat-result chat-result-${message.outcome}`}
          data-type="verification_result"
          data-outcome={message.outcome}
          data-testid="verification-result"
          role="status"
        >
          <span className="chat-role">Verification</span>
          <p>{message.content}</p>
        </div>
      );

    case "authorization_result":
      return (
        <div
          className={`chat-result ${message.issued ? "chat-result-success" : "chat-result-info"}`}
          data-type="authorization_result"
          data-testid="authorization-result"
          role="status"
        >
          <span className="chat-role">Authorization</span>
          <p>{message.content}</p>
        </div>
      );

    default: {
      const _exhaustive: never = message;
      return _exhaustive;
    }
  }
}
