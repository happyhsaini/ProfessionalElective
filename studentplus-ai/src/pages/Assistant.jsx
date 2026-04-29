import React, { useEffect, useRef, useState } from "react";
import { assistantService } from "../services/api";

const quickPrompts = [
  "What are all website features?",
  "How can I improve my placement score?",
  "Make a 7 day study plan for me",
  "How can I improve my resume?",
  "Which skills should I learn next?",
  "How should I prepare for internships?",
];

const readSavedResult = (key) => {
  try {
    return JSON.parse(localStorage.getItem(key)) || null;
  } catch {
    return null;
  }
};

const getAssistantProfile = () => ({
  risk: readSavedResult("academicRiskResult"),
  performance: readSavedResult("studentPerformanceResult"),
  career: readSavedResult("careerResult"),
  resume: readSavedResult("resumeResult"),
  internship: readSavedResult("internshipResult"),
  placement: readSavedResult("placementResult"),
});

const Assistant = () => {
  const [query, setQuery] = useState("");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Hi! I can guide you using your dashboard results. Ask about placement, resume, GPA, academic risk, career roadmap, or internships.",
    },
  ]);
  const [loading, setLoading] = useState(false);
  const chatEndRef = useRef(null);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const askAssistant = async (text) => {
    const cleanQuery = text.trim();
    if (!cleanQuery || loading) return;

    const userMsg = { role: "user", content: cleanQuery };
    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);
    setQuery("");

    try {
      const res = await assistantService.ask(cleanQuery, getAssistantProfile());
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            res.data.response ||
            "I could not create a proper answer. Try asking about placement, resume, GPA, career, or internships.",
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            "Assistant is not reachable right now. Check that the backend is running on http://127.0.0.1:5000, then try again.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleAsk = () => askAssistant(query);

  useEffect(() => {
    const pendingQuestion = localStorage.getItem("assistantPendingQuestion");
    if (pendingQuestion) {
      localStorage.removeItem("assistantPendingQuestion");
      askAssistant(pendingQuestion);
    }
  }, []);

  return (
    <div className="text-white">
      <div className="mx-auto max-w-6xl">
        <div className="mb-8 flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
          <div>
            <p className="mb-2 inline-block rounded-full border border-cyan-400/20 bg-cyan-400/10 px-4 py-1 text-sm text-cyan-300">
              AI Academic Assistant
            </p>
            <h1 className="bg-gradient-to-r from-cyan-300 via-blue-400 to-indigo-400 bg-clip-text text-4xl font-extrabold text-transparent">
              Smart Student Assistant
            </h1>
            <p className="mt-3 max-w-2xl text-slate-300">
              Get practical guidance for academics, placements, resumes,
              skills, and internships based on your saved module results.
            </p>
          </div>

          <div className="rounded-2xl border border-emerald-400/20 bg-emerald-400/10 px-4 py-2 text-sm text-emerald-300">
            Profile-aware replies
          </div>
        </div>

        <div className="grid gap-6 xl:grid-cols-[1fr_300px]">
          <div className="rounded-3xl border border-white/10 bg-white/10 p-5 shadow-2xl backdrop-blur-xl">
            <div className="h-[540px] space-y-4 overflow-y-auto pr-2">
              {messages.map((msg, i) => (
                <div
                  key={`${msg.role}-${i}`}
                  className={`rounded-2xl p-4 text-sm leading-relaxed ${
                    msg.role === "user"
                      ? "ml-auto max-w-[82%] border border-cyan-400/20 bg-cyan-500/20 text-cyan-50"
                      : "mr-auto max-w-[88%] border border-white/10 bg-slate-950/50 text-slate-200"
                  }`}
                >
                  <div className="mb-2 text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-400">
                    {msg.role === "user" ? "You" : "Assistant"}
                  </div>
                  <div className="whitespace-pre-line">{msg.content}</div>
                </div>
              ))}

              {loading && (
                <div className="mr-auto max-w-[80%] rounded-2xl border border-white/10 bg-slate-950/50 p-4 text-sm text-slate-300">
                  Thinking and checking your dashboard context...
                </div>
              )}

              <div ref={chatEndRef} />
            </div>

            <div className="mt-5 flex flex-col gap-3 sm:flex-row">
              <textarea
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    handleAsk();
                  }
                }}
                placeholder="Ask: How can I improve my placement score?"
                rows={2}
                className="min-h-[52px] flex-1 resize-none rounded-2xl border border-white/10 bg-slate-900/70 px-4 py-3 text-white outline-none focus:border-cyan-400"
              />
              <button
                onClick={handleAsk}
                disabled={loading || !query.trim()}
                className="rounded-2xl bg-gradient-to-r from-cyan-500 via-blue-500 to-indigo-600 px-7 py-3 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50"
              >
                {loading ? "Thinking" : "Send"}
              </button>
            </div>
          </div>

          <div className="space-y-4">
            <div className="rounded-3xl border border-white/10 bg-white/10 p-5 shadow-2xl backdrop-blur-xl">
              <p className="text-xs uppercase tracking-[0.2em] text-slate-400">
                Quick Questions
              </p>
              <div className="mt-4 space-y-3">
                {quickPrompts.map((prompt) => (
                  <button
                    key={prompt}
                    onClick={() => askAssistant(prompt)}
                    disabled={loading}
                    className="w-full rounded-2xl border border-white/10 bg-slate-950/40 px-4 py-3 text-left text-sm text-slate-200 transition hover:border-cyan-400/40 hover:bg-cyan-400/10 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>

            <div className="rounded-3xl border border-cyan-400/20 bg-cyan-400/10 p-5 text-sm text-cyan-100">
              Run the dashboard modules first for more personal answers. The
              assistant reads saved results from Academic Risk, Placement,
              Resume, Career, Internship, and Student Performance.
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Assistant;
