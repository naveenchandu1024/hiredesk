/**
 * AgentPipeline — visual flowchart of how agents process a ticket.
 *
 * Shows:
 *  - Every agent that touched the ticket
 *  - What data it received (input payload)
 *  - What decision / output it produced
 *  - The message it passed to the next agent
 *  - Tokens, latency, model used
 *  - Final ticket status
 *
 * Used by both Employee and HR views.
 */
import React, { useState, useEffect, useCallback } from "react"
import {
  Box, Typography, Chip, CircularProgress, Alert, Collapse,
  Tooltip, Paper, Stack, IconButton,
} from "@mui/material"
import {
  SmartToy, Person, CheckCircle, Gavel, TaskAlt,
  Warning, ExpandMore, ExpandLess, ArrowDownward,
  Psychology, Code, AccountTree, Circle,
} from "@mui/icons-material"

const API = import.meta.env.VITE_API_URL || "http://localhost:8000"

// ── Colors ────────────────────────────────────────────────────
const C = {
  bg:            "#f4f6f8",
  surface:       "#ffffff",
  border:        "#e2e8f0",
  text:          "#0f172a",
  textSub:       "#334155",
  textMuted:     "#64748b",
  accent:        "#4f46e5",
  accentLight:   "#eef2ff",
  accentBorder:  "#c7d2fe",
  success:       "#16a34a",
  successLight:  "#dcfce7",
  successBorder: "#86efac",
  warning:       "#d97706",
  warningLight:  "#fef3c7",
  warningBorder: "#fde68a",
  danger:        "#dc2626",
  dangerLight:   "#fee2e2",
  dangerBorder:  "#fca5a5",
  purple:        "#7c3aed",
  purpleLight:   "#ede9fe",
  purpleBorder:  "#c4b5fd",
  gemini:        "#1a73e8",
  geminiLight:   "#e8f0fe",
  orange:        "#ea580c",
  orangeLight:   "#fff7ed",
  orangeBorder:  "#fed7aa",
  slate:         "#475569",
  slateLight:    "#f8fafc",
}

// ── Agent type → visual config ────────────────────────────────
const AGENT_CONFIG: Record<string, {
  bg: string; border: string; color: string; icon: React.ReactNode; badge: string
}> = {
  human: {
    bg: C.accentLight, border: C.accentBorder, color: C.accent,
    icon: <Person sx={{ fontSize: 18 }} />,
    badge: "Human",
  },
  orchestrator: {
    bg: C.purpleLight, border: C.purpleBorder, color: C.purple,
    icon: <AccountTree sx={{ fontSize: 18 }} />,
    badge: "Orchestrator",
  },
  subagent_ai: {
    bg: C.geminiLight, border: "#a8c7fa", color: C.gemini,
    icon: <Psychology sx={{ fontSize: 18 }} />,
    badge: "AI Agent",
  },
  subagent_code: {
    bg: C.orangeLight, border: C.orangeBorder, color: C.orange,
    icon: <Code sx={{ fontSize: 18 }} />,
    badge: "Code Agent",
  },
  gate: {
    bg: C.warningLight, border: C.warningBorder, color: C.warning,
    icon: <Gavel sx={{ fontSize: 18 }} />,
    badge: "Gate",
  },
  terminal: {
    bg: C.successLight, border: C.successBorder, color: C.success,
    icon: <TaskAlt sx={{ fontSize: 18 }} />,
    badge: "Result",
  },
}

function terminalConfig(color: string) {
  if (color === "success")
    return { bg: C.successLight, border: C.successBorder, col: C.success }
  if (color === "warning")
    return { bg: C.warningLight, border: C.warningBorder, col: C.warning }
  if (color === "danger")
    return { bg: C.dangerLight, border: C.dangerBorder, col: C.danger }
  return { bg: C.accentLight, border: C.accentBorder, col: C.accent }
}

// ── Status badge for approval gate ───────────────────────────
function ApprovalStatus({ status }: { status: string }) {
  const map: Record<string, { label: string; color: string; bg: string }> = {
    pending:  { label: "Pending — awaiting human", color: C.warning, bg: C.warningLight },
    approved: { label: "Approved ✓",               color: C.success, bg: C.successLight },
    rejected: { label: "Rejected",                 color: C.danger,  bg: C.dangerLight },
  }
  const m = map[status?.toLowerCase()] || map.pending
  return (
    <Chip label={m.label} size="small" sx={{
      bgcolor: m.bg, color: m.color, fontWeight: 700, fontSize: 10, height: 20,
    }} />
  )
}

