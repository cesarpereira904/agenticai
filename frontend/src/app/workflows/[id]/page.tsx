"use client";

import { useEffect, useState } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  addEdge,
  type Node,
  type Edge,
  type Connection,
  type DragEvent,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";

type Workflow = {
  id: number;
  name: string;
  description: string | null;
  active: boolean;
};

type GraphResponse = {
  nodes: Array<{
    id: string;
    type: string;
    configuration: Record<string, unknown>;
    position: {
      x: number;
      y: number;
    };
  }>;
  edges: Array<{
    source: string;
    target: string;
    configuration: Record<string, unknown>;
  }>;
};

const API_URL = "/api/backend";

const nodeTypes = [
  "Trigger",
  "AI Agent",
  "LLM",
  "Condition",
  "Loop",
  "HTTP",
  "Browser",
  "Database",
  "Set",
  "Log",
];

function toNodeType(label: string) {
  return label
    .toLowerCase()
    .replace("ai agent", "agent")
    .replace(" ", "_");
}

export default function WorkflowEditor({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const [workflow, setWorkflow] = useState<Workflow | null>(null);
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [loading, setLoading] = useState(true);
  const [selectedNode, setSelectedNode] = useState<Node | null>(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [running, setRunning] = useState(false);
  const [executionResult, setExecutionResult] = useState<unknown>(null);
  const [executionInput, setExecutionInput] = useState("");
  const [showExecution, setShowExecution] = useState(false);
  const [nodePrompt, setNodePrompt] = useState("");
  const [providerId, setProviderId] = useState("");
  const [memoryEnabled, setMemoryEnabled] = useState(true);
  const [conversationId, setConversationId] = useState("default");
  const [triggerType, setTriggerType] = useState("manual");
  const [providers, setProviders] = useState<
    Array<{ id: number; name: string; provider_type: string }>
  >([]);

  useEffect(() => {
    async function load() {
      const { id } = await params;

      const [workflowResponse, graphResponse, providersResponse] =
        await Promise.all([
          fetch(`${API_URL}/workflows/${id}`),
          fetch(`${API_URL}/workflows/${id}/graph`),
          fetch(`${API_URL}/providers`),
        ]);

      const workflowData = await workflowResponse.json();
      const graphData: GraphResponse = await graphResponse.json();
      const providersData = await providersResponse.json();

      setWorkflow(workflowData);
      setProviders(providersData);

      setNodes(
        graphData.nodes.map((node) => ({
          id: node.id,
          type: "default",
          position: node.position,
          data: {
            label: node.type,
            ...node.configuration,
          },
        })),
      );

      setEdges(
        graphData.edges.map((edge, index) => ({
          id: `edge-${index}`,
          source: edge.source,
          target: edge.target,
        })),
      );

      setLoading(false);
    }

    load();
  }, [params, setNodes, setEdges]);

  function onConnect(connection: Connection) {
    setEdges((currentEdges) =>
      addEdge(connection, currentEdges),
    );
  }

  async function runWorkflow() {
    const { id } = await params;

    setRunning(true);
    setExecutionResult(null);
    setShowExecution(true);

    const response = await fetch(
      `${API_URL}/workflows/${id}/execute`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          input: executionInput,
        }),
      },
    );

    const result = await response.json();

    setExecutionResult(result);
    setRunning(false);
  }

  async function saveWorkflow() {
    const { id } = await params;

    setSaving(true);
    setSaved(false);

    await fetch(`${API_URL}/workflows/${id}/graph`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        nodes: nodes.map((node) => ({
          node_id: node.id,
          node_type: toNodeType(String(node.data.label)),
          configuration: {
            provider_id: node.data.provider_id
              ? Number(node.data.provider_id)
              : undefined,
            prompt: node.data.prompt || undefined,
          },
          position_x: node.position.x,
          position_y: node.position.y,
        })),
        edges: edges.map((edge) => ({
          source_node: edge.source,
          target_node: edge.target,
          configuration: {},
        })),
      }),
    });

    setSaving(false);
    setSaved(true);

    setTimeout(() => setSaved(false), 2000);
  }

  function onDragStart(
    event: DragEvent<HTMLDivElement>,
    nodeLabel: string,
  ) {
    event.dataTransfer.setData(
      "application/agenticai-node",
      nodeLabel,
    );
    event.dataTransfer.effectAllowed = "move";
  }

  function onDragOver(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    event.dataTransfer.dropEffect = "move";
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();

    const nodeLabel = event.dataTransfer.getData(
      "application/agenticai-node",
    );

    if (!nodeLabel) {
      return;
    }

    const bounds = event.currentTarget.getBoundingClientRect();

    const position = {
      x: event.clientX - bounds.left,
      y: event.clientY - bounds.top,
    };

    const nodeType = toNodeType(nodeLabel);

    const newNode: Node = {
      id: `${nodeType}-${Date.now()}`,
      type: "default",
      position,
      data: {
        label: nodeLabel,
      },
    };

    setNodes((currentNodes) => [
      ...currentNodes,
      newNode,
    ]);

    setSelectedNode(newNode);
    setNodePrompt("");
    setProviderId("");
  }

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        Loading workflow...
      </main>
    );
  }

  if (!workflow) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        Workflow not found.
      </main>
    );
  }

  return (
    <main className="flex h-screen flex-col bg-gray-50">
      <header className="flex h-16 items-center justify-between border-b bg-white px-6">
        <div>
          <h1 className="font-semibold">{workflow.name}</h1>
          <p className="text-xs text-gray-500">
            {workflow.description || "No description"}
          </p>
        </div>

        <div className="flex gap-2">
          <button
            onClick={saveWorkflow}
            disabled={saving}
            className="rounded-lg border px-4 py-2 text-sm disabled:opacity-50"
          >
            {saving ? "Saving..." : saved ? "Saved" : "Save"}
          </button>

          <button
            onClick={runWorkflow}
            disabled={running}
            className="rounded-lg bg-black px-4 py-2 text-sm text-white disabled:opacity-50"
          >
            {running ? "Running..." : "Run"}
          </button>
        </div>
      </header>

      <div className="flex min-h-0 flex-1">
        <aside className="w-64 border-r bg-white p-4">
          <h2 className="mb-4 text-sm font-semibold">
            Nodes
          </h2>

          <div className="space-y-2">
            {nodeTypes.map((node) => (
              <div
                key={node}
                draggable
                onDragStart={(event) =>
                  onDragStart(event, node)
                }
                className="cursor-grab rounded-lg border bg-white p-3 text-sm shadow-sm active:cursor-grabbing"
              >
                {node}
              </div>
            ))}
          </div>
        </aside>

        <section
          className="min-w-0 flex-1"
          onDragOver={onDragOver}
          onDrop={onDrop}
        >
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onNodeClick={(_, node) => {
              setSelectedNode(node);
              setNodePrompt(
                String(node.data.prompt || ""),
              );
              setProviderId(
                String(node.data.provider_id || ""),
              );
              setTriggerType(
                String(node.data.trigger_type || "manual"),
              );
            }}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            fitView
          >
            <Background />
            <Controls />
            <MiniMap />
          </ReactFlow>
        </section>

        <aside className="w-72 border-l bg-white p-4">
          <h2 className="text-sm font-semibold">
            Configuration
          </h2>

          <div className="mt-6">
            <label className="text-xs font-medium text-gray-500">
              Execution input
            </label>

            <textarea
              value={executionInput}
              onChange={(event) =>
                setExecutionInput(event.target.value)
              }
              className="mt-1 h-28 w-full rounded-lg border p-2 text-sm"
              placeholder="Enter workflow input..."
            />
          </div>

          {!selectedNode ? (
            <p className="mt-2 text-sm text-gray-500">
              Select a node to configure it.
            </p>
          ) : (
            <div className="mt-4 space-y-4">
              <div>
                <label className="text-xs font-medium text-gray-500">
                  Node
                </label>
                <div className="mt-1 rounded-lg border bg-gray-50 p-2 text-sm">
                  {String(selectedNode.data.label)}
                </div>
              </div>

              <div>
                <label className="text-xs font-medium text-gray-500">
                  Node ID
                </label>
                <div className="mt-1 rounded-lg border bg-gray-50 p-2 text-sm">
                  {selectedNode.id}
                </div>
              </div>

              {toNodeType(String(selectedNode.data.label)) === "trigger" && (
                <div className="space-y-4">
                  <div>
                    <label className="text-xs font-medium text-gray-500">
                      Trigger type
                    </label>

                    <select
                      value={triggerType}
                      onChange={(event) =>
                        setTriggerType(event.target.value)
                      }
                      className="mt-1 w-full rounded-lg border p-2 text-sm"
                    >
                      <option value="manual">Manual</option>
                      <option value="schedule">Schedule</option>
                      <option value="webhook">Webhook</option>
                    </select>
                  </div>

                  <button
                    onClick={() => {
                      setNodes((currentNodes) =>
                        currentNodes.map((node) =>
                          node.id === selectedNode.id
                            ? {
                                ...node,
                                data: {
                                  ...node.data,
                                  trigger_type: triggerType,
                                },
                              }
                            : node,
                        ),
                      );

                      setSelectedNode((current) =>
                        current
                          ? {
                              ...current,
                              data: {
                                ...current.data,
                                trigger_type: triggerType,
                              },
                            }
                          : current,
                      );
                    }}
                    className="w-full rounded-lg bg-black px-4 py-2 text-sm text-white"
                  >
                    Apply
                  </button>
                </div>
              )}

              {toNodeType(String(selectedNode.data.label)) === "agent" && (
                <>
                  <div>
                    <label className="text-xs font-medium text-gray-500">
                      Provider ID
                    </label>

                    <select
                      value={providerId}
                      onChange={(event) =>
                        setProviderId(event.target.value)
                      }
                      className="mt-1 w-full rounded-lg border p-2 text-sm"
                    >
                      <option value="">Select a provider</option>
                      {providers.map((provider) => (
                        <option
                          key={provider.id}
                          value={provider.id}
                        >
                          {provider.name} ({provider.provider_type})
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="flex items-center gap-2 text-sm">
                      <input
                        type="checkbox"
                        checked={memoryEnabled}
                        onChange={(event) =>
                          setMemoryEnabled(event.target.checked)
                        }
                      />
                      Enable memory
                    </label>
                  </div>

                  {memoryEnabled && (
                    <div>
                      <label className="text-xs font-medium text-gray-500">
                        Conversation ID
                      </label>

                      <input
                        value={conversationId}
                        onChange={(event) =>
                          setConversationId(event.target.value)
                        }
                        className="mt-1 w-full rounded-lg border p-2 text-sm"
                        placeholder="default"
                      />
                    </div>
                  )}

                  <div>
                    <label className="text-xs font-medium text-gray-500">
                      Prompt
                    </label>

                    <textarea
                      value={nodePrompt}
                      onChange={(event) =>
                        setNodePrompt(event.target.value)
                      }
                      className="mt-1 h-32 w-full rounded-lg border p-2 text-sm"
                      placeholder="Enter the agent instructions..."
                    />
                  </div>

                  <button
                    onClick={() => {
                      setNodes((currentNodes) =>
                        currentNodes.map((node) =>
                          node.id === selectedNode.id
                            ? {
                                ...node,
                                data: {
                                  ...node.data,
                                  provider_id: providerId,
                                  prompt: nodePrompt,
                                },
                              }
                            : node,
                        ),
                      );

                      setSelectedNode((current) =>
                        current
                          ? {
                              ...current,
                              data: {
                                ...current.data,
                                provider_id: providerId,
                                prompt: nodePrompt,
                                memory_enabled: memoryEnabled,
                                conversation_id: conversationId,
                              },
                            }
                          : current,
                      );
                    }}
                    className="w-full rounded-lg bg-black px-4 py-2 text-sm text-white"
                  >
                    Apply
                  </button>
                </>
              )}
            </div>
          )}


        </aside>
      </div>

      {showExecution && (
        <section className="h-64 border-t bg-white">
          <div className="flex items-center justify-between border-b px-5 py-3">
            <div>
              <h2 className="text-sm font-semibold">
                Execution
              </h2>
              <p className="text-xs text-gray-500">
                {running
                  ? "Workflow is running..."
                  : executionResult
                    ? "Execution completed"
                    : "Ready to run"}
              </p>
            </div>

            <button
              onClick={() => setShowExecution(false)}
              className="text-sm text-gray-500 hover:text-gray-900"
            >
              Close
            </button>
          </div>

          <div className="h-48 overflow-auto p-4">
            {running ? (
              <div className="text-sm text-gray-500">
                Running workflow...
              </div>
            ) : executionResult ? (
              <pre className="rounded-lg bg-gray-50 p-4 text-xs">
                {JSON.stringify(executionResult, null, 2)}
              </pre>
            ) : (
              <div className="text-sm text-gray-500">
                No execution yet.
              </div>
            )}
          </div>
        </section>
      )}
    </main>
  );
}
