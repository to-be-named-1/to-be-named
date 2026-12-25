// Canvas edits as rewrites of the YAML text. parseDocument keeps comments and formatting of untouched parts.
import { parse, parseDocument } from "yaml";
import type { Workflow } from "./model";

export const AFTER = "__after";

function edit(text: string, fn: (doc: ReturnType<typeof parseDocument>) => void): string {
  const doc = parseDocument(text);
  if (doc.errors.length) return text;
  try {
    fn(doc);
  } catch {
    // deleteIn throws when an intermediate key is already gone, e.g. an edge of a node deleted in the same gesture.
    return text;
  }
  return doc.toString({ flowCollectionPadding: false });
}

export function moveNode(layout: string, key: string, x: number, y: number): string {
  return edit(layout, (doc) => {
    doc.setIn(["nodes", key], doc.createNode({ x: Math.round(x), y: Math.round(y) }, { flow: true }));
  });
}

export function connect(wf: string, source: string, output: string, target: string, input: string): string {
  return edit(wf, (doc) => {
    if (output === AFTER) {
      const after = (doc.getIn(["nodes", target, "after"]) as { toJSON(): string[] } | undefined)?.toJSON() ?? [];
      if (!after.includes(source)) doc.setIn(["nodes", target, "after"], doc.createNode([...after, source], { flow: true }));
    } else {
      doc.setIn(["nodes", target, "inputs", input], `${source}.${output}`);
    }
  });
}

export function disconnect(wf: string, source: string, target: string, input: string): string {
  return edit(wf, (doc) => {
    if (input === AFTER) {
      const after = (doc.getIn(["nodes", target, "after"]) as { toJSON(): string[] } | undefined)?.toJSON() ?? [];
      const rest = after.filter((s) => s !== source);
      if (rest.length) doc.setIn(["nodes", target, "after"], doc.createNode(rest, { flow: true }));
      else doc.deleteIn(["nodes", target, "after"]);
    } else {
      doc.deleteIn(["nodes", target, "inputs", input]);
      const inputs = doc.getIn(["nodes", target, "inputs"]) as { items: unknown[] } | undefined;
      if (inputs && inputs.items.length === 0) doc.deleteIn(["nodes", target, "inputs"]);
    }
  });
}

export function addNode(wf: string, layout: string, type: string, x: number, y: number) {
  const existing = Object.keys((parse(wf) as Workflow).nodes ?? {});
  let n = 1;
  while (existing.includes(`${type}_${n}`)) n++;
  const key = `${type}_${n}`;
  return {
    key,
    wf: edit(wf, (doc) => doc.setIn(["nodes", key], { type })),
    layout: moveNode(layout, key, x, y),
  };
}

export function removeNode(wf: string, layout: string, key: string) {
  const nodes = (parse(wf) as Workflow).nodes ?? {};
  const nextWf = edit(wf, (doc) => {
    doc.deleteIn(["nodes", key]);
    for (const [other, spec] of Object.entries(nodes)) {
      if (other === key) continue;
      for (const [input, ref] of Object.entries(spec.inputs ?? {})) {
        if (ref.split(".")[0] === key) doc.deleteIn(["nodes", other, "inputs", input]);
      }
      const left = Object.values(spec.inputs ?? {}).filter((ref) => ref.split(".")[0] !== key);
      if (spec.inputs && left.length === 0) doc.deleteIn(["nodes", other, "inputs"]);
      if (spec.after?.includes(key)) {
        const rest = spec.after.filter((s) => s !== key);
        if (rest.length) doc.setIn(["nodes", other, "after"], doc.createNode(rest, { flow: true }));
        else doc.deleteIn(["nodes", other, "after"]);
      }
    }
  });
  return { wf: nextWf, layout: edit(layout, (doc) => doc.deleteIn(["nodes", key])) };
}

export function setParam(wf: string, key: string, name: string, raw: string): string {
  return edit(wf, (doc) => {
    if (raw.trim() === "") {
      doc.deleteIn(["nodes", key, "params", name]);
      return;
    }
    let value: unknown;
    try {
      value = parse(raw);
    } catch {
      value = raw;
    }
    doc.setIn(["nodes", key, "params", name], doc.createNode(value, { flow: true }));
  });
}
