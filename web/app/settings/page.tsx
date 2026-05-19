"use client";

import { useEffect, useState } from "react";
import api from "@/lib/api";

interface ApiKey {
  id: string;
  name: string;
  created_at: string;
}

export default function Settings() {
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [newKeyName, setNewKeyName] = useState("");

  useEffect(() => {
    api.get("/auth/api-keys").then((res) => setKeys(res.data));
  }, []);

  const handleCreate = async () => {
    const res = await api.post("/auth/api-keys", { name: newKeyName });
    alert(`Key created: ${res.data.key}`);
    setNewKeyName("");
    api.get("/auth/api-keys").then((r) => setKeys(r.data));
  };

  return (
    <div className="min-h-screen bg-background p-8">
      <h1 className="text-3xl font-bold mb-6">Settings</h1>
      <div className="mb-8">
        <h2 className="text-xl font-semibold mb-4">API Keys</h2>
        <div className="flex gap-2 mb-4">
          <input
            value={newKeyName}
            onChange={(e) => setNewKeyName(e.target.value)}
            placeholder="Key name"
            className="px-3 py-2 rounded border bg-background"
          />
          <button onClick={handleCreate} className="px-4 py-2 rounded bg-primary text-primary-foreground">
            Create Key
          </button>
        </div>
        <div className="space-y-2">
          {keys.map((key) => (
            <div key={key.id} className="p-3 rounded border bg-card flex justify-between">
              <span>{key.name}</span>
              <span className="text-muted-foreground text-sm">{key.created_at}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
