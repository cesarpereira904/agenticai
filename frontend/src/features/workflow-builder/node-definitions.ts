export type FieldType =
  | "text"
  | "textarea"
  | "number"
  | "select"
  | "toggle"
  | "connection-picker"
  | "data-picker";

export type ConfigField = {
  key: string;
  label: string;
  type: FieldType;
  description?: string;
  placeholder?: string;
  min?: number;
  max?: number;
  step?: number;
  options?: Array<{ label: string; value: string }>;
  connectionType?: "provider" | "connector";
};

export type NodeDefinition = {
  type: string;
  label: string;
  description: string;
  category: "Triggers" | "AI" | "Logic" | "Data";
  icon: string;
  defaultConfiguration: Record<string, unknown>;
  configurationSchema: ConfigField[];
  input: string;
  output: string;
};

export const nodeDefinitions: NodeDefinition[] = [
  {
    type: "trigger",
    label: "Trigger",
    description: "Starts the workflow manually or on a schedule.",
    category: "Triggers",
    icon: "TR",
    defaultConfiguration: { trigger_type: "manual" },
    configurationSchema: [
      {
        key: "trigger_type",
        label: "Start mode",
        type: "select",
        description: "Manual runs work today. Schedule is stored for the next connector slice.",
        options: [
          { label: "Manual", value: "manual" },
          { label: "Schedule", value: "schedule" },
          { label: "Webhook", value: "webhook" },
        ],
      },
    ],
    input: "Optional run input",
    output: "The input provided when the workflow runs",
  },
  {
    type: "llm",
    label: "Local LLM",
    description: "Sends the previous node output to a selected local or hosted model.",
    category: "AI",
    icon: "AI",
    defaultConfiguration: {
      provider_id: "",
      system_prompt: "",
      user_prompt: "{input}",
      temperature: 0,
      max_tokens: 1024,
    },
    configurationSchema: [
      { key: "provider_id", label: "Model provider", type: "connection-picker", connectionType: "provider", description: "Choose the model configured in Providers." },
      { key: "system_prompt", label: "System instructions", type: "textarea", placeholder: "You are a concise assistant." },
      { key: "user_prompt", label: "Prompt", type: "textarea", placeholder: "Summarize this: {input}", description: "Use {input} to insert the previous node output." },
      { key: "temperature", label: "Temperature", type: "number", min: 0, max: 2, step: 0.1, description: "Lower values are more consistent." },
      { key: "max_tokens", label: "Max output tokens", type: "number", min: 1, step: 1 },
      { key: "input_mapping", label: "Data mapping", type: "data-picker", description: "This node receives the complete output of its previous node." },
    ],
    input: "Previous node output, available as {input}",
    output: "{ text: string }",
  },
  {
    type: "agent",
    label: "AI Agent",
    description: "Uses a model to process input, optionally retaining conversation context.",
    category: "AI",
    icon: "AG",
    defaultConfiguration: { provider_id: "", prompt: "Process the input.", memory_enabled: true, conversation_id: "default" },
    configurationSchema: [
      { key: "provider_id", label: "Model provider", type: "connection-picker", connectionType: "provider" },
      { key: "prompt", label: "Instructions", type: "textarea", placeholder: "Review the input and return the important points." },
      { key: "memory_enabled", label: "Enable conversation memory", type: "toggle", description: "Store and reuse messages for this conversation." },
      { key: "conversation_id", label: "Conversation ID", type: "text", placeholder: "default", description: "Messages with the same ID share memory." },
    ],
    input: "Previous node output",
    output: "Model response text",
  },
  {
    type: "condition",
    label: "Condition",
    description: "Routes work based on a true or false result.",
    category: "Logic",
    icon: "IF",
    defaultConfiguration: {},
    configurationSchema: [],
    input: "Any value",
    output: "true or false",
  },
  {
    type: "loop",
    label: "Loop",
    description: "Repeats over a collection of values.",
    category: "Logic",
    icon: "LP",
    defaultConfiguration: {},
    configurationSchema: [],
    input: "A collection",
    output: "Loop result",
  },
  {
    type: "gmail",
    label: "Get emails",
    description: "Reads emails from a connected Gmail account.",
    category: "Data",
    icon: "GM",
    defaultConfiguration: {
      connection_id: "",
      time_range: "today",
      max_emails: 20,
    },
    configurationSchema: [
      {
        key: "connection_id",
        label: "Gmail account",
        type: "connection-picker",
        connectionType: "connector",
        description: "Choose the Gmail account AgenticAI should read.",
      },
      {
        key: "time_range",
        label: "Emails from",
        type: "select",
        options: [
          { label: "Today", value: "today" },
          { label: "Last 24 hours", value: "last_24_hours" },
        ],
      },
      {
        key: "max_emails",
        label: "Maximum emails",
        type: "number",
        min: 1,
        max: 100,
        step: 1,
        description: "Maximum number of emails to retrieve.",
      },
    ],
    input: "Optional upstream input",
    output: "{ emails: Email[], count: number }",
  },
  {
    type: "set",
    label: "Set value",
    description: "Creates a fixed value for the next node.",
    category: "Data",
    icon: "FX",
    defaultConfiguration: { value: "" },
    configurationSchema: [
      { key: "value", label: "Value", type: "textarea", placeholder: "Enter a value for the next node." },
    ],
    input: "None",
    output: "Configured value",
  },
  {
    type: "log",
    label: "Log",
    description: "Writes the previous output to the workflow log.",
    category: "Data",
    icon: "LG",
    defaultConfiguration: {},
    configurationSchema: [],
    input: "Previous node output",
    output: "Passes input through",
  },
];

export const definitionByType = Object.fromEntries(
  nodeDefinitions.map((definition) => [definition.type, definition]),
) as Record<string, NodeDefinition>;

export const nodeCategories = ["Triggers", "AI", "Logic", "Data"] as const;
