import { Handle, Position, type NodeProps } from "@xyflow/react";
import { definitionByType } from "./node-definitions";

export function WorkflowNode({ data, selected }: NodeProps) {
  const definition = definitionByType[String(data.nodeType)] || definitionByType.trigger;
  const status = String(data.status || "idle");

  return (
    <div className={`workflow-node workflow-node--${definition.category.toLowerCase()} ${selected ? "workflow-node--selected" : ""}`}>
      {definition.type !== "trigger" && <Handle type="target" position={Position.Left} className="workflow-handle" />}
      <div className="workflow-node__icon">{definition.icon}</div>
      <div>
        <strong>{definition.label}</strong>
        <span>{definition.description}</span>
      </div>
      {status !== "idle" && <i className={`workflow-node__status workflow-node__status--${status}`}>{status}</i>}
      <Handle type="source" position={Position.Right} className="workflow-handle" />
    </div>
  );
}