// ── Payload table ─────────────────────────────────────────────
function PayloadTable({ data, label }: { data: Record<string, any>; label: string }) {
  if (!data || !Object.keys(data).length) return null
  const entries = Object.entries(data).filter(([, v]) => v !== null && v !== undefined && v !== "")
  if (!entries.length) return null
  return (
    <Box sx={{ mt: 1 }}>
      <Typography sx={{ fontSize: 9, fontWeight: 700, color: C.textMuted, textTransform: "uppercase", letterSpacing: "0.08em", mb: 0.5 }}>
        {label}
      </Typography>
      <Box sx={{ bgcolor: "#0f172a", borderRadius: "6px", px: 1.5, py: 1, fontFamily: "monospace" }}>
        {entries.map(([k, v]) => (
          <Box key={k} sx={{ display: "flex", gap: 1, mb: 0.2 }}>
            <Typography sx={{ fontSize: 10, color: "#7dd3fc", flexShrink: 0, minWidth: 120 }}>{k}:</Typography>
            <Typography sx={{
              fontSize: 10, color: "#a7f3d0",
              overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", maxWidth: 260,
            }}>
              {typeof v === "object" ? JSON.stringify(v) : String(v)}
            </Typography>
          </Box>
        ))}
      </Box>
    </Box>
  )
}

