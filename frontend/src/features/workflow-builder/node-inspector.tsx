"use client";

import type { ChangeEvent } from "react";
import type { NodeDefinition } from "./node-definitions";

type Provider = { id: number; name: string; provider_type: string };

export function NodeInspector({
  definition,
  configuration,
  providers,
  onChange,
}: {
  definition: NodeDefinition;
  configuration: Record<string, unknown>;
  providers: Provider[];
  onChange: (key: string, value: unknown) => void;
}) {
  return (
    <div className="inspector">
      <div className="inspector__heading">
        <span className="workflow-node__icon">{definition.icon}</span>
        <div><h2>{definition.label}</h2><p>{definition.description}</p></div>
      </div>
      <div className="inspector__io"><span>Input: {definition.input}</span><span>Output: {definition.output}</span></div>
      {definition.configurationSchema.length === 0 ? (
        <p className="inspector__empty">This node has no settings yet.</p>
      ) : definition.configurationSchema.map((field) => {
        const value = configuration[field.key];
        const id = `field-${field.key}`;
        if (field.type === "connection-picker") return <label className="inspector__field" key={field.key} htmlFor={id}><b>{field.label}</b><select id={id} value={String(value || "")} onChange={(event) => onChange(field.key, event.target.value ? Number(event.target.value) : "")}><option value="">Select a provider</option>{providers.map((provider) => <option key={provider.id} value={provider.id}>{provider.name} ({provider.provider_type})</option>)}</select>{field.description && <small>{field.description}</small>}</label>;
        if (field.type === "data-picker") return <div className="inspector__field" key={field.key}><b>{field.label}</b><div className="inspector__placeholder">Previous node output is available as <code>{"{input}"}</code>.</div><small>{field.description}</small></div>;
        if (field.type === "toggle") return <label className="inspector__toggle" key={field.key}><input type="checkbox" checked={Boolean(value)} onChange={(event) => onChange(field.key, event.target.checked)} /><span><b>{field.label}</b>{field.description && <small>{field.description}</small>}</span></label>;
        const common = { id, value: String(value ?? ""), placeholder: field.placeholder, onChange: (event: ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => onChange(field.key, field.type === "number" ? Number(event.target.value) : event.target.value) };
        return <label className="inspector__field" key={field.key} htmlFor={id}><b>{field.label}</b>{field.type === "textarea" ? <textarea {...common} /> : <input {...common} type={field.type} min={field.min} max={field.max} step={field.step} />}{field.description && <small>{field.description}</small>}</label>;
      })}
      <p className="inspector__notice">Changes are staged in this workflow. Select Save workflow to persist them.</p>
    </div>
  );
}
