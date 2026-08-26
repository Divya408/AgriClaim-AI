import React, { useEffect, useState } from "react";
import Sidebar from "./components/Sidebar";
import Dashboard from "./components/Dashboard";
import NewAssessment from "./components/NewAssessment";
import KnowledgeBase from "./components/KnowledgeBase";
import SourcesPanel from "./components/SourcesPanel";
import ReportsList from "./components/ReportsList";
import { getHealth } from "./api";

export default function App() {
  const [active, setActive] = useState("dashboard");
  const [demoMode, setDemoMode] = useState(true);

  useEffect(() => {
    getHealth().then((h) => setDemoMode(h.demo_mode)).catch(() => {});
  }, [active]);

  return (
    <div className="min-h-screen flex">
      <Sidebar active={active} onSelect={setActive} demoMode={demoMode} />
      <main className="flex-1 px-8 py-8 max-w-5xl mx-auto w-full">
        {active === "dashboard" && <Dashboard onNavigate={setActive} />}
        {active === "assessment" && <NewAssessment />}
        {active === "knowledge" && <KnowledgeBase />}
        {active === "sources" && <SourcesPanel />}
        {active === "reports" && <ReportsList />}
      </main>
    </div>
  );
}
