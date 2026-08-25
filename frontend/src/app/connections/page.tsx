"use client";

import { useEffect, useState } from "react";

type Connection = {
  id: number;
  connector_type: string;
  display_name: string;
  status: string;
  metadata: Record<string, unknown>;
};

const API_URL = "/api/backend";

const connectors = [
  {
    id: "gmail",
    name: "Gmail",
    description: "Read and summarize your emails.",
  },
  {
    id: "slack",
    name: "Slack",
    description: "Send workflow results to Slack.",
  },
];

export default function ConnectionsPage() {
  const [connections, setConnections] = useState<Connection[]>([]);
  const [loading, setLoading] = useState(true);

  async function loadConnections() {
    const response = await fetch(`${API_URL}/connections`);

    if (!response.ok) {
      setLoading(false);
      return;
    }

    const data = await response.json();
    setConnections(data);
    setLoading(false);
  }

  useEffect(() => {
    loadConnections();
  }, []);

  function getConnection(connectorId: string) {
    return connections.find(
      (connection) =>
        connection.connector_type === connectorId,
    );
  }

  return (
    <main className="min-h-screen bg-gray-50 text-gray-900">
      <header className="border-b bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-8 py-5">
          <div>
            <h1 className="text-2xl font-semibold">
              Connections
            </h1>
            <p className="mt-1 text-sm text-gray-500">
              Connect the tools you use with AgenticAI.
            </p>
          </div>

          <a
            href="/"
            className="text-sm text-gray-500 hover:text-gray-900"
          >
            Back to workflows
          </a>
        </div>
      </header>

      <section className="mx-auto max-w-5xl px-8 py-10">
        {loading ? (
          <p className="text-sm text-gray-500">
            Loading connections...
          </p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {connectors.map((connector) => {
              const connection = getConnection(connector.id);
              const connected =
                connection?.status === "connected";

              return (
                <div
                  key={connector.id}
                  className="rounded-2xl border bg-white p-6 shadow-sm"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <h2 className="text-lg font-semibold">
                        {connector.name}
                      </h2>

                      <p className="mt-2 text-sm text-gray-500">
                        {connector.description}
                      </p>
                    </div>

                    <span
                      className={`rounded-full px-2.5 py-1 text-xs font-medium ${
                        connected
                          ? "bg-green-100 text-green-700"
                          : "bg-gray-100 text-gray-600"
                      }`}
                    >
                      {connected
                        ? "Connected"
                        : "Not connected"}
                    </span>
                  </div>

                  <div className="mt-6">
                    <button
                      disabled
                      className="rounded-lg border px-4 py-2 text-sm font-medium text-gray-400"
                    >
                      Connect {connector.name}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>
    </main>
  );
}
