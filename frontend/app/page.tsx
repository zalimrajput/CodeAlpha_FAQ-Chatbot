"use client";

import { FormEvent, useRef, useState } from "react";
import { ArrowUp, Bot, LoaderCircle, MessageCircle, RotateCcw, Sparkles } from "lucide-react";
import { api, ChatResponse } from "@/lib/api";

type Message = {
  id: string;
  role: "user" | "assistant";
  content: string;
  result?: ChatResponse;
  error?: boolean;
  pending?: boolean;
};

const suggestions = [
  "Can pets catch the common cold?",
  "How do bats survive their own coronaviruses?",
  "What does an air purifier filter?"
];

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const requestId = useRef(0);

  async function sendQuestion(event?: FormEvent, prompt?: string) {
    event?.preventDefault();
    const content = (prompt ?? question).trim();
    if (!content || loading) return;

    setQuestion("");
    const userId = crypto.randomUUID();
    const answerId = crypto.randomUUID();
    const currentRequestId = ++requestId.current;
    setMessages((current) => [
      ...current,
      { id: userId, role: "user", content },
      { id: answerId, role: "assistant", content: "", pending: true }
    ]);
    setLoading(true);

    try {
      const result = await api.chat(content);
      if (requestId.current !== currentRequestId) return;
      setMessages((current) =>
        current.map((message) =>
          message.id === answerId
            ? { ...message, content: result.answer, result, pending: false }
            : message
        )
      );
    } catch (reason) {
      if (requestId.current !== currentRequestId) return;
      setMessages((current) =>
        current.map((message) =>
          message.id === answerId
            ? {
                ...message,
                content: reason instanceof Error ? reason.message : "Could not get an answer.",
                pending: false,
                error: true
              }
            : message
        )
      );
    } finally {
      if (requestId.current === currentRequestId) setLoading(false);
    }
  }

  function clearChat() {
    requestId.current += 1;
    setMessages([]);
    setQuestion("");
    setLoading(false);
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="Askwise home">
          <span className="brand-mark"><Sparkles size={18} /></span>
          <span>askwise<span className="brand-period">.</span></span>
        </a>
        <div className="topbar-actions">
          <span className="local-badge"><span /> Community FAQ</span>
          <button className="clear-button" onClick={clearChat} disabled={!messages.length && !question}>
            <RotateCcw size={15} /> Clear chat
          </button>
        </div>
      </header>

      <section className="chat-layout" aria-label="FAQ chatbot">
        <div className={`conversation ${messages.length === 0 ? "conversation-empty" : ""}`}>
          {messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-icon"><MessageCircle size={22} /></div>
              <div className="eyebrow">YOUR COMMUNITY KNOWLEDGE DESK</div>
              <h1>Good questions<br />deserve <span>good answers.</span></h1>
              <p>Ask a question and I&apos;ll find the closest match in the community FAQ collection.</p>
              <div className="suggestion-label">TRY ASKING</div>
              <div className="suggestions">
                {suggestions.map((prompt) => (
                  <button
                    className="suggestion"
                    key={prompt}
                    onClick={() => void sendQuestion(undefined, prompt)}
                  >
                    {prompt}<ArrowUp size={14} />
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="message-list" aria-live="polite">
              {messages.map((message) => (
                <article className={`message ${message.role}`} key={message.id}>
                  {message.role === "assistant" && (
                    <div className="assistant-avatar"><Bot size={17} /></div>
                  )}
                  <div className="message-body">
                    <div className="message-label">{message.role === "user" ? "YOU" : "ASKWISE"}</div>
                    {message.pending ? (
                      <div className="thinking"><LoaderCircle className="spin" size={16} /> Searching the FAQ collection...</div>
                    ) : (
                      <>
                        <p className={message.error ? "error-text" : ""}>{message.content}</p>
                        {message.result?.matched && message.result.matched_question && (
                          <div className="match-note">
                            <span>Closest FAQ</span>
                            <strong>{message.result.matched_question}</strong>
                          </div>
                        )}
                        {message.result && !message.result.matched && (
                          <div className="no-match-note">No answer was returned because the match was below the similarity threshold.</div>
                        )}
                      </>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>

        <div className="composer-wrap">
          <form className="composer" onSubmit={(event) => void sendQuestion(event)}>
            <input
              aria-label="Your question"
              autoComplete="off"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Ask a question..."
              disabled={loading}
            />
            <button type="submit" className="send-button" disabled={!question.trim() || loading} aria-label="Send question">
              {loading ? <LoaderCircle className="spin" size={17} /> : <ArrowUp size={18} />}
            </button>
          </form>
          <p className="disclaimer">Answers come from community FAQs. Similarity matching may not find an answer to every question.</p>
        </div>
      </section>
    </main>
  );
}
