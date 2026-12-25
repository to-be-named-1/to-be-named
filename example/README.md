# Pipeline mockup (throwaway)

A clickable mockup of the canvas over fake files in `fake/`. The workflow body shape is invented:
`docs/ir` does not specify it yet. Not part of the codebase.

    pnpm install --ignore-workspace
    pnpm dev

The YAML text is the only state. Canvas edits (drag, connect, delete with Backspace, drop a node type, edit a
parameter) rewrite `daily_orders.yaml` or `daily_orders.layout.yaml` through `yaml`'s document API, keeping
comments; editing the YAML in the right-hand panel redraws the canvas. Edits live in memory: Reset restores
the files in `fake/`.
