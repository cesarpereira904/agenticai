from collections import defaultdict, deque

from app.execution.nodes.gmail import execute_gmail_node


class WorkflowEngine:

    def __init__(self, definition: dict):
        self.definition = definition
        self.nodes = {
            node["id"]: node
            for node in definition.get("nodes", [])
        }
        self.edges = definition.get("edges", [])

    def validate(self):
        if not self.nodes:
            raise ValueError("Workflow has no nodes")

        for edge in self.edges:
            if edge["source"] not in self.nodes:
                raise ValueError(
                    f"Unknown source node: {edge['source']}"
                )
            if edge["target"] not in self.nodes:
                raise ValueError(
                    f"Unknown target node: {edge['target']}"
                )

        return True

    def execution_order(self):
        incoming = defaultdict(int)
        outgoing = defaultdict(list)

        for node_id in self.nodes:
            incoming[node_id] = 0

        for edge in self.edges:
            outgoing[edge["source"]].append(edge["target"])
            incoming[edge["target"]] += 1

        queue = deque(
            node_id
            for node_id, count in incoming.items()
            if count == 0
        )

        order = []

        while queue:
            node_id = queue.popleft()
            order.append(node_id)

            for target in outgoing[node_id]:
                incoming[target] -= 1
                if incoming[target] == 0:
                    queue.append(target)

        if len(order) != len(self.nodes):
            raise ValueError("Workflow contains a cycle")

        return order

    def plan(self):
        self.validate()

        return [
            self.nodes[node_id]
            for node_id in self.execution_order()
        ]

    def get_inputs(self, node_id, results):
        inputs = []

        for edge in self.edges:
            if edge["target"] == node_id:
                source_result = results.get(edge["source"])

                if source_result:
                    inputs.append(source_result["output"])

        if len(inputs) == 1:
            return inputs[0]

        return inputs

    def get_outgoing_edges(self, node_id):
        return [
            edge
            for edge in self.edges
            if edge["source"] == node_id
        ]

    def execute(
        self,
        input_data=None,
        db=None,
        workflow_id=None,
        conversation_id=None,
    ):
        self.validate()

        results = {}
        skipped = set()

        queue = deque(
            node_id
            for node_id in self.nodes
            if not any(
                edge["target"] == node_id
                for edge in self.edges
            )
        )

        while queue:
            node_id = queue.popleft()

            if node_id in skipped:
                continue

            node = self.nodes[node_id]
            node_type = node.get("type")
            configuration = node.get("configuration", {})
            node_input = self.get_inputs(node_id, results)

            if not any(
                edge["target"] == node_id
                for edge in self.edges
            ):
                node_input = input_data

            if node_type == "trigger":
                output = input_data

            elif node_type == "llm":
                from app.execution.nodes.llm import execute_llm_node

                output = execute_llm_node(
                    configuration=configuration,
                    input_data=node_input,
                    db=db,
                )

            elif node_type == "gmail":
                output = execute_gmail_node(
                    configuration=configuration,
                    db=db,
                )

            elif node_type == "set":
                output = configuration.get("value")

            elif node_type == "loop":
                from app.execution.nodes.loop import execute_loop_node

                output = execute_loop_node(
                    configuration=configuration,
                    input_data=node_input,
                )

                results[node_id] = {
                    "status": "completed",
                    "output": output,
                }

            elif node_type == "log":
                output = node_input
                print(f"[WORKFLOW:{node_id}] {output}")

            elif node_type == "condition":
                from app.execution.nodes.condition import execute_condition_node

                output = execute_condition_node(
                    configuration=configuration,
                    input_data=node_input,
                )

            elif node_type == "agent":
                from app.execution.nodes.agent import execute_agent_node

                output = execute_agent_node(
                    configuration=configuration,
                    input_data=node_input,
                    db=db,
                    workflow_id=workflow_id,
                    conversation_id=conversation_id,
                )

            else:
                results[node_id] = {
                    "status": "pending",
                    "output": None,
                    "message": (
                        f"Node type '{node_type}' "
                        "is not implemented yet."
                    ),
                }
                continue

            results[node_id] = {
                "status": "completed",
                "output": output,
            }

            outgoing = self.get_outgoing_edges(node_id)

            for edge in outgoing:
                target = edge["target"]

                if node_type == "condition":
                    branch = edge.get("configuration", {}).get("branch")

                    if branch == "true" and output is not True:
                        skipped.add(target)
                        continue

                    if branch == "false" and output is not False:
                        skipped.add(target)
                        continue

                if target not in skipped:
                    queue.append(target)

        return results