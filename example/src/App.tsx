import {
  applyEdgeChanges,
  applyNodeChanges,
  Background,
  type Connection,
  Controls,
  type Edge,
  type EdgeChange,
  Handle,
  MiniMap,
  type Node,
  type NodeChange,
  type NodeProps,
  Position,
  ReactFlow,
  ReactFlowProvider,
  useReactFlow,
} from "@xyflow/react";
import { type DragEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  buildGraph,
  catalog,
  catalogText,
  type Graph,
  initialLayout,
  initialWorkflow,
  run,
  runText,
  type StepData,
} from "./model";
import { MAX_ZOOM, MIN_ZOOM, useSmoothWheelZoom } from "./smoothZoom";
import { AFTER, addNode, connect, disconnect, moveNode, removeNode, setParam } from "./yamlOps";

function StepNode({ data, selected }: NodeProps<Node<StepData>>) {
  const { nodeType, run: r, problems } = data;
  const status = r?.status ?? "pending";
  return (
    <div
      className={`step cat-${nodeType.category} ${selected ? "selected" : ""} ${problems.length ? "bad" : ""}`}
      title={problems.join("\n")}
    >
      <Handle type="target" id={AFTER} position={Position.Top} className="after-handle" />
      <Handle type="source" id={AFTER} position={Position.Bottom} className="after-handle" />
      <div className="step-head">
        <span className="step-key">{data.key}</span>
        <span className={`badge ${status}`}>{status}</span>
      </div>
      <div className="step-type">{nodeType.title}</div>
      <div className="ports">
        <div>
          {Object.keys(nodeType.inputs).map((p) => (
            <div key={p} className="port in">
              <Handle type="target" id={p} position={Position.Left} />
              {p}
            </div>
          ))}
        </div>
        <div>
          {Object.keys(nodeType.outputs).map((p) => (
            <div key={p} className="port out">
              {p}
              <Handle type="source" id={p} position={Position.Right} />
            </div>
          ))}
        </div>
      </div>
      {problems.length > 0 && <div className="step-problem">⚠ {problems[0]}</div>}
      {r?.rows !== undefined && <div className="step-foot">{r.rows.toLocaleString()} rows</div>}
    </div>
  );
}

const nodeTypes = { step: StepNode };

