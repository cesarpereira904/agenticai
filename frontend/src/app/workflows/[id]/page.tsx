"use client";

import { useEffect, useState, type DragEvent } from "react";
import { ReactFlow, Background, Controls, MiniMap, addEdge, useEdgesState, useNodesState, type Connection, type Edge, type Node } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { NodeInspector } from "../../../features/workflow-builder/node-inspector";
import { definitionByType, nodeCategories, nodeDefinitions } from "../../../features/workflow-builder/node-definitions";
import { WorkflowNode } from "../../../features/workflow-builder/workflow-node";

const API_URL = "/api/backend";
const flowNodeTypes = { workflow: WorkflowNode };
type Workflow = { id: number; name: string; description: string | null; active: boolean };
type Provider = { id: number; name: string; provider_type: string };
type GraphResponse = { nodes: Array<{ id: string; type: string; configuration: Record<string, unknown>; position: { x: number; y: number } }>; edges: Array<{ source: string; target: string; configuration: Record<string, unknown> }> };
type Execution = { success: boolean; error?: string; results?: Record<string, { status: string; output: unknown; message?: string }> };

function preview(value: unknown) {
  if (value && typeof value === "object" && "text" in value) return String((value as { text: unknown }).text);
  if (typeof value === "string") return value;
  return JSON.stringify(value, null, 2);
}

