"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

type Workflow = {
  id: number;
  name: string;
  description: string | null;
  active: boolean;
};

const API_URL = "/api/backend";

export default function Home() {
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  async function loadWorkflows() {
    const response = await fetch(`${API_URL}/workflows`);
    const data = await response.json();
    setWorkflows(data);
    setLoading(false);
  }

  async function createWorkflow() {
    const response = await fetch(`${API_URL}/workflows`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        name: "New Workflow",
        description: "New AgenticAI workflow",
        active: false,
        definition: {
          nodes: [],
          edges: [],
        },
      }),
    });

    if (response.ok) {
      await loadWorkflows();
    }
  }

  useEffect(() => {
    loadWorkflows();
  }, []);

  return (
    <main className="min-h-screen bg-gray-50 text-gray-900">
      <header className="border-b bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-8 py-5">
          <div>
            <h1 className="text-2xl font-semibold">AgenticAI</h1>
            <p className="text-sm text-gray-500">
              Privacy-first AI workflow automation
            </p>
          </div>

          <div className="flex items-center gap-3">
            <a
              href="/connections"
              className="rounded-lg border bg-white px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
            >
              Connections
            </a>

            <button
              onClick={createWorkflow}
              className="rounded-lg bg-black px-4 py-2 text-sm font-medium text-white"
            >
              + New workflow
            </button>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-7xl px-8 py-10">
        <div className="mb-8">
          <h2 className="text-xl font-semibold">Workflows</h2>
          <p className="mt-1 text-sm text-gray-500">
            Create and manage your automation workflows.
          </p>
        </div>

        {loading ? (
          <p className="text-sm text-gray-500">Loading...</p>
        ) : workflows.length === 0 ? (
          <div className="rounded-xl border border-dashed bg-white p-12 text-center">
            <h3 className="font-medium">No workflows yet</h3>
            <p className="mt-2 text-sm text-gray-500">
              Create your first workflow to get started.
            </p>
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {workflows.map((workflow) => (
              <div
                key={workflow.id}
                onClick={() => router.push(`/workflows/${workflow.id}`)}
                className="cursor-pointer rounded-xl border bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"
              >
                <div className="flex items-start justify-between">
                  <h3 className="font-medium">{workflow.name}</h3>

                  <span
                    className={`rounded-full px-2 py-1 text-xs ${
                      workflow.active
                        ? "bg-green-100 text-green-700"
                        : "bg-gray-100 text-gray-600"
                    }`}
                  >
                    {workflow.active ? "Active" : "Draft"}
                  </span>
                </div>

                <p className="mt-3 text-sm text-gray-500">
                  {workflow.description || "No description"}
                </p>

                <div className="mt-5 text-xs text-gray-400">
                  Workflow #{workflow.id}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