function Inspector({ node, onParam }: { node?: Node<StepData>; onParam: (k: string, n: string, v: string) => void }) {
  if (!node) return <p className="muted">Select a node. Drag node types in from the left, connect handles, Backspace deletes.</p>;
  const { key, spec, nodeType, run: r } = node.data;
  return (
    <div>
      <h3>{key}</h3>
      <p className="muted">
        {spec.type} · {nodeType.title}
      </p>
      <h4>Parameters</h4>
      <table>
        <tbody>
          {Object.entries(nodeType.params).map(([name, p]) => {
            const set = spec.params?.[name];
            const shown = set === undefined ? "" : typeof set === "string" ? set : JSON.stringify(set);
            return (
              <tr key={name}>
                <td>{name}</td>
                <td>
                  {p.enum ? (
                    <select
                      value={String(set ?? p.default ?? "")}
                      onChange={(e) => onParam(key, name, e.target.value)}
                    >
                      {p.enum.map((v) => (
                        <option key={v}>{v}</option>
                      ))}
                    </select>
                  ) : (
                    <input
                      key={`${key}.${name}=${shown}`}
                      defaultValue={shown}
                      placeholder={p.default === undefined ? p.type : `default ${JSON.stringify(p.default)}`}
                      onBlur={(e) => e.target.value !== shown && onParam(key, name, e.target.value)}
                      onKeyDown={(e) => e.key === "Enter" && e.currentTarget.blur()}
                    />
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {r && (
        <>
          <h4>Last run</h4>
          <table>
            <tbody>
              <tr>
                <td>status</td>
                <td>
                  <span className={`badge ${r.status}`}>{r.status}</span>
                </td>
              </tr>
              {r.duration_s !== undefined && (
                <tr>
                  <td>duration</td>
                  <td>{r.duration_s}s</td>
                </tr>
              )}
              {Object.entries(r.values ?? {}).map(([k, v]) => (
                <tr key={k}>
                  <td>{k}</td>
                  <td>{v}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {r.error && <pre className="error">{r.error}</pre>}
        </>
      )}
    </div>
  );
}

type Tab = "daily_orders.yaml" | "daily_orders.layout.yaml" | "node-types.json" | "latest.json";
const tabs: Tab[] = ["daily_orders.yaml", "daily_orders.layout.yaml", "node-types.json", "latest.json"];

function Editor() {
  const [wf, setWf] = useState(initialWorkflow);
  const [layout, setLayout] = useState(initialLayout);
  const [tab, setTab] = useState<Tab>("daily_orders.yaml");
  const { screenToFlowPosition } = useReactFlow();
  const canvasRef = useRef<HTMLElement>(null);
  useSmoothWheelZoom(canvasRef);

  // While the YAML does not parse, keep drawing the last graph that did.
  const lastGood = useRef<Graph | null>(null);
  const { graph, syntaxError } = useMemo(() => {
    try {
      const g = buildGraph(wf, layout);
      lastGood.current = g;
      return { graph: g, syntaxError: "" };
    } catch (e) {
      return { graph: lastGood.current as Graph, syntaxError: (e as Error).message };
    }
  }, [wf, layout]);

  const [nodes, setNodes] = useState<Node<StepData>[]>(graph.nodes);
  const [edges, setEdges] = useState<Edge[]>(graph.edges);
  useEffect(() => {
    setNodes((prev) => graph.nodes.map((n) => ({ ...n, selected: prev.find((p) => p.id === n.id)?.selected })));
    setEdges((prev) => graph.edges.map((e) => ({ ...e, selected: prev.find((p) => p.id === e.id)?.selected })));
  }, [graph]);

  // Removals go through the YAML; everything else (selection, drag in progress) is local view state.
  const onNodesChange = useCallback(
    (changes: NodeChange<Node<StepData>>[]) =>
      setNodes((ns) => applyNodeChanges(changes.filter((c) => c.type !== "remove"), ns)),
    [],
  );
  const onEdgesChange = useCallback(
    (changes: EdgeChange[]) => setEdges((es) => applyEdgeChanges(changes.filter((c) => c.type !== "remove"), es)),
    [],
  );
  const onNodeDragStop = useCallback((_: unknown, __: Node, moved: Node[]) => {
    setLayout((l) => moved.reduce((acc, n) => moveNode(acc, n.id, n.position.x, n.position.y), l));
  }, []);
  const onConnect = useCallback((c: Connection) => {
    setWf((w) => connect(w, c.source, c.sourceHandle ?? "", c.target, c.targetHandle ?? ""));
  }, []);
  const onEdgesDelete = useCallback((deleted: Edge[]) => {
    setWf((w) => deleted.reduce((acc, e) => disconnect(acc, e.source, e.target, e.targetHandle ?? ""), w));
  }, []);
  const onNodesDelete = useCallback(
    (deleted: Node[]) => {
      let w = wf;
      let l = layout;
      for (const n of deleted) ({ wf: w, layout: l } = removeNode(w, l, n.id));
      setWf(w);
      setLayout(l);
    },
    [wf, layout],
  );
  const isValidConnection = useCallback(
    (c: Connection | Edge) => c.source !== c.target && (c.sourceHandle === AFTER) === (c.targetHandle === AFTER),
    [],
  );
  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    const type = e.dataTransfer.getData("application/x-node-type");
    if (!type) return;
    const p = screenToFlowPosition({ x: e.clientX, y: e.clientY });
    const r = addNode(wf, layout, type, p.x, p.y);
    setWf(r.wf);
    setLayout(r.layout);
  };

  const selected = nodes.find((n) => n.selected);
  const editable = tab === "daily_orders.yaml" || tab === "daily_orders.layout.yaml";
  const text = { "daily_orders.yaml": wf, "daily_orders.layout.yaml": layout, "node-types.json": catalogText, "latest.json": runText }[tab];

  return (
    <div className="app">
      <header>
        <strong>{graph.workflow.title ?? "untitled"}</strong>
        <span className="muted">schedule {graph.workflow.schedule ?? "none"}</span>
        <span className="spacer" />
        <button
          type="button"
          onClick={() => {
            setWf(initialWorkflow);
            setLayout(initialLayout);
          }}
        >
          Reset
        </button>
        <span className="muted">run #{run.run}</span>
        <span className={`badge ${run.status}`}>{run.status}</span>
      </header>
      <aside className="palette">
        <h4>Node types</h4>
        <p className="muted">Drag onto the canvas</p>
        {Object.entries(catalog).map(([name, t]) => (
          <div
            key={name}
            className={`palette-item cat-${t.category}`}
            draggable
            onDragStart={(e) => {
              e.dataTransfer.setData("application/x-node-type", name);
              e.dataTransfer.effectAllowed = "move";
            }}
          >
            <strong>{t.title}</strong>
            <span className="muted">{name}</span>
          </div>
        ))}
      </aside>
      <main ref={canvasRef} className="canvas" onDragOver={(e) => e.preventDefault()} onDrop={onDrop}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onNodeDragStop={onNodeDragStop}
          onConnect={onConnect}
          onEdgesDelete={onEdgesDelete}
          onNodesDelete={onNodesDelete}
          isValidConnection={isValidConnection}
          minZoom={MIN_ZOOM}
          maxZoom={MAX_ZOOM}
          fitView
        >
          <Background />
          <Controls />
          <MiniMap pannable zoomable />
        </ReactFlow>
      </main>
      <aside className="side">
        <section className="inspector">
          <Inspector node={selected} onParam={(k, n, v) => setWf((w) => setParam(w, k, n, v))} />
        </section>
        <section className="files">
          <nav>
            {tabs.map((f) => (
              <button type="button" key={f} className={tab === f ? "on" : ""} onClick={() => setTab(f)}>
                {f}
              </button>
            ))}
          </nav>
          {syntaxError && <pre className="error">YAML error, canvas frozen:{"\n"}{syntaxError}</pre>}
          {!syntaxError && graph.problems.length > 0 && (
            <ul className="problems">
              {graph.problems.map((p) => (
                <li key={p}>{p}</li>
              ))}
            </ul>
          )}
          <textarea
            className="code"
            spellCheck={false}
            readOnly={!editable}
            value={text}
            onChange={(e) =>
              tab === "daily_orders.yaml" ? setWf(e.target.value) : setLayout(e.target.value)
            }
          />
        </section>
      </aside>
    </div>
  );
}

export function App() {
  return (
    <ReactFlowProvider>
      <Editor />
    </ReactFlowProvider>
  );
}
