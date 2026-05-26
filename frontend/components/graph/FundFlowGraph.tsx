"use client";

import { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import { ZoomIn, ZoomOut, Maximize2, RefreshCw, Info } from "lucide-react";
import { cn, riskHex, scoreToRiskLevel } from "@/lib/utils";

interface GraphNode {
  data: {
    id: string;
    label: string;
    risk_score: number;
    risk_level: string;
    bank_name?: string;
    account_holder?: string;
    total_credit: number;
    total_debit: number;
    transaction_count: number;
    pagerank: number;
    size: number;
  };
}

interface GraphEdge {
  data: {
    id: string;
    source: string;
    target: string;
    amount: number;
    transaction_count: number;
    width: number;
  };
}

interface GraphElements {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

interface Props {
  elements: GraphElements;
  className?: string;
}

function NodeDetailPanel({
  node,
  onClose,
}: {
  node: GraphNode["data"] | null;
  onClose: () => void;
}) {
  if (!node) return null;
  const level = scoreToRiskLevel(node.risk_score);
  const color = riskHex[level];

  return (
    <motion.div
      initial={{ opacity: 0, x: 16 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: 16 }}
      className="absolute top-4 right-4 w-64 glass rounded-xl p-4 z-10 shadow-2xl"
    >
      <div className="flex items-center justify-between mb-3">
        <p className="font-semibold text-sm">Account Details</p>
        <button
          onClick={onClose}
          className="text-muted-foreground hover:text-foreground text-xs"
        >
          ✕
        </button>
      </div>
      <div className="space-y-2 text-xs">
        <div>
          <span className="text-muted-foreground">Holder</span>
          <p className="font-medium mt-0.5">{node.account_holder || node.label || "—"}</p>
        </div>
        {node.bank_name && (
          <div>
            <span className="text-muted-foreground">Bank</span>
            <p className="font-medium mt-0.5">{node.bank_name}</p>
          </div>
        )}
        <div className="flex gap-4">
          <div>
            <span className="text-muted-foreground">Risk score</span>
            <p className="font-bold mt-0.5" style={{ color }}>
              {node.risk_score.toFixed(0)} — {level.toUpperCase()}
            </p>
          </div>
          <div>
            <span className="text-muted-foreground">Txns</span>
            <p className="font-medium mt-0.5">{node.transaction_count}</p>
          </div>
        </div>
        <div className="flex gap-4 pt-1 border-t border-border">
          <div>
            <span className="text-muted-foreground">Credit</span>
            <p className="font-medium text-green-400 mt-0.5">
              ₹{(node.total_credit / 1000).toFixed(1)}K
            </p>
          </div>
          <div>
            <span className="text-muted-foreground">Debit</span>
            <p className="font-medium text-red-400 mt-0.5">
              ₹{(node.total_debit / 1000).toFixed(1)}K
            </p>
          </div>
        </div>
        <div className="pt-1 border-t border-border">
          <span className="text-muted-foreground">PageRank centrality</span>
          <p className="font-medium mt-0.5">{node.pagerank.toFixed(4)}</p>
        </div>
      </div>
    </motion.div>
  );
}

export function FundFlowGraph({ elements, className }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const cyRef = useRef<any>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode["data"] | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    if (!containerRef.current || !elements.nodes.length) {
      setIsLoading(false);
      return;
    }

    // Dynamic import to avoid SSR issues
    import("cytoscape").then((cytoscapeModule) => {
      const cytoscape = cytoscapeModule.default;

      // Destroy previous instance
      if (cyRef.current) {
        cyRef.current.destroy();
      }

      const cy = cytoscape({
        container: containerRef.current!,
        elements: {
          nodes: elements.nodes,
          edges: elements.edges,
        },
        style: [
          {
            selector: "node",
            style: {
              label: "data(label)",
              width: "data(size)",
              height: "data(size)",
              "background-color": (ele: any) =>
                riskHex[scoreToRiskLevel(ele.data("risk_score"))],
              "border-width": 2,
              "border-color": "#334155",
              color: "#f8fafc",
              "font-size": 10,
              "text-valign": "bottom",
              "text-halign": "center",
              "text-margin-y": 4,
              "text-max-width": "80px",
              "text-wrap": "ellipsis",
              "min-zoomed-font-size": 8,
              "overlay-padding": 4,
              "transition-property": "background-color, border-color",
              "transition-duration": 150,
            },
          },
          {
            selector: "node:selected",
            style: {
              "border-width": 3,
              "border-color": "#1d6fdb",
              "border-opacity": 1,
            },
          },
          {
            selector: "edge",
            style: {
              width: "data(width)",
              "line-color": "#475569",
              "target-arrow-color": "#475569",
              "target-arrow-shape": "triangle",
              "curve-style": "bezier",
              opacity: 0.7,
              "transition-property": "opacity, line-color",
              "transition-duration": 150,
            },
          },
          {
            selector: "edge:selected",
            style: {
              "line-color": "#1d6fdb",
              "target-arrow-color": "#1d6fdb",
              opacity: 1,
            },
          },
          {
            selector: ".faded",
            style: { opacity: 0.15 },
          },
        ],
        layout: {
          name: elements.nodes.length > 20 ? "cose" : "circle",
          animate: true,
          animationDuration: 500,
          fit: true,
          padding: 40,
          nodeRepulsion: () => 8000,
        },
        userZoomingEnabled: true,
        userPanningEnabled: true,
        boxSelectionEnabled: false,
        minZoom: 0.2,
        maxZoom: 3,
      });

      // Click on node → show detail panel
      cy.on("tap", "node", (evt: any) => {
        setSelectedNode(evt.target.data());
        // Fade unconnected nodes
        cy.elements().addClass("faded");
        evt.target.removeClass("faded");
        evt.target.neighborhood().removeClass("faded");
      });

      cy.on("tap", (evt: any) => {
        if (evt.target === cy) {
          setSelectedNode(null);
          cy.elements().removeClass("faded");
        }
      });

      cyRef.current = cy;
      setIsLoading(false);
    });

    return () => {
      if (cyRef.current) {
        cyRef.current.destroy();
        cyRef.current = null;
      }
    };
  }, [elements]);

  const handleZoomIn = () => cyRef.current?.zoom(cyRef.current.zoom() * 1.3);
  const handleZoomOut = () => cyRef.current?.zoom(cyRef.current.zoom() * 0.77);
  const handleFit = () => cyRef.current?.fit(undefined, 40);
  const handleReset = () => cyRef.current?.layout({ name: "cose", animate: true }).run();

  if (!elements.nodes.length) {
    return (
      <div className={cn("flex items-center justify-center text-muted-foreground text-sm", className)}>
        <div className="text-center">
          <Info className="h-8 w-8 mx-auto mb-2 opacity-40" />
          <p>No account relationships to visualize yet.</p>
          <p className="text-xs mt-1">Upload a statement with counterparty data.</p>
        </div>
      </div>
    );
  }

  return (
    <div className={cn("relative w-full h-full bg-background rounded-xl overflow-hidden", className)}>
      {isLoading && (
        <div className="absolute inset-0 flex items-center justify-center z-20 bg-background/80">
          <div className="flex flex-col items-center gap-2">
            <div className="h-8 w-8 border-2 border-primary border-t-transparent rounded-full animate-spin" />
            <p className="text-sm text-muted-foreground">Building fund flow graph…</p>
          </div>
        </div>
      )}

      {/* Graph container */}
      <div ref={containerRef} className="w-full h-full" />

      {/* Controls */}
      <div className="absolute bottom-4 left-4 flex flex-col gap-1.5 z-10">
        {[
          { icon: ZoomIn, action: handleZoomIn, label: "Zoom in" },
          { icon: ZoomOut, action: handleZoomOut, label: "Zoom out" },
          { icon: Maximize2, action: handleFit, label: "Fit" },
          { icon: RefreshCw, action: handleReset, label: "Re-layout" },
        ].map(({ icon: Icon, action, label }) => (
          <button
            key={label}
            onClick={action}
            title={label}
            className="p-2 glass rounded-lg text-muted-foreground hover:text-foreground transition-colors shadow"
          >
            <Icon className="h-4 w-4" />
          </button>
        ))}
      </div>

      {/* Legend */}
      <div className="absolute bottom-4 right-4 glass rounded-xl p-3 text-xs z-10">
        <p className="font-medium mb-2 text-muted-foreground">Risk level</p>
        {(["critical", "high", "medium", "low", "clean"] as const).map((level) => (
          <div key={level} className="flex items-center gap-2 mb-1">
            <div className="h-3 w-3 rounded-full" style={{ background: riskHex[level] }} />
            <span className="capitalize">{level}</span>
          </div>
        ))}
      </div>

      {/* Node detail panel */}
      {selectedNode && (
        <NodeDetailPanel
          node={selectedNode}
          onClose={() => {
            setSelectedNode(null);
            cyRef.current?.elements().removeClass("faded");
          }}
        />
      )}
    </div>
  );
}