// ── Single pipeline node ──────────────────────────────────────
function PipelineNode({
  node,
  isLast,
  index,
}: {
  node: any
  isLast: boolean
  index: number
}) {
  const [expanded, setExpanded] = useState(false)
  const cfg = node.agent_type === "terminal"
    ? (() => {
        const t = terminalConfig(node.terminal_color || "success")
        return { bg: t.bg, border: t.border, color: t.col, icon: <TaskAlt sx={{ fontSize: 18 }} />, badge: "Result" }
      })()
    : (AGENT_CONFIG[node.agent_type] || AGENT_CONFIG.subagent_code)

  const hasDetails = node.data_in || node.data_out || node.message_to_next

  return (
    <Box sx={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
      {/* Node card */}
      <Paper variant="outlined" sx={{
        width: "100%",
        maxWidth: 640,
        borderRadius: "14px",
        borderColor: cfg.border,
        bgcolor: cfg.bg,
        overflow: "hidden",
        transition: "box-shadow .15s",
        "&:hover": { boxShadow: `0 4px 20px ${cfg.color}22` },
      }}>
        {/* Header */}
        <Box sx={{
          px: 2, py: 1.5,
          display: "flex", alignItems: "center", gap: 1.5,
          borderBottom: expanded ? `1px solid ${cfg.border}` : "none",
          cursor: hasDetails ? "pointer" : "default",
        }}
          onClick={() => hasDetails && setExpanded(e => !e)}>
          {/* Step number */}
          <Box sx={{
            width: 28, height: 28, borderRadius: "50%", flexShrink: 0,
            display: "flex", alignItems: "center", justifyContent: "center",
            bgcolor: cfg.color, color: "white",
          }}>
            <Typography sx={{ fontSize: 11, fontWeight: 800 }}>{index + 1}</Typography>
          </Box>

          {/* Icon + name */}
          <Box sx={{ color: cfg.color, flexShrink: 0 }}>{cfg.icon}</Box>
          <Box sx={{ flex: 1, minWidth: 0 }}>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1, flexWrap: "wrap" }}>
              <Typography sx={{ fontSize: 13, fontWeight: 700, color: C.text }}>
                {node.label}
              </Typography>
              <Chip label={cfg.badge} size="small" sx={{
                height: 18, fontSize: 9, fontWeight: 700,
                bgcolor: `${cfg.color}18`, color: cfg.color,
              }} />
              {node.model && (
                <Chip
                  icon={<SmartToy sx={{ fontSize: 10 }} />}
                  label={node.model}
                  size="small"
                  sx={{
                    height: 18, fontSize: 9, fontWeight: 600,
                    bgcolor: node.model === "rule-based" ? "#f1f5f9" : C.geminiLight,
                    color: node.model === "rule-based" ? C.textMuted : C.gemini,
                  }}
                />
              )}
            </Box>
            {/* Message passed to next agent */}
            {node.message_to_next && !expanded && (
              <Typography sx={{ fontSize: 11, color: C.textSub, mt: 0.3, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {node.message_to_next}
              </Typography>
            )}
          </Box>

          {/* Stats */}
          <Box sx={{ display: "flex", gap: 1.5, alignItems: "center", flexShrink: 0 }}>
            {node.tokens > 0 && (
              <Tooltip title="Tokens used">
                <Chip label={`${node.tokens}t`} size="small" sx={{
                  height: 18, fontSize: 9, bgcolor: `${cfg.color}10`, color: cfg.color,
                }} />
              </Tooltip>
            )}
            {node.latency_ms > 0 && (
              <Tooltip title="Latency">
                <Chip label={`${node.latency_ms}ms`} size="small" sx={{
                  height: 18, fontSize: 9, bgcolor: "#f1f5f9", color: C.textMuted,
                }} />
              </Tooltip>
            )}
            {hasDetails && (
              <IconButton size="small" sx={{ color: cfg.color, p: 0.3 }}>
                {expanded ? <ExpandLess sx={{ fontSize: 16 }} /> : <ExpandMore sx={{ fontSize: 16 }} />}
              </IconButton>
            )}
          </Box>
        </Box>

        {/* Expanded detail */}
        <Collapse in={expanded}>
          <Box sx={{ px: 2, py: 1.5, bgcolor: C.surface }}>
            {/* Message to next */}
            {node.message_to_next && (
              <Box sx={{ mb: 1.5, px: 1.5, py: 1, bgcolor: `${cfg.color}08`, borderRadius: "8px", borderLeft: `3px solid ${cfg.color}` }}>
                <Typography sx={{ fontSize: 10, fontWeight: 700, color: cfg.color, textTransform: "uppercase", letterSpacing: "0.07em", mb: 0.3 }}>
                  Message to next agent
                </Typography>
                <Typography sx={{ fontSize: 12, color: C.textSub, lineHeight: 1.6 }}>
                  {node.message_to_next}
                </Typography>
              </Box>
            )}

            {/* Approval gate details */}
            {node.step === "approval_gate" && node.data_in?.agent_recommendation && (
              <Box sx={{ mb: 1.5, px: 1.5, py: 1, bgcolor: C.geminiLight, borderRadius: "8px", border: `1px solid #a8c7fa` }}>
                <Box sx={{ display: "flex", alignItems: "center", gap: 0.8, mb: 0.5 }}>
                  <SmartToy sx={{ fontSize: 13, color: C.gemini }} />
                  <Typography sx={{ fontSize: 10, fontWeight: 700, color: C.gemini, textTransform: "uppercase", letterSpacing: "0.07em" }}>
                    Agent Recommendation
                  </Typography>
                </Box>
                <Typography sx={{ fontSize: 12, color: C.textSub, lineHeight: 1.6 }}>
                  {node.data_in.agent_recommendation}
                </Typography>
                <Box sx={{ mt: 0.8 }}>
                  <ApprovalStatus status={node.status} />
                </Box>
              </Box>
            )}

            <PayloadTable data={node.data_in || {}}  label="📥 Input received" />
            <PayloadTable data={node.data_out || {}} label="📤 Output produced" />
          </Box>
        </Collapse>
      </Paper>

      {/* Arrow between nodes */}
      {!isLast && (
        <Box sx={{ display: "flex", flexDirection: "column", alignItems: "center", my: 0.5, py: 0.5 }}>
          <Box sx={{ width: 2, height: 10, bgcolor: C.border }} />
          <ArrowDownward sx={{ fontSize: 14, color: C.textMuted }} />
          <Box sx={{ width: 2, height: 10, bgcolor: C.border }} />
        </Box>
      )}
    </Box>
  )
}

// ── Main component ────────────────────────────────────────────
interface Props {
  ticketId: string
  ticketTitle?: string
}

// Build pipeline nodes from events when /pipeline endpoint isn't available
function buildFromEvents(ticket: any, events: any[]): any {
  const nodes: any[] = []

  nodes.push({
    node_id: "submit", agent: "Employee", agent_type: "human",
    step: "ticket_submitted", label: "Ticket Submitted", status: "done",
    data_in: null,
    data_out: { ticket_id: ticket.id, title: ticket.title, category: ticket.category, priority: ticket.priority, owner: ticket.owner || ticket.employee_id, channel: ticket.source_channel || "webform" },
    message_to_next: `New ${ticket.category || "general"} request from ${ticket.owner || ticket.employee_id}`,
    tokens: 0, latency_ms: 0, model: null,
  })

  // Always add triage node — every ticket goes through triage
  nodes.push({
    node_id: "triage_1", agent: "intake_triage", agent_type: "subagent_ai",
    step: "triage", label: "Intake & Triage Agent", status: "done",
    data_in: { title: ticket.title, description: ticket.description || "" },
    data_out: { category: ticket.category, priority: ticket.priority, model_used: "rule-based", status: "success" },
    message_to_next: `Classified: category=${ticket.category}, priority=${ticket.priority}`,
    tokens: 0, latency_ms: 0, model: "rule-based",
  })

  // Add nodes from agent events
  for (const e of events) {
    if (e.event_type === "AGENT_DECISION") {
      const desc: string = e.description || ""
      const isAutoApprove = desc.toLowerCase().includes("auto-approved") || desc.toLowerCase().includes("auto_approve")
      const modelMatch = desc.match(/\(([^)]+)\)/)
      const model = modelMatch ? modelMatch[1] : "agent"
      nodes.push({
        node_id: `decision_${nodes.length}`,
        agent: e.user_id || "leave_agent",
        agent_type: "subagent_ai",
        step: "agent_decision",
        label: isAutoApprove ? "Leave Agent — Auto Approved" : "Agent Decision — Escalated",
        status: "done",
        data_in: { title: ticket.title, category: ticket.category },
        data_out: { decision: isAutoApprove ? "auto_approve" : "escalate", summary: desc },
        message_to_next: desc.length > 100 ? desc.slice(0, 100) + "…" : desc,
        tokens: 0, latency_ms: 0, model,
      })
    } else if (e.event_type === "APPROVAL_CREATED" || e.event_type === "COMMENT") {
      nodes.push({
        node_id: `gate_${nodes.length}`,
        agent: "Approval Gatekeeper", agent_type: "gate",
        step: "approval_gate", label: "Approval Gate — Waiting for Human", status: "pending",
        data_in: { reason: e.description },
        data_out: { approver: e.user_id, status: "PENDING" },
        message_to_next: "Waiting for manager/HR approval",
        tokens: 0, latency_ms: 0, model: null,
      })
    }
  }

  nodes.push({
    node_id: "terminal", agent: "System", agent_type: "terminal",
    step: "terminal", label: `Final Status: ${ticket.status}`, status: (ticket.status || "").toLowerCase(),
    terminal_color: ticket.status === "RESOLVED" || ticket.status === "CLOSED" ? "success"
      : ticket.status === "WAITING_APPROVAL" ? "warning" : "info",
    data_in: null,
    data_out: { ticket_status: ticket.status, ticket_id: ticket.id },
    message_to_next: null, tokens: 0, latency_ms: 0, model: null,
  })

  return {
    ticket_id: ticket.id, ticket_title: ticket.title, ticket_status: ticket.status,
    pipeline_nodes: nodes, total_tokens: 0, total_latency_ms: 0,
    event_log: events, _fallback: true,
  }
}

