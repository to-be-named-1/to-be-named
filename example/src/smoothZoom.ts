import { useReactFlow } from "@xyflow/react";
import { type RefObject, useEffect } from "react";

export const MIN_ZOOM = 0.2;
export const MAX_ZOOM = 2.5;
const EASE = 0.18; // share of the remaining distance covered each frame

// React Flow applies each wheel notch as an instant zoom step. This takes the wheel over, before it reaches
// React Flow, and eases toward a target zoom per frame, keeping the point under the cursor fixed.
export function useSmoothWheelZoom(container: RefObject<HTMLElement | null>) {
  const { getViewport, setViewport } = useReactFlow();

  useEffect(() => {
    const el = container.current;
    if (!el) return;
    let target = 0;
    let anchor = { x: 0, y: 0 };
    let frame = 0;

    const step = () => {
      const { x, y, zoom } = getViewport();
      const gap = Math.log(target / zoom);
      const next = Math.abs(gap) < 0.002 ? target : zoom * Math.exp(gap * EASE);
      // Keep the flow point under the anchor where it is.
      const fx = (anchor.x - x) / zoom;
      const fy = (anchor.y - y) / zoom;
      setViewport({ x: anchor.x - fx * next, y: anchor.y - fy * next, zoom: next });
      frame = next === target ? 0 : requestAnimationFrame(step);
    };

    const onWheel = (e: WheelEvent) => {
      if ((e.target as Element).closest(".react-flow__minimap, .nowheel")) return;
      e.preventDefault();
      e.stopPropagation();
      // Same sensitivity as React Flow's own handler; a Mac pinch arrives as a ctrl+wheel with small deltas.
      const pinch = e.ctrlKey && navigator.platform.includes("Mac") ? 10 : 1;
      const delta = -e.deltaY * (e.deltaMode === 1 ? 0.05 : e.deltaMode ? 1 : 0.002) * pinch;
      if (!frame) target = getViewport().zoom;
      target = Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, target * 2 ** delta));
      const box = el.getBoundingClientRect();
      anchor = { x: e.clientX - box.left, y: e.clientY - box.top };
      if (!frame) frame = requestAnimationFrame(step);
    };

    // Capture phase on the wrapper, so React Flow's own wheel listener below never sees the event.
    el.addEventListener("wheel", onWheel, { capture: true, passive: false });
    return () => {
      el.removeEventListener("wheel", onWheel, { capture: true });
      cancelAnimationFrame(frame);
    };
  }, [container, getViewport, setViewport]);
}