export default function WorkflowEditor({ params }: { params: Promise<{ id: string }> }) {
  const [workflow, setWorkflow] = useState<Workflow | null>(null);
  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);
  const [providers, setProviders] = useState<Provider[]>([]);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [executionInput, setExecutionInput] = useState("");
  const [execution, setExecution] = useState<Execution | null>(null);
  const [showDebug, setShowDebug] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [running, setRunning] = useState(false);
  const [notice, setNotice] = useState("");

  useEffect(() => {
    async function load() {
      const { id } = await params;
      const [workflowResponse, graphResponse, providersResponse] = await Promise.all([fetch(`${API_URL}/workflows/${id}`), fetch(`${API_URL}/workflows/${id}/graph`), fetch(`${API_URL}/providers`)]);
      if (!workflowResponse.ok || !graphResponse.ok) { setLoading(false); return; }
      const graph: GraphResponse = await graphResponse.json();
      setWorkflow(await workflowResponse.json()); setProviders(await providersResponse.json());
      setNodes(graph.nodes.map((node) => ({ id: node.id, type: "workflow", position: node.position, data: { nodeType: node.type, ...node.configuration, status: "idle" } })));
      setEdges(graph.edges.map((edge, index) => ({ id: `edge-${index}`, source: edge.source, target: edge.target })));
      setLoading(false);
    }
    load();
  }, [params, setEdges, setNodes]);

  const selectedNode = nodes.find((node) => node.id === selectedNodeId) || null;
  const selectedDefinition = selectedNode ? definitionByType[String(selectedNode.data.nodeType)] : null;

  function updateSelectedConfiguration(key: string, value: unknown) {
    if (!selectedNodeId) return;
    setNodes((current) => current.map((node) => node.id === selectedNodeId ? { ...node, data: { ...node.data, [key]: value } } : node));
  }

  function addNode(type: string, position = { x: 260, y: 180 }) {
    const definition = definitionByType[type];
    const node: Node = { id: `${type}-${Date.now()}`, type: "workflow", position, data: { nodeType: type, ...definition.defaultConfiguration, status: "idle" } };
    setNodes((current) => [...current, node]); setSelectedNodeId(node.id);
  }

  function onDragStart(event: DragEvent<HTMLButtonElement>, type: string) {
    event.dataTransfer.setData("application/agenticai-node", type); event.dataTransfer.effectAllowed = "move";
  }

  function onDrop(event: DragEvent<HTMLElement>) {
    event.preventDefault(); const type = event.dataTransfer.getData("application/agenticai-node");
    if (!definitionByType[type]) return;
    const bounds = event.currentTarget.getBoundingClientRect();
    addNode(type, { x: event.clientX - bounds.left, y: event.clientY - bounds.top });
  }

  async function saveWorkflow() {
    const { id } = await params; setSaving(true); setNotice("");
    const response = await fetch(`${API_URL}/workflows/${id}/graph`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({
      nodes: nodes.map((node) => { const { nodeType, status, ...configuration } = node.data; return { node_id: node.id, node_type: nodeType, configuration, position_x: node.position.x, position_y: node.position.y }; }),
      edges: edges.map((edge) => ({ source_node: edge.source, target_node: edge.target, configuration: {} })),
    }) });
    setSaving(false); setNotice(response.ok ? "Saved" : "Could not save workflow");
  }

  async function runWorkflow() {
    const { id } = await params; setRunning(true); setExecution(null); setShowDebug(false);
    setNodes((current) => current.map((node) => ({ ...node, data: { ...node.data, status: "running" } })));
    try {
      const response = await fetch(`${API_URL}/workflows/${id}/execute`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ input: executionInput }) });
      const result: Execution = await response.json(); setExecution(result);
      setNodes((current) => current.map((node) => ({ ...node, data: { ...node.data, status: result.success ? result.results?.[node.id]?.status || "idle" : "error" } })));
    } catch {
      setExecution({ success: false, error: "The workflow could not be started." }); setNodes((current) => current.map((node) => ({ ...node, data: { ...node.data, status: "error" } })));
    } finally { setRunning(false); }
  }

  const completedResults = execution?.results ? Object.values(execution.results).filter((result) => result.status === "completed") : [];
  const output = completedResults.at(-1)?.output;
  if (loading) return <main className="builder-loading">Loading workflow builder...</main>;
  if (!workflow) return <main className="builder-loading">Workflow not found.</main>;

  return <main className="builder-shell">
    <header className="builder-header"><div><a href="/">AgenticAI</a><span> / </span><strong>{workflow.name}</strong><p>{workflow.description || "Build an automation by connecting steps."}</p></div><div><button className="button button--secondary" onClick={saveWorkflow} disabled={saving}>{saving ? "Saving..." : notice || "Save workflow"}</button><button className="button" onClick={runWorkflow} disabled={running || nodes.length === 0}>{running ? "Running..." : "Run workflow"}</button></div></header>
    <div className="builder-layout">
      <aside className="node-palette"><div><h2>Build your workflow</h2><p>Drag a step onto the canvas, then connect its handles.</p></div>{nodeCategories.map((category) => <section key={category}><h3>{category}</h3>{nodeDefinitions.filter((node) => node.category === category).map((definition) => <button key={definition.type} draggable onDragStart={(event) => onDragStart(event, definition.type)} onClick={() => addNode(definition.type)} className={`palette-node palette-node--${category.toLowerCase()}`}><span>{definition.icon}</span><div><b>{definition.label}</b><small>{definition.description}</small></div></button>)}</section>)}</aside>
      <section className="canvas" onDragOver={(event) => event.preventDefault()} onDrop={onDrop}>
        {nodes.length === 0 && <div className="canvas-empty"><span>01</span><h2>Start with a Trigger</h2><p>Add a Trigger, then connect it to an AI Agent or Local LLM. Use the input box on the right to test the workflow.</p><button className="button" onClick={() => addNode("trigger", { x: 200, y: 180 })}>Add Trigger</button></div>}
        <ReactFlow nodes={nodes} edges={edges} nodeTypes={flowNodeTypes} onNodesChange={onNodesChange} onEdgesChange={onEdgesChange} onConnect={(connection: Connection) => setEdges((current) => addEdge(connection, current))} onNodeClick={(_, node) => setSelectedNodeId(node.id)} onPaneClick={() => setSelectedNodeId(null)} fitView><Background gap={20} size={1} /><Controls /><MiniMap /></ReactFlow>
      </section>
      <aside className="builder-inspector"><section className="run-input"><h2>Test input</h2><textarea value={executionInput} onChange={(event) => setExecutionInput(event.target.value)} placeholder="Type input for a manual run..." /><small>This becomes the Trigger output.</small></section>{selectedNode && selectedDefinition ? <NodeInspector definition={selectedDefinition} configuration={selectedNode.data} providers={providers} onChange={updateSelectedConfiguration} /> : <div className="inspector-placeholder"><h2>Select a step</h2><p>Choose a node to understand its inputs, outputs, and settings.</p></div>}</aside>
    </div>
    <section className="execution-panel"><div className="execution-panel__head"><div><h2>Execution</h2><p>{running ? "Running each step..." : execution ? execution.success ? "Workflow completed" : "Workflow needs attention" : "Run the workflow to see each step's output."}</p></div>{execution && <button className="link-button" onClick={() => setShowDebug((current) => !current)}>{showDebug ? "Hide debug data" : "Show debug data"}</button>}</div><div className="execution-panel__body">{running ? <span className="execution-state">Running workflow...</span> : execution?.error ? <div className="execution-error">{execution.error}</div> : execution ? <><div className="output-preview"><b>Latest output</b><pre>{preview(output)}</pre></div>{showDebug && <pre className="debug-output">{JSON.stringify(execution, null, 2)}</pre>}</> : <span className="execution-state">No execution yet.</span>}</div></section>
  </main>;
}
