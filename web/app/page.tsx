"use client";

import Link from "next/link";

export default function Dashboard() {
  return (
    <div className="min-h-screen bg-background p-8">
      <h1 className="text-3xl font-bold mb-6">AI Test Platform</h1>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Link href="/suites" className="p-6 rounded-lg border bg-card hover:bg-accent transition">
          <h2 className="text-xl font-semibold">Test Suites</h2>
          <p className="text-muted-foreground mt-2">Manage your test suites</p>
        </Link>
        <div className="p-6 rounded-lg border bg-card">
          <h2 className="text-xl font-semibold">Recent Runs</h2>
          <p className="text-muted-foreground mt-2">View recent test executions</p>
        </div>
        <div className="p-6 rounded-lg border bg-card">
          <h2 className="text-xl font-semibold">Pass Rate</h2>
          <p className="text-muted-foreground mt-2">Last 7 days statistics</p>
        </div>
      </div>
    </div>
  );
}
