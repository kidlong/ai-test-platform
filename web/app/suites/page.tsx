"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import api from "@/lib/api";

interface Suite {
  id: string;
  name: string;
  description: string;
  base_url: string;
}

export default function Suites() {
  const [suites, setSuites] = useState<Suite[]>([]);

  useEffect(() => {
    api.get("/suites").then((res) => setSuites(res.data));
  }, []);

  return (
    <div className="min-h-screen bg-background p-8">
      <h1 className="text-3xl font-bold mb-6">Test Suites</h1>
      <div className="space-y-4">
        {suites.map((suite) => (
          <Link key={suite.id} href={`/suites/${suite.id}`} className="block p-4 rounded-lg border bg-card hover:bg-accent transition">
            <h2 className="text-lg font-semibold">{suite.name}</h2>
            <p className="text-muted-foreground">{suite.description}</p>
            <p className="text-sm text-muted-foreground mt-1">{suite.base_url}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
