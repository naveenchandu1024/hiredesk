import React from "react"
import { Box, Typography, Chip } from "@mui/material"
import type { TraceStep } from "../agents/agentEngine"

interface AgentTraceProps {
  trace: TraceStep[]
  isProcessing?: boolean
  totalTokens?: number
  estimatedCost?: number
  processingTimeMs?: number
}

const statusColors: Record<string, string> = {
  success: "#3d9970",
  warning: "#ff8a3d",
  error: "#ff5a5f",
  pending: "#4a90d9",
}

const AgentTrace: React.FC<AgentTraceProps> = ({
  trace,
  isProcessing = false,
  totalTokens,
  estimatedCost,
  processingTimeMs,
}) => {
  return (
    <Box sx={{ position: "relative", py: 1 }}>
      {/* Header */}
      <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 2 }}>
        <Box
          sx={{
            width: 6, height: 6, borderRadius: "50%",
            bgcolor: isProcessing ? "#4a90d9" : "#3d9970",
          }}
        />
        <Typography
          sx={{
            fontFamily: "'IBM Plex Mono', monospace",
            fontSize: 10,
            fontWeight: 500,
            color: "rgba(20,20,20,.5)",
            textTransform: "uppercase",
            letterSpacing: ".05em",
          }}
        >
          {isProcessing ? "Agent Pipeline Running..." : "Agent Pipeline Trace"}
        </Typography>
      </Box>

      {/* Timeline */}
      <Box sx={{ position: "relative", pl: 3 }}>
        {/* Vertical line */}
        <Box
          sx={{
            position: "absolute",
            left: 8,
            top: 0,
            bottom: 0,
            width: 1,
            background: "rgba(20,20,20,.12)",
          }}
        />

        {trace.map((step, i) => {
          const color = statusColors[step.status] || "#4a90d9"
          return (
            <Box
              key={i}
              sx={{
                position: "relative",
                mb: 2,
              }}
            >
              {/* Dot on the timeline */}
              <Box
                sx={{
                  position: "absolute",
                  left: -24,
                  top: 8,
                  width: 9,
                  height: 9,
                  borderRadius: "50%",
                  bgcolor: color,
                }}
              />

              {/* Step card */}
              <Box
                sx={{
                  bgcolor: "#f5f3ef",
                  border: "1px solid rgba(20,20,20,.09)",
                  borderLeft: `2px solid ${color}`,
                  borderRadius: "3px",
                  p: 1.5,
                  transition: "border-color .2s",
                  "&:hover": { borderColor: "rgba(20,20,20,.18)" },
                }}
              >
                {/* Top row: icon + agent + duration */}
                <Box
                  sx={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    mb: 0.5,
                  }}
                >
                  <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                    <Typography sx={{ fontSize: 14, lineHeight: 1 }}>
                      {step.icon}
                    </Typography>
                    <Typography
                      sx={{
                        fontFamily: "'IBM Plex Mono', monospace",
                        fontSize: 10,
                        fontWeight: 500,
                        color,
                        textTransform: "uppercase",
                        letterSpacing: ".04em",
                      }}
                    >
                      {step.agent}
                    </Typography>
                  </Box>

                  <Chip
                    label={`${step.durationMs}ms`}
                    size="small"
                    sx={{
                      height: 18,
                      bgcolor: "transparent",
                      border: `1px solid ${color}`,
                      color,
                      fontSize: 9,
                      fontFamily: "'IBM Plex Mono', monospace",
                      borderRadius: "3px",
                    }}
                  />
                </Box>

                {/* Action */}
                <Typography
                  sx={{
                    fontSize: 12,
                    fontWeight: 600,
                    color: "#141414",
                    mb: 0.3,
                    fontFamily: "'Schibsted Grotesk', sans-serif",
                  }}
                >
                  {step.action}
                </Typography>

                {/* Result */}
                <Typography
                  sx={{
                    fontSize: 10,
                    color: "rgba(20,20,20,.5)",
                    fontFamily: "'IBM Plex Mono', monospace",
                    lineHeight: 1.5,
                    whiteSpace: "pre-wrap",
                    wordBreak: "break-word",
                  }}
                >
                  {step.result}
                </Typography>
              </Box>
            </Box>
          )
        })}
      </Box>

      {/* Summary bar */}
      {!isProcessing && trace.length > 0 && (
        <Box
          sx={{
            mt: 1,
            p: 1.5,
            bgcolor: "#e8e5de",
            border: "1px solid rgba(20,20,20,.09)",
            borderRadius: "3px",
            display: "flex",
            gap: 2.5,
            flexWrap: "wrap",
            alignItems: "center",
          }}
        >
          {processingTimeMs !== undefined && (
            <SummaryItem label="Time" value={`${processingTimeMs}ms`} />
          )}
          {totalTokens !== undefined && (
            <SummaryItem label="Tokens" value={totalTokens.toLocaleString()} />
          )}
          {estimatedCost !== undefined && (
            <SummaryItem label="Cost" value={`$${estimatedCost.toFixed(4)}`} />
          )}
          <SummaryItem label="Steps" value={String(trace.length)} />
        </Box>
      )}
    </Box>
  )
}

function SummaryItem({ label, value }: { label: string; value: string }) {
  return (
    <Box sx={{ display: "flex", alignItems: "center", gap: 0.5 }}>
      <Typography
        sx={{
          fontFamily: "'IBM Plex Mono', monospace",
          fontSize: 9,
          fontWeight: 500,
          color: "rgba(20,20,20,.5)",
          textTransform: "uppercase",
          letterSpacing: ".05em",
        }}
      >
        {label}
      </Typography>
      <Typography
        sx={{
          fontFamily: "'IBM Plex Mono', monospace",
          fontSize: 11,
          fontWeight: 600,
          color: "#141414",
        }}
      >
        {value}
      </Typography>
    </Box>
  )
}

export default AgentTrace
