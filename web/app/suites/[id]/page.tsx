"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import api from "@/lib/api";

interface Suite {
  id: string;
  name: string;
  description: string;
  base_url: string;
}

interface TestCase {
  id: string;
  name: string;
  natural_language_spec: string;
}

export default function SuiteDetail() {
  const params = useParams();
  const router = useRouter();
  const [suite, setSuite] = useState<Suite | null>(null);
  const [tests, setTests] = useState<TestCase[]>([]);

  useEffect(() => {
    api.get(`/suites/${params.id}`).then((res) => setSuite(res.data));
    api.get(`/tests?suite_id=${params.id}`).then((res) => setTests(res.data));
  }, [params.id]);

  if (!suite) return <div className="p-8">Loading...</div>;

  return (
    <div className="min-h-screen bg-background p-8">
      <h1 className="text-3xl font-bold mb-2">{suite.name}</h1>
      <p className="text-muted-foreground mb-6">{suite.base_url}</p>
      <div className="space-y-4">
        {tests.map((test) => (
          <Link key={test.id} href={`/tests/${test.id}`} className="block p-4 rounded-lg border bg-card hover:bg-accent transition">
            <h2 className="text-lg font-semibold">{test.name}</h2>
            <p className="text-muted-foreground text-sm">{test.natural_language_spec}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
