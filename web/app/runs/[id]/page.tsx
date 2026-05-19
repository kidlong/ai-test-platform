"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import api from "@/lib/api";

export default function RunViewer() {
  const params = useParams();
  const [run, setRun] = useState<any>(null);
  const [liveStatus, setLiveStatus] = useState<string>("");

  useEffect(() => {
    // Fetch initial report
    api.get(`/reports/${params.id}`).then((res) => setRun(res.data));

    // SSE stream for live updates
    const eventSource = new EventSource(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/runs/${params.id}/stream`);
    eventSource.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setLiveStatus(data.status);
      if (data.done) {
        eventSource.close();
        // Refresh report when done
        api.get(`/reports/${params.id}`).then((res) => setRun(res.data));
      }
    };

    return () => {
      eventSource.close();
    };
  }, [params.id]);

  if (!run) {
    return (
      <div className="min-h-screen bg-background p-8">
        <h1 className="text-3xl font-bold mb-4">Run Report</h1>
        <p className="text-muted-foreground">Loading... {liveStatus && `(Status: ${liveStatus})`}</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background p-8">
      <h1 className="text-3xl font-bold mb-4">Run Report</h1>
      <div className="mb-4 flex items-center gap-3">
        <span className={`px-3 py-1 rounded text-sm font-medium ${
          run.status === "passed" ? "bg-green-900 text-green-100" :
          run.status === "failed" ? "bg-red-900 text-red-100" :
          "bg-yellow-900 text-yellow-100"
        }`}>
          {run.status}
        </span>
        {liveStatus && run.status !== liveStatus && (
          <span className="text-sm text-muted-foreground">Live: {liveStatus}</span>
        )}
      </div>
      <div className="mb-4 text-sm text-muted-foreground">
        Total: {run.summary?.total_steps} | Passed: {run.summary?.passed} | Failed: {run.summary?.failed} | Healed: {run.summary?.healed}
      </div>
      <div className="space-y-2">
        {run.steps?.map((step: any) => (
          <div key={step.step_id} className={`p-3 rounded border ${
            step.status === "passed" ? "border-green-800" :
            step.status === "failed" ? "border-red-800" :
            "border-gray-700"
          }`}>
            <div className="flex justify-between">
              <span className="font-mono text-sm">{step.step_id}</span>
              <span className="text-sm">{step.status}</span>
            </div>
            {step.error_msg && <p className="text-destructive text-sm mt-1">{step.error_msg}</p>}
            {step.healed && <p className="text-yellow-500 text-sm">Healed selector applied</p>}
          </div>
        ))}
      </div>
    </div>
  );
}
