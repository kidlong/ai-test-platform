"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import api from "@/lib/api";

interface TestCase {
  id: string;
  name: string;
  natural_language_spec: string;
  steps_json: any[];
}

export default function TestEditor() {
  const params = useParams();
  const [test, setTest] = useState<TestCase | null>(null);
  const [stepsText, setStepsText] = useState("");

  useEffect(() => {
    api.get(`/tests/${params.id}`).then((res) => {
      setTest(res.data);
      setStepsText(JSON.stringify(res.data.steps_json, null, 2));
    });
  }, [params.id]);

  const handleRun = async () => {
    await api.post("/runs", { test_id: params.id });
    alert("Test run started!");
  };

  if (!test) return <div className="p-8">Loading...</div>;

  return (
    <div className="min-h-screen bg-background p-8">
      <h1 className="text-3xl font-bold mb-4">{test.name}</h1>
      <div className="mb-4">
        <label className="block text-sm font-medium mb-1">Natural Language Spec</label>
        <p className="p-3 rounded border bg-card">{test.natural_language_spec}</p>
      </div>
      <div className="mb-4">
        <label className="block text-sm font-medium mb-1">Steps (JSON)</label>
        <textarea
          value={stepsText}
          onChange={(e) => setStepsText(e.target.value)}
          className="w-full h-64 px-3 py-2 rounded border bg-background font-mono text-sm"
        />
      </div>
      <button onClick={handleRun} className="px-4 py-2 rounded bg-primary text-primary-foreground font-medium">
        Run Test
      </button>
    </div>
  );
}
