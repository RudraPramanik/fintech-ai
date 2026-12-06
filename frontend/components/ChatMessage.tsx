import type { ChatMessage as ChatMessageType } from "@/lib/types";

type Props = {
  message: ChatMessageType;
};

export function ChatMessage({ message }: Props) {
  const isUser = message.role === "user";
  return (
    <div
      className={`chat-bubble ${isUser ? "chat-bubble-user" : "chat-bubble-assistant"}`}
      data-role={message.role}
    >
      <span className="chat-role">{isUser ? "You" : "Assistant"}</span>
      <p>{message.content}</p>
    </div>
  );
}
