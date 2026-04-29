import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../../hooks/useAuth";

const searchTargets = [
  {
    terms: ["overview", "dashboard", "home", "summary"],
    path: "/",
    label: "Overview",
  },
  {
    terms: ["academic", "risk", "attendance", "gpa", "marks"],
    path: "/academic-risk",
    label: "Academic Risk",
  },
  {
    terms: ["placement", "score", "job", "company", "aptitude", "interview"],
    path: "/placement",
    label: "Placement Score",
  },
  {
    terms: ["skill", "career", "roadmap", "learn", "role"],
    path: "/skills",
    label: "Skill & Career",
  },
  {
    terms: ["resume", "cv", "ats", "pdf"],
    path: "/resume",
    label: "Resume Analyzer",
  },
  {
    terms: ["internship", "intern", "training"],
    path: "/internship",
    label: "Internship Match",
  },
  {
    terms: ["assistant", "ai", "chat", "help", "question"],
    path: "/assistant",
    label: "AI Assistant",
  },
  {
    terms: ["analytics", "institute", "salary", "package", "recruiter"],
    path: "/analytics",
    label: "Institute Analytics",
  },
];

export default function Topbar() {
  const [search, setSearch] = useState("");
  const [hint, setHint] = useState("");
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleSearch = () => {
    const q = search.trim().toLowerCase();
    if (!q) {
      setHint("Type a feature name first");
      return;
    }

    const match = searchTargets.find((target) =>
      target.terms.some((term) => q.includes(term) || term.includes(q))
    );

    if (match) {
      setHint(`Opening ${match.label}`);
      navigate(match.path);
      setSearch("");
      return;
    }

    setHint("No page matched. Opening AI Assistant.");
    localStorage.setItem("assistantPendingQuestion", search.trim());
    navigate("/assistant");
    setSearch("");
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="mb-6 rounded-3xl border border-white/10 bg-white/10 px-6 py-4 backdrop-blur-xl">
      <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
        <div>
          <p className="text-sm text-slate-400">
            Welcome back {user?.name ? user.name : "Student"}
          </p>
          <h2 className="text-2xl font-bold text-white">
            Student Intelligence Dashboard
          </h2>
        </div>

        <div className="flex flex-col gap-3 lg:flex-row lg:items-center">
          <div className="flex min-w-[320px] rounded-2xl border border-white/10 bg-slate-950/50 p-1">
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSearch()}
              placeholder="Search feature: resume, placement, analytics..."
              className="min-w-0 flex-1 bg-transparent px-3 py-2 text-sm text-white outline-none placeholder:text-slate-500"
            />
            <button
              onClick={handleSearch}
              className="rounded-xl bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300"
            >
              Search
            </button>
          </div>

          <div className="rounded-2xl border border-cyan-400/20 bg-cyan-400/10 px-4 py-2 text-sm text-cyan-300">
            AI Active
          </div>

          <button
            onClick={handleLogout}
            className="rounded-2xl border border-red-400/20 bg-red-400/10 px-4 py-2 text-sm font-semibold text-red-200 transition hover:bg-red-400/20"
          >
            Sign Out
          </button>
        </div>
      </div>

      {hint && <p className="mt-3 text-xs text-cyan-200">{hint}</p>}
    </div>
  );
}
