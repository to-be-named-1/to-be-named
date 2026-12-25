import type { Edge, Node } from "@xyflow/react";
import { parse } from "yaml";
import catalogJson from "../fake/node-types.json";
import runJson from "../fake/runs/latest.json";
import layoutText from "../fake/workflows/daily_orders.layout.yaml?raw";
import workflowText from "../fake/workflows/daily_orders.yaml?raw";

export type Port = { type: string };
export type ParamSpec = { type: string; enum?: string[]; default?: unknown };
export type NodeType = {
  title: string;
  category: string;
  inputs: Record<string, Port>;
  outputs: Record<string, Port>;
  params: Record<string, ParamSpec>;
  values?: Record<string, Port>;
};
export type WorkflowNode = {
  type: string;
  inputs?: Record<string, string>;
  after?: string[];
  params?: Record<string, unknown>;
};
export type Workflow = { title?: string; schedule?: string; nodes?: Record<string, WorkflowNode> };
export type NodeRun = {
  status: "succeeded" | "cached" | "running" | "failed" | "pending";
  duration_s?: number;
  rows?: number;
  values?: Record<string, number>;
  error?: string;
};
export type StepData = { key: string; spec: WorkflowNode; nodeType: NodeType; run?: NodeRun; problems: string[] };

export const initialWorkflow = workflowText;
export const initialLayout = layoutText;
export const catalogText = JSON.stringify(catalogJson, null, 2);
export const runText = JSON.stringify(runJson, null, 2);
export const catalog = catalogJson.node_types as Record<string, NodeType>;
export const run = runJson as { run: number; status: string; nodes: Record<string, NodeRun> };

const unknownType: NodeType = { title: "unknown type", category: "unknown", inputs: {}, outputs: {}, params: {} };

export type Graph = { workflow: Workflow; nodes: Node<StepData>[]; edges: Edge[]; problems: string[] };

// Throws on YAML syntax errors; reference problems are reported, not thrown, so the canvas still draws.
export function buildGraph(wfText: string, layoutTextNow: string): Graph {
  const workflow = (parse(wfText) ?? {}) as Workflow;
  const layout = (parse(layoutTextNow) ?? {}) as { nodes?: Record<string, { x: number; y: number }> };
  const specs = workflow.nodes ?? {};
  const problems: string[] = [];
  const perNode: Record<string, string[]> = {};
  const flag = (key: string, msg: string) => {
    (perNode[key] ??= []).push(msg);
    problems.push(`${key}: ${msg}`);
  };

  const edges: Edge[] = [];
  for (const [key, spec] of Object.entries(specs)) {
    const nodeType = catalog[spec?.type];
    if (!nodeType) flag(key, `unknown type "${spec?.type}"`);
    for (const [input, ref] of Object.entries(spec?.inputs ?? {})) {
      const [source, output] = String(ref).split(".");
      if (nodeType && !(input in nodeType.inputs)) flag(key, `no input "${input}"`);
      if (!specs[source]) {
        flag(key, `input ${input} references missing node "${source}"`);
        continue;
      }
      if (!(output in (catalog[specs[source].type]?.outputs ?? {}))) flag(key, `"${source}" has no output "${output}"`);
      edges.push({ id: `${key}.${input}`, source, sourceHandle: output, target: key, targetHandle: input, label: output });
    }
    for (const source of spec?.after ?? []) {
      if (!specs[source]) {
        flag(key, `after references missing node "${source}"`);
        continue;
      }
      edges.push({
        id: `${source}~>${key}`,
        source,
        sourceHandle: "__after",
        target: key,
        targetHandle: "__after",
        animated: true,
        style: { strokeDasharray: "4 4" },
        label: "after",
      });
    }
  }

  const nodes: Node<StepData>[] = Object.entries(specs).map(([key, spec], i) => ({
    id: key,
    type: "step",
    position: layout.nodes?.[key] ?? { x: 40 * i, y: 320 + 40 * i },
    data: {
      key,
      spec: spec ?? { type: "" },
      nodeType: catalog[spec?.type] ?? unknownType,
      run: run.nodes[key],
      problems: perNode[key] ?? [],
    },
  }));
  return { workflow, nodes, edges, problems };
}
