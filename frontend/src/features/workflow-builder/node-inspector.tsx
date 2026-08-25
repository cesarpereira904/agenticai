"use client";

import { ChangeEvent, useEffect, useState } from "react";
import type { NodeDefinition } from "./node-definitions";

type Provider = {
  id: number;
  name: string;
  provider_type: string;
};

type Connection = {
  id: number;
  connector_type: string;
  display_name: string;
  status: string;
  metadata?: Record<string, unknown>;
};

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
  const [connections, setConnections] = useState<Connection[]>([]);

  useEffect(() => {
    const needsConnections = definition.configurationSchema.some(
      (field) =>
        field.type === "connection-picker" &&
        field.connectionType === "connector",
    );

    if (!needsConnections) return;

    fetch("/api/backend/connections")
      .then((response) => {
        if (!response.ok) throw new Error("Failed to load connections");
        return response.json();
      })
      .then((data) => setConnections(Array.isArray(data) ? data : []))
      .catch(() => setConnections([]));
  }, [definition]);

  return (
    <div className="inspector">
      <div className="inspector__heading">
        <span className="workflow-node__icon">{definition.icon}</span>
        <div>
          <h2>{definition.label}</h2>
          <p>{definition.description}</p>
        </div>
      </div>

      <div className="inspector__io">
        <span>Input: {definition.input}</span>
        <span>Output: {definition.output}</span>
      </div>

      {definition.configurationSchema.length === 0 ? (
        <p className="inspector__empty">This node has no settings yet.</p>
      ) : (
        definition.configurationSchema.map((field) => {
          const value = configuration[field.key];
          const id = `field-${field.key}`;

          if (field.type === "connection-picker") {
            const isConnector = field.connectionType === "connector";

            const availableConnections = connections.filter(
              (connection) =>
                connection.status === "connected" &&
                connection.connector_type === "gmail",
            );

            return (
              <label
                className="inspector__field"
                key={field.key}
                htmlFor={id}
              >
                <b>{field.label}</b>

                {isConnector ? (
                  <>
                    <select
                      id={id}
                      value={String(value || "")}
                      onChange={(event) =>
                        onChange(
                          field.key,
                          event.target.value
                            ? Number(event.target.value)
                            : "",
                        )
                      }
                    >
                      <option value="">Select a Gmail account</option>

                      {availableConnections.map((connection) => (
                        <option
                          key={connection.id}
                          value={connection.id}
                        >
                          {connection.display_name}
                        </option>
                      ))}
                    </select>

                    {availableConnections.length === 0 && (
                      <small>
                        No Gmail account is connected yet. Connect Gmail from
                        the Connections page first.
                      </small>
                    )}
                  </>
                ) : (
                  <select
                    id={id}
                    value={String(value || "")}
                    onChange={(event) =>
                      onChange(
                        field.key,
                        event.target.value
                          ? Number(event.target.value)
                          : "",
                      )
                    }
                  >
                    <option value="">Select a provider</option>

                    {providers.map((provider) => (
                      <option key={provider.id} value={provider.id}>
                        {provider.name} ({provider.provider_type})
                      </option>
                    ))}
                  </select>
                )}

                {field.description && <small>{field.description}</small>}
              </label>
            );
          }

          if (field.type === "data-picker") {
            return (
              <div className="inspector__field" key={field.key}>
                <b>{field.label}</b>
                <div className="inspector__placeholder">
                  Previous node output is available as{" "}
                  <code>{"{input}"}</code>.
                </div>
                {field.description && <small>{field.description}</small>}
              </div>
            );
          }

          if (field.type === "toggle") {
            return (
              <label className="inspector__toggle" key={field.key}>
                <input
                  type="checkbox"
                  checked={Boolean(value)}
                  onChange={(event) =>
                    onChange(field.key, event.target.checked)
                  }
                />
                <span>
                  <b>{field.label}</b>
                  {field.description && <small>{field.description}</small>}
                </span>
              </label>
            );
          }

          const common = {
            id,
            value: String(value ?? ""),
            placeholder: field.placeholder,
            onChange: (
              event: ChangeEvent<
                HTMLInputElement | HTMLTextAreaElement
              >,
            ) =>
              onChange(
                field.key,
                field.type === "number"
                  ? Number(event.target.value)
                  : event.target.value,
              ),
          };

          return (
            <label
              className="inspector__field"
              key={field.key}
              htmlFor={id}
            >
              <b>{field.label}</b>

              {field.type === "textarea" ? (
                <textarea {...common} />
              ) : field.type === "select" ? (
                <select
                  id={id}
                  value={String(value ?? "")}
                  onChange={(event) =>
                    onChange(field.key, event.target.value)
                  }
                >
                  {field.options?.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  {...common}
                  type={field.type}
                  min={field.min}
                  max={field.max}
                  step={field.step}
                />
              )}

              {field.description && <small>{field.description}</small>}
            </label>
          );
        })
      )}

      <p className="inspector__notice">
        Changes are staged in this workflow. Select Save workflow to persist
        them.
      </p>
    </div>
  );
}