export default function AgentPipeline({ ticketId, ticketTitle }: Props) {
  const [data,    setData]    = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [error,   setError]   = useState("")

  const load = useCallback(async () => {
    if (!ticketId) return
    setLoading(true); setError("")
    try {
      // Try the full pipeline endpoint first
      const r = await fetch(`${API}/tickets/${ticketId}/pipeline`)
      if (r.ok) { setData(await r.json()); return }

      // 404 → backend has old code; fall back to events + ticket detail
      const [ticketRes, eventsRes] = await Promise.all([
        fetch(`${API}/tickets/${ticketId}`),
        fetch(`${API}/tickets/${ticketId}/events`),
      ])
      if (!ticketRes.ok) throw new Error("Ticket not found")
      const ticket = await ticketRes.json()
      const events = eventsRes.ok ? await eventsRes.json() : []
      setData(buildFromEvents(ticket, events))
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [ticketId])

  useEffect(() => { load() }, [load])

  if (loading)
    return (
      <Box sx={{ py: 4, textAlign: "center" }}>
        <CircularProgress size={24} sx={{ color: C.accent }} />
        <Typography sx={{ mt: 1, fontSize: 12, color: C.textMuted }}>Loading agent pipeline…</Typography>
      </Box>
    )

  if (error)
    return <Alert severity="error" sx={{ borderRadius: "10px", fontSize: 12 }}>{error}</Alert>

  if (!data || !data.pipeline_nodes?.length)
    return (
      <Box sx={{ py: 4, textAlign: "center" }}>
        <SmartToy sx={{ fontSize: 36, color: C.border, mb: 1 }} />
        <Typography sx={{ fontSize: 13, color: C.textMuted }}>No pipeline data yet — submit a ticket to see agent execution.</Typography>
      </Box>
    )

  const nodes: any[] = data.pipeline_nodes
  const totalTokens: number = data.total_tokens || 0
  const totalLatency: number = data.total_latency_ms || 0
  const aiNodes = nodes.filter(n => n.agent_type === "subagent_ai" || n.agent_type === "orchestrator")

  return (
    <Box sx={{ bgcolor: C.bg, borderRadius: "14px", p: 2.5 }}>
      {/* Fallback banner */}
      {data._fallback && (
        <Alert severity="info" sx={{ mb: 2, borderRadius: "8px", fontSize: 11, py: 0.5 }}>
          Showing pipeline reconstructed from ticket events. Restart the backend to see full agent step details.
        </Alert>
      )}
      {/* Header */}
      <Box sx={{ mb: 2.5 }}>
        <Typography sx={{ fontSize: 15, fontWeight: 800, color: C.text, mb: 0.3 }}>
          Agent Pipeline
        </Typography>
        <Typography sx={{ fontSize: 12, color: C.textMuted, mb: 1.5 }}>
          {ticketTitle || data.ticket_title} — {nodes.length} steps, {aiNodes.length} AI agent{aiNodes.length !== 1 ? "s" : ""}
        </Typography>

        {/* Summary chips */}
        <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap" }}>
          {[
            { label: `${nodes.length} steps`, color: C.accent, bg: C.accentLight },
            { label: `${aiNodes.length} AI calls`, color: C.gemini, bg: C.geminiLight },
            ...(totalTokens > 0 ? [{ label: `${totalTokens} tokens`, color: C.purple, bg: C.purpleLight }] : []),
            ...(totalLatency > 0 ? [{ label: `${totalLatency}ms total`, color: C.textMuted, bg: "#f1f5f9" }] : []),
            {
              label: data.ticket_status,
              color: data.ticket_status === "RESOLVED" || data.ticket_status === "CLOSED" ? C.success
                   : data.ticket_status === "WAITING_APPROVAL" ? C.warning : C.accent,
              bg: data.ticket_status === "RESOLVED" || data.ticket_status === "CLOSED" ? C.successLight
                : data.ticket_status === "WAITING_APPROVAL" ? C.warningLight : C.accentLight,
            },
          ].map((c, i) => (
            <Chip key={i} label={c.label} size="small" sx={{
              height: 22, fontSize: 10, fontWeight: 700,
              bgcolor: c.bg, color: c.color,
            }} />
          ))}
        </Box>
      </Box>

      {/* Legend */}
      <Box sx={{ display: "flex", gap: 2, flexWrap: "wrap", mb: 2.5, px: 1 }}>
        {Object.entries(AGENT_CONFIG).filter(([k]) => k !== "terminal").map(([key, cfg]) => (
          <Box key={key} sx={{ display: "flex", alignItems: "center", gap: 0.5 }}>
            <Box sx={{ color: cfg.color, display: "flex" }}>{cfg.icon}</Box>
            <Typography sx={{ fontSize: 10, color: C.textMuted }}>{cfg.badge}</Typography>
          </Box>
        ))}
        <Typography sx={{ fontSize: 10, color: C.textDisabled, ml: 1 }}>
          Click any step to see input / output payloads
        </Typography>
      </Box>

      {/* Pipeline */}
      <Stack spacing={0} sx={{ alignItems: "center" }}>
        {nodes.map((node, i) => (
          <PipelineNode key={node.node_id} node={node} index={i} isLast={i === nodes.length - 1} />
        ))}
      </Stack>

      {/* Event log */}
      {data.event_log?.length > 0 && (
        <Box sx={{ mt: 3 }}>
          <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.textMuted, textTransform: "uppercase", letterSpacing: "0.07em", mb: 1 }}>
            Case Event Log
          </Typography>
          <Box sx={{ bgcolor: "#0f172a", borderRadius: "10px", px: 2, py: 1.5, fontFamily: "monospace", maxHeight: 180, overflow: "auto" }}>
            {data.event_log.map((e: any, i: number) => (
              <Box key={i} sx={{ display: "flex", gap: 1.5, mb: 0.5 }}>
                <Typography sx={{ fontSize: 10, color: "#64748b", flexShrink: 0, minWidth: 160 }}>
                  {e.occurred_at ? new Date(e.occurred_at).toLocaleTimeString() : "—"}
                </Typography>
                <Typography sx={{ fontSize: 10, color: "#7dd3fc", flexShrink: 0, minWidth: 130 }}>
                  [{e.event_type}]
                </Typography>
                <Typography sx={{ fontSize: 10, color: "#a7f3d0", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                  {e.description}
                </Typography>
              </Box>
            ))}
          </Box>
        </Box>
      )}
    </Box>
  )
}
