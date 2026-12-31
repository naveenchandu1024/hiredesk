import React, { useState, useEffect, useCallback, useRef } from "react"
import {
  Box, Drawer, List, ListItem, ListItemButton, ListItemIcon, ListItemText,
  Typography, Divider, Badge, Chip, Avatar, Tooltip, IconButton,
  CircularProgress, Alert, Button, Card, CardContent, Grid,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  TextField, MenuItem, Select, FormControl, InputLabel, Tab, Tabs,
  Collapse, LinearProgress, Menu, Popover, Paper, Stack, useMediaQuery,
} from "@mui/material"
import {
  Dashboard, Assignment, Add, EventNote, HelpOutlined, Menu as MenuIcon,
  CheckCircle, Cancel, Group, Payments, Security,
  SmartToy, History, Policy, Logout, ChevronRight, ExpandMore, ExpandLess,
  AutoAwesome, Pending, TrendingUp, Notifications, Refresh, ArrowForward,
  Chat, AttachFile, Warning, Person, Replay, Flag, Send, Close,
  TaskAlt, ReportProblemOutlined, InfoOutlined, AccessTime, Circle,
  FiberManualRecord, KeyboardArrowRight, ContentCopy, OpenInNew, Upload,
  CalendarMonth, BarChart, AccountTree, GavelOutlined,
} from "@mui/icons-material"
import {
  fetchTickets, fetchApprovals, decideApproval, createTicketAPI,
  fetchTicketTrace, fetchLeaveBalance, closeTicket, reopenTicket,
} from "../agents/agentEngine"
import { sendGeminiMessage, type ChatMessage } from "../agents/geminiChat"
import HRDashboard from "./HRDashboard"
import AgentPipeline from "./AgentPipeline"
import ManagerDashboard from "../dashboards/ManagerDashboard"
import PayrollDashboard from "../dashboards/PayrollDashboard"
import AdminDashboard from "../dashboards/AdminDashboard"

const API = import.meta.env.VITE_API_URL || "http://localhost:8000"
const SIDEBAR_W = 256

// ── Design tokens ──────────────────────────────────────────────────────────
const C = {
  bg: "#f7f5f1",
  surface: "#ffffff",
  surfaceAlt: "#f0ede8",
  sidebar: "#ffffff",
  sidebarHover: "rgba(0,0,0,.04)",
  sidebarActive: "rgba(79,70,229,.08)",
  border: "#e5e7eb",
  borderDark: "#d1d5db",
  text: "#111827",
  textMuted: "#6b7280",
  textLight: "#9ca3af",
  accent: "#4f46e5",   // indigo
  accentLight: "#ede9fe",
  success: "#059669",
  successLight: "#d1fae5",
  warning: "#d97706",
  warningLight: "#fef3c7",
  danger: "#dc2626",
  dangerLight: "#fee2e2",
  purple: "#7c3aed",
  purpleLight: "#ede9fe",
  mono: "'IBM Plex Mono', monospace",
  sans: "'Inter', 'Helvetica Neue', Arial, sans-serif",
}

const statusMeta: Record<string, { color: string; bg: string; label: string }> = {
  NEW:              { color: "#6b7280", bg: "#f3f4f6",          label: "New" },
  TRIAGED:          { color: C.accent,  bg: C.accentLight,      label: "Triaged" },
  IN_PROGRESS:      { color: C.warning, bg: C.warningLight,     label: "In Progress" },
  WAITING_APPROVAL: { color: "#d97706", bg: "#fef3c7", label: "Pending Approval" },
  RESOLVED:         { color: C.success, bg: C.successLight,     label: "Resolved" },
  CLOSED:           { color: "#9ca3af", bg: "#f9fafb",          label: "Closed" },
  HUMAN_TAKEOVER:   { color: C.danger,  bg: C.dangerLight,      label: "Human Review" },
  ESCALATED:        { color: "#b91c1c", bg: "#fee2e2", label: "Escalated" },
  REOPENED:         { color: C.purple,  bg: C.purpleLight,      label: "Reopened" },
}
const priorityMeta: Record<string, { color: string; dot: string }> = {
  low:    { color: "#9ca3af", dot: "#d1d5db" },
  medium: { color: C.accent,  dot: C.accent },
  high:   { color: C.warning, dot: C.warning },
  urgent: { color: C.danger,  dot: C.danger },
}

function StatusBadge({ status }: { status: string }) {
  const m = statusMeta[status] || statusMeta.NEW
  return (
    <Chip label={m.label} size="small" sx={{
      bgcolor: m.bg, color: m.color, border: `1px solid ${m.color}22`,
      borderRadius: "6px", fontSize: 11, fontWeight: 600, px: 0.5,
    }} />
  )
}

function PriorityPill({ priority }: { priority: string }) {
  const m = priorityMeta[priority] || priorityMeta.medium
  return (
    <Box sx={{ display: "flex", alignItems: "center", gap: 0.6 }}>
      <Circle sx={{ fontSize: 7, color: m.dot }} />
      <Typography sx={{ fontSize: 11, color: m.color, fontWeight: 600, textTransform: "capitalize" }}>
        {priority}
      </Typography>
    </Box>
  )
}

// ── Notification Bell ───────────────────────────────────────────────────────
function NotificationBell({ userId }: { userId: string }) {
  const [notifs, setNotifs] = useState<any[]>([])
  const [anchor, setAnchor] = useState<HTMLElement | null>(null)

  const load = useCallback(async () => {
    try {
      const res = await fetch(`${API}/tickets/me/notifications?user_id=${userId}`)
      if (res.ok) setNotifs(await res.json())
    } catch {}
  }, [userId])

  useEffect(() => { load(); const id = setInterval(load, 30000); return () => clearInterval(id) }, [load])

  const unread = notifs.filter(n => !n.is_read).length

  const markRead = async (id: number) => {
    await fetch(`${API}/tickets/me/notifications/${id}/read`, { method: "POST" })
    setNotifs(n => n.map(x => x.id === id ? { ...x, is_read: true } : x))
  }

  const typeIcon: Record<string, React.ReactNode> = {
    success: <TaskAlt sx={{ fontSize: 16, color: C.success }} />,
    warning: <Warning sx={{ fontSize: 16, color: C.warning }} />,
    approval_required: <Pending sx={{ fontSize: 16, color: C.warning }} />,
    escalation: <Flag sx={{ fontSize: 16, color: C.danger }} />,
    info: <InfoOutlined sx={{ fontSize: 16, color: C.accent }} />,
    contest: <Flag sx={{ fontSize: 16, color: C.danger }} />,
  }

  return (
    <>
      <IconButton onClick={e => setAnchor(e.currentTarget)} size="small"
        sx={{ color: C.textMuted, "&:hover": { color: C.text, bgcolor: C.surfaceAlt } }}>
        <Badge badgeContent={unread || undefined} color="error"
          sx={{ "& .MuiBadge-badge": { fontSize: 9, minWidth: 15, height: 15 } }}>
          <Notifications sx={{ fontSize: 20 }} />
        </Badge>
      </IconButton>
      <Popover open={Boolean(anchor)} anchorEl={anchor} onClose={() => setAnchor(null)}
        anchorOrigin={{ vertical: "bottom", horizontal: "right" }}
        transformOrigin={{ vertical: "top", horizontal: "right" }}
        PaperProps={{ sx: { width: 360, maxHeight: 480, mt: 1, borderRadius: "12px", border: `1px solid ${C.border}`, boxShadow: "0 8px 24px rgba(0,0,0,.1)", overflow: "hidden" } }}>
        <Box sx={{ p: 2, display: "flex", justifyContent: "space-between", alignItems: "center", borderBottom: `1px solid ${C.border}` }}>
          <Typography sx={{ fontWeight: 700, fontSize: 14 }}>Notifications</Typography>
          {unread > 0 && <Chip label={`${unread} new`} size="small" sx={{ bgcolor: C.accentLight, color: C.accent, fontSize: 10 }} />}
        </Box>
        <Box sx={{ overflowY: "auto", maxHeight: 400 }}>
          {notifs.length === 0 ? (
            <Box sx={{ p: 3, textAlign: "center" }}>
              <TaskAlt sx={{ color: C.success, fontSize: 32, mb: 1 }} />
              <Typography sx={{ fontSize: 13, color: C.textMuted }}>All caught up!</Typography>
            </Box>
          ) : notifs.map(n => (
            <Box key={n.id} onClick={() => markRead(n.id)}
              sx={{ p: 2, display: "flex", gap: 1.5, cursor: "pointer", bgcolor: n.is_read ? "transparent" : "#f5f3ff",
                    borderBottom: `1px solid ${C.border}`, "&:hover": { bgcolor: C.surfaceAlt }, transition: "background .15s" }}>
              <Box sx={{ pt: 0.3 }}>{typeIcon[n.type] || <InfoOutlined sx={{ fontSize: 16 }} />}</Box>
              <Box sx={{ flex: 1, minWidth: 0 }}>
                <Typography sx={{ fontSize: 12, fontWeight: n.is_read ? 500 : 700, lineHeight: 1.4 }}>{n.title}</Typography>
                <Typography sx={{ fontSize: 11, color: C.textMuted, mt: 0.3, lineHeight: 1.4 }}>{n.message}</Typography>
                <Typography sx={{ fontSize: 10, color: C.textLight, mt: 0.5, fontFamily: C.mono }}>
                  {n.created_at ? new Date(n.created_at).toLocaleString() : ""}
                </Typography>
              </Box>
              {!n.is_read && <Box sx={{ width: 6, height: 6, borderRadius: "50%", bgcolor: C.accent, mt: 0.5, flexShrink: 0 }} />}
            </Box>
          ))}
        </Box>
      </Popover>
    </>
  )
}

// ── Agent pipeline trace ────────────────────────────────────────────────────
function AgentTrace({ ticketId }: { ticketId: string }) {
  const [trace, setTrace] = useState<any>(null)
  const [open, setOpen] = useState(false)

  useEffect(() => {
    if (open && !trace) fetchTicketTrace(ticketId).then(setTrace).catch(() => setTrace({ runs: [], approvals: [] }))
  }, [open, ticketId, trace])

  const stepColor: Record<string, string> = {
    triage: C.accent, policy_gate_leave: C.success, approval_gate: C.warning,
    workflow_execution: C.success, autonomous_resolution: C.purple, policy_answer: C.accent,
    task_decomposition: C.warning,
  }

  if (!trace && !open) return (
    <Button size="small" startIcon={<SmartToy sx={{ fontSize: 13 }} />} onClick={() => setOpen(true)}
      sx={{ fontSize: 11, color: C.textMuted, textTransform: "none", p: 0, minWidth: 0, "&:hover": { color: C.accent, bgcolor: "transparent" } }}>
      View agent trace
    </Button>
  )

  return (
    <Box sx={{ mt: 1 }}>
      <Box sx={{ display: "flex", alignItems: "center", gap: 0.5, cursor: "pointer" }} onClick={() => setOpen(!open)}>
        <SmartToy sx={{ fontSize: 13, color: C.accent }} />
        <Typography sx={{ fontSize: 11, color: C.accent, fontWeight: 600 }}>Agent Pipeline</Typography>
        {open ? <ExpandLess sx={{ fontSize: 13, color: C.accent }} /> : <ExpandMore sx={{ fontSize: 13, color: C.accent }} />}
      </Box>
      <Collapse in={open}>
        {!trace ? <CircularProgress size={12} sx={{ ml: 1, mt: 0.5 }} /> : (
          <Box sx={{ mt: 1.5, pl: 1.5, borderLeft: `2px solid ${C.border}` }}>
            {trace.runs?.slice(0, 1).map((run: any) => (
              <Box key={run.run_id}>
                {run.steps?.map((s: any, i: number) => (
                  <Box key={i} sx={{ display: "flex", gap: 1.5, mb: 1.5, alignItems: "flex-start" }}>
                    <Box sx={{ width: 20, height: 20, borderRadius: "50%",
                      bgcolor: `${stepColor[s.step_name] || "#6b7280"}22`,
                      display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0, mt: 0.1 }}>
                      <FiberManualRecord sx={{ fontSize: 8, color: stepColor[s.step_name] || "#6b7280" }} />
                    </Box>
                    <Box sx={{ flex: 1 }}>
                      <Typography sx={{ fontSize: 12, fontWeight: 600, fontFamily: C.mono }}>{s.step_name}</Typography>
                      <Typography sx={{ fontSize: 11, color: C.textMuted }}>{s.agent}</Typography>
                      {s.output?.recommendation && (
                        <Box sx={{ mt: 0.5, px: 1, py: 0.5, bgcolor: `${stepColor[s.step_name] || "#6b7280"}0d`, borderRadius: "6px", borderLeft: `2px solid ${stepColor[s.step_name] || "#6b7280"}` }}>
                          <Typography sx={{ fontSize: 11, color: C.text }}>→ {s.output.recommendation}</Typography>
                        </Box>
                      )}
                      {s.output?.summary && <Typography sx={{ fontSize: 11, color: C.textMuted, mt: 0.3 }}>{s.output.summary}</Typography>}
                      {s.tokens > 0 && <Typography sx={{ fontSize: 10, color: C.textLight, fontFamily: C.mono, mt: 0.3 }}>{s.tokens} tokens · {s.latency_ms}ms</Typography>}
                    </Box>
                  </Box>
                ))}
                {trace.approvals?.[0]?.agent_recommendation && (
                  <Box sx={{ mt: 1.5, p: 1.5, bgcolor: "#f5f3ff", borderRadius: "8px", border: `1px solid #c4b5fd` }}>
                    <Box sx={{ display: "flex", gap: 0.5, alignItems: "center", mb: 0.5 }}>
                      <SmartToy sx={{ fontSize: 13, color: C.accent }} />
                      <Typography sx={{ fontSize: 10, fontWeight: 700, color: C.accent, textTransform: "uppercase", letterSpacing: ".06em" }}>Agent Recommendation</Typography>
                    </Box>
                    <Typography sx={{ fontSize: 12, color: C.text, lineHeight: 1.5 }}>{trace.approvals[0].agent_recommendation}</Typography>
                  </Box>
                )}
              </Box>
            ))}
            {(!trace.runs?.length) && <Typography sx={{ fontSize: 12, color: C.textMuted }}>No pipeline data yet.</Typography>}
          </Box>
        )}
      </Collapse>
    </Box>
  )
}

// ── Ticket Timeline ─────────────────────────────────────────────────────────
function TicketTimeline({ events }: { events: any[] }) {
  const eventIcon: Record<string, React.ReactNode> = {
    CREATED:            <Add sx={{ fontSize: 13 }} />,
    TRIAGED:            <SmartToy sx={{ fontSize: 13 }} />,
    RESOLVED:           <TaskAlt sx={{ fontSize: 13 }} />,
    APPROVED:           <CheckCircle sx={{ fontSize: 13 }} />,
    REJECTED:           <Cancel sx={{ fontSize: 13 }} />,
    AGENT_DECISION:     <AutoAwesome sx={{ fontSize: 13 }} />,
    STATUS_CHANGE:      <ChevronRight sx={{ fontSize: 13 }} />,
    COMMENT:            <Chat sx={{ fontSize: 13 }} />,
    ATTACHMENT_ADDED:   <AttachFile sx={{ fontSize: 13 }} />,
    DECISION_CONTESTED: <Flag sx={{ fontSize: 13 }} />,
    REOPENED:           <Replay sx={{ fontSize: 13 }} />,
  }
  const eventColor: Record<string, string> = {
    CREATED: C.accent, TRIAGED: C.accent, RESOLVED: C.success, APPROVED: C.success,
    REJECTED: C.danger, AGENT_DECISION: C.purple, COMMENT: C.text,
    DECISION_CONTESTED: C.danger, REOPENED: C.warning,
  }

  return (
    <Box>
      {events.map((e, i) => {
        const color = eventColor[e.event_type] || C.textMuted
        return (
          <Box key={i} sx={{ display: "flex", gap: 1.5, mb: 2, alignItems: "flex-start" }}>
            <Box sx={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
              <Box sx={{ width: 26, height: 26, borderRadius: "50%", bgcolor: `${color}15`,
                display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0,
                border: `1.5px solid ${color}40`, color }}>
                {eventIcon[e.event_type] || <FiberManualRecord sx={{ fontSize: 8 }} />}
              </Box>
              {i < events.length - 1 && <Box sx={{ width: 1.5, flex: 1, bgcolor: C.border, mt: 0.5, minHeight: 16 }} />}
            </Box>
            <Box sx={{ flex: 1, pb: 0.5 }}>
              <Typography sx={{ fontSize: 12, fontWeight: 600, color: C.text }}>{e.description}</Typography>
              <Typography sx={{ fontSize: 10, color: C.textLight, fontFamily: C.mono, mt: 0.3 }}>
                {e.occurred_at ? new Date(e.occurred_at).toLocaleString() : ""} · {e.user_id}
              </Typography>
            </Box>
          </Box>
        )
      })}
    </Box>
  )
}

// ── Ticket Detail Panel ─────────────────────────────────────────────────────
function TicketDetail({ ticket, userId, onClose, onUpdate }: {
  ticket: any; userId: string; onClose: () => void; onUpdate: () => void
}) {
  const [comment, setComment] = useState("")
  const [posting, setPosting] = useState(false)
  const [contesting, setContesting] = useState(false)
  const [contestReason, setContestReason] = useState("")
  const [showContest, setShowContest] = useState(false)
  const [file, setFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [msg, setMsg] = useState("")
  const [detailTab, setDetailTab] = useState(0)
  const fileRef = useRef<HTMLInputElement>(null)

  const addComment = async () => {
    if (!comment.trim()) return
    setPosting(true)
    try {
      await fetch(`${API}/tickets/${ticket.id}/comment?comment=${encodeURIComponent(comment)}&user_id=${encodeURIComponent(userId)}`, { method: "POST" })
      setComment("")
      setMsg("Comment added")
      onUpdate()
    } finally { setPosting(false) }
  }

  const doReopen = async () => {
    await fetch(`${API}/tickets/${ticket.id}/reopen`, { method: "POST" })
    setMsg("Ticket reopened")
    onUpdate()
  }

  const doContest = async () => {
    if (!contestReason.trim()) return
    setContesting(true)
    try {
      await fetch(`${API}/tickets/${ticket.id}/contest?reason=${encodeURIComponent(contestReason)}&user_id=${encodeURIComponent(userId)}`, { method: "POST" })
      setShowContest(false)
      setMsg("Decision contested — HR will review within 1 business day")
      onUpdate()
    } finally { setContesting(false) }
  }

  const uploadFile = async () => {
    if (!file) return
    setUploading(true)
    try {
      const fd = new FormData()
      fd.append("file", file)
      fd.append("user_id", userId)
      const res = await fetch(`${API}/tickets/${ticket.id}/attachments`, { method: "POST", body: fd })
      if (!res.ok) { const e = await res.json(); throw new Error(e.detail) }
      setFile(null); if (fileRef.current) fileRef.current.value = ""
      setMsg("File attached successfully")
      onUpdate()
    } catch (e: any) { setMsg(`Upload failed: ${e.message}`) }
    finally { setUploading(false) }
  }

  const isOwn = ticket.owner === userId
  const canReopen = ["RESOLVED", "CLOSED"].includes(ticket.status) && isOwn
  const canContest = ["RESOLVED", "WAITING_APPROVAL"].includes(ticket.status) && isOwn

  return (
    <Box sx={{ height: "100%", display: "flex", flexDirection: "column", bgcolor: C.surface }}>
      {/* Header */}
      <Box sx={{ px: 2.5, py: 2, borderBottom: `1px solid ${C.border}`, display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
        <Box sx={{ flex: 1, minWidth: 0, pr: 1 }}>
          <Typography sx={{ fontSize: 10, fontFamily: C.mono, color: C.textLight, mb: 0.3 }}>{ticket.id}</Typography>
          <Typography sx={{ fontWeight: 700, fontSize: 15, lineHeight: 1.3, color: C.text }}>{ticket.title}</Typography>
          <Box sx={{ display: "flex", gap: 1, mt: 0.8, flexWrap: "wrap" }}>
            <StatusBadge status={ticket.status} />
            <PriorityPill priority={ticket.priority} />
            <Chip label={ticket.category} size="small" sx={{ bgcolor: C.surfaceAlt, color: C.textMuted, fontSize: 10, borderRadius: "6px" }} />
          </Box>
        </Box>
        <IconButton size="small" onClick={onClose} sx={{ color: C.textMuted }}><Close sx={{ fontSize: 16 }} /></IconButton>
      </Box>

      {/* Tab bar */}
      <Tabs value={detailTab} onChange={(_, v) => setDetailTab(v)}
        sx={{
          minHeight: 38, px: 2,
          borderBottom: `1px solid ${C.border}`,
          "& .MuiTab-root": { minHeight: 38, fontSize: 12, textTransform: "none", fontWeight: 600, py: 0, color: C.textMuted },
          "& .Mui-selected": { color: C.accent },
          "& .MuiTabs-indicator": { bgcolor: C.accent },
        }}>
        <Tab label="Overview" id="detail-tab-0" aria-controls="detail-panel-0" />
        <Tab label="Agent Pipeline" id="detail-tab-1" aria-controls="detail-panel-1"
          icon={<SmartToy sx={{ fontSize: 13 }} />} iconPosition="start" />
      </Tabs>

      {/* Agent Pipeline tab */}
      {detailTab === 1 && (
        <Box role="tabpanel" id="detail-panel-1" aria-labelledby="detail-tab-1"
          sx={{ flex: 1, overflowY: "auto" }}>
          <AgentPipeline ticketId={ticket.id} ticketTitle={ticket.title} />
        </Box>
      )}

      {/* Overview tab */}
      {detailTab === 0 && <Box role="tabpanel" id="detail-panel-0" aria-labelledby="detail-tab-0" sx={{ flex: 1, overflowY: "auto", px: 2.5, py: 2 }}>
        {msg && <Alert severity="success" onClose={() => setMsg("")} sx={{ mb: 2, borderRadius: "8px", fontSize: 12 }}>{msg}</Alert>}

        {/* Description */}
        {ticket.description && (
          <Box sx={{ mb: 2.5 }}>
            <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.textLight, textTransform: "uppercase", letterSpacing: ".06em", mb: 0.8 }}>Description</Typography>
            <Typography sx={{ fontSize: 13, color: C.textMuted, lineHeight: 1.6 }}>{ticket.description}</Typography>
          </Box>
        )}

        {/* Meta grid */}
        <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 1.5, mb: 2.5 }}>
          {[
            ["Submitted by", ticket.owner],
            ["Created", ticket.created_at ? new Date(ticket.created_at).toLocaleDateString() : "—"],
            ["Due date", ticket.due_date ? new Date(ticket.due_date).toLocaleDateString() : "—"],
            ["Assigned to", ticket.assigned_to || "Agent"],
          ].map(([label, val]) => (
            <Box key={label} sx={{ px: 1.5, py: 1, bgcolor: C.surfaceAlt, borderRadius: "8px" }}>
              <Typography sx={{ fontSize: 10, color: C.textLight, fontWeight: 600, textTransform: "uppercase", letterSpacing: ".05em" }}>{label}</Typography>
              <Typography sx={{ fontSize: 12, fontWeight: 600, color: C.text, mt: 0.2 }}>{val}</Typography>
            </Box>
          ))}
        </Box>

        {/* Agent trace */}
        <Box sx={{ mb: 2.5 }}>
          <Divider sx={{ mb: 1.5 }} />
          <AgentTrace ticketId={ticket.id} />
        </Box>

        {/* Timeline */}
        {ticket.history?.length > 0 && (
          <Box sx={{ mb: 2.5 }}>
            <Divider sx={{ mb: 1.5 }} />
            <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.textLight, textTransform: "uppercase", letterSpacing: ".06em", mb: 1.5 }}>History</Typography>
            <TicketTimeline events={ticket.history.slice().reverse()} />
          </Box>
        )}

        <Divider sx={{ mb: 2 }} />

        {/* Comment */}
        <Box sx={{ mb: 2 }}>
          <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.textLight, textTransform: "uppercase", letterSpacing: ".06em", mb: 1 }}>Add Comment</Typography>
          <TextField fullWidth multiline rows={2} placeholder="Follow up or provide more detail…"
            value={comment} onChange={e => setComment(e.target.value)}
            inputProps={{ maxLength: 500, "aria-label": "Add comment" }}
            sx={{ mb: 1, "& .MuiOutlinedInput-root": { borderRadius: "8px", fontSize: 13 } }} />
          <Button size="small" variant="contained" endIcon={<Send sx={{ fontSize: 13 }} />}
            disabled={!comment.trim() || posting} onClick={addComment}
            sx={{ bgcolor: C.accent, borderRadius: "8px", textTransform: "none", fontSize: 12, fontWeight: 600 }}>
            {posting ? "Posting…" : "Post Comment"}
          </Button>
        </Box>

        {/* Attachment */}
        <Box sx={{ mb: 2 }}>
          <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.textLight, textTransform: "uppercase", letterSpacing: ".06em", mb: 1 }}>Attach Document</Typography>
          <Typography sx={{ fontSize: 11, color: C.textMuted, mb: 1 }}>PDF, PNG, JPG, DOCX — max 5 MB. Files are treated as untrusted input.</Typography>
          <Box sx={{ display: "flex", gap: 1, alignItems: "center" }}>
            <input ref={fileRef} type="file" accept=".pdf,.png,.jpg,.jpeg,.docx,.txt"
              style={{ display: "none" }} id={`file-${ticket.id}`}
              aria-label="Upload supporting document"
              onChange={e => setFile(e.target.files?.[0] || null)} />
            <label htmlFor={`file-${ticket.id}`}>
              <Button component="span" size="small" variant="outlined" startIcon={<Upload sx={{ fontSize: 13 }} />}
                sx={{ borderRadius: "8px", textTransform: "none", fontSize: 12, borderColor: C.borderDark }}>
                Choose File
              </Button>
            </label>
            {file && <Typography sx={{ fontSize: 11, color: C.textMuted }}>{file.name}</Typography>}
            {file && (
              <Button size="small" variant="contained" onClick={uploadFile} disabled={uploading}
                sx={{ bgcolor: C.accent, borderRadius: "8px", textTransform: "none", fontSize: 12 }}>
                {uploading ? "Uploading…" : "Upload"}
              </Button>
            )}
          </Box>
        </Box>

        {/* Actions */}
        {(canReopen || canContest) && (
          <Box sx={{ mb: 2 }}>
            <Divider sx={{ mb: 2 }} />
            <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.textLight, textTransform: "uppercase", letterSpacing: ".06em", mb: 1.5 }}>Actions</Typography>
            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
              {canReopen && (
                <Button size="small" variant="outlined" startIcon={<Replay sx={{ fontSize: 13 }} />}
                  onClick={doReopen}
                  sx={{ borderRadius: "8px", textTransform: "none", fontSize: 12, borderColor: C.warning, color: C.warning }}>
                  Reopen Ticket
                </Button>
              )}
              {canContest && !showContest && (
                <Button size="small" variant="outlined" startIcon={<Flag sx={{ fontSize: 13 }} />}
                  onClick={() => setShowContest(true)}
                  sx={{ borderRadius: "8px", textTransform: "none", fontSize: 12, borderColor: C.danger, color: C.danger }}>
                  Contest Decision
                </Button>
              )}
            </Stack>
            {showContest && (
              <Box sx={{ mt: 1.5, p: 1.5, bgcolor: C.dangerLight, borderRadius: "8px", border: `1px solid ${C.danger}30` }}>
                <Typography sx={{ fontSize: 12, fontWeight: 600, mb: 1, color: C.danger }}>Contest AI Decision</Typography>
                <Typography sx={{ fontSize: 11, color: C.textMuted, mb: 1 }}>
                  Your request will be assigned to an HR officer for human review within 1 business day.
                </Typography>
                <TextField fullWidth size="small" placeholder="Explain why you disagree with this decision…"
                  value={contestReason} onChange={e => setContestReason(e.target.value)}
                  inputProps={{ minLength: 10, maxLength: 500, "aria-label": "Contest reason" }}
                  sx={{ mb: 1, "& .MuiOutlinedInput-root": { borderRadius: "8px", fontSize: 12 } }} />
                <Stack direction="row" spacing={1}>
                  <Button size="small" variant="contained" onClick={doContest}
                    disabled={contestReason.length < 10 || contesting}
                    sx={{ bgcolor: C.danger, borderRadius: "8px", textTransform: "none", fontSize: 12 }}>
                    {contesting ? "Submitting…" : "Submit Contest"}
                  </Button>
                  <Button size="small" onClick={() => setShowContest(false)}
                    sx={{ borderRadius: "8px", textTransform: "none", fontSize: 12, color: C.textMuted }}>
                    Cancel
                  </Button>
                </Stack>
              </Box>
            )}
          </Box>
        )}
      </Box>}
    </Box>
  )
}

// ── Ticket table with filters ───────────────────────────────────────────────
function TicketTable({ tickets, loading, userId, onUpdate }: {
  tickets: any[]; loading: boolean; userId: string; onUpdate: () => void
}) {
  const [selected, setSelected] = useState<any>(null)
  const [statusFilter, setStatusFilter] = useState("ALL")
  const [search, setSearch] = useState("")
  const [catFilter, setCatFilter] = useState("ALL")

  const cats = ["ALL", ...Array.from(new Set(tickets.map(t => t.category))).sort()]
  const filtered = tickets.filter(t => {
    if (statusFilter !== "ALL" && t.status !== statusFilter) return false
    if (catFilter !== "ALL" && t.category !== catFilter) return false
    if (search && !`${t.title} ${t.id}`.toLowerCase().includes(search.toLowerCase())) return false
    return true
  })

  const handleUpdate = () => {
    onUpdate()
    if (selected) {
      fetchTickets({ user_id: userId }).then(all => {
        const updated = all.find(t => t.id === selected.id)
        if (updated) setSelected(updated)
      }).catch(() => {})
    }
  }

  return (
    <Box sx={{ display: "flex", gap: 2, minHeight: 400 }}>
      {/* Table side */}
      <Box sx={{ flex: 1, minWidth: 0 }}>
        <Box sx={{ display: "flex", gap: 1.5, mb: 2, alignItems: "center", flexWrap: "wrap" }}>
          <TextField size="small" placeholder="Search tickets…" value={search}
            onChange={e => setSearch(e.target.value)}
            inputProps={{ "aria-label": "Search tickets" }}
            sx={{ minWidth: 200, "& .MuiOutlinedInput-root": { borderRadius: "8px", fontSize: 13, bgcolor: C.surface } }} />
          <FormControl size="small" sx={{ minWidth: 120 }}>
            <Select value={statusFilter} onChange={e => setStatusFilter(e.target.value as string)}
              sx={{ borderRadius: "8px", fontSize: 12, bgcolor: C.surface }}>
              {["ALL", "NEW", "TRIAGED", "IN_PROGRESS", "WAITING_APPROVAL", "RESOLVED", "CLOSED"].map(s => (
                <MenuItem key={s} value={s} sx={{ fontSize: 12 }}>{s === "ALL" ? "All Status" : s.replace("_", " ")}</MenuItem>
              ))}
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 120 }}>
            <Select value={catFilter} onChange={e => setCatFilter(e.target.value as string)}
              sx={{ borderRadius: "8px", fontSize: 12, bgcolor: C.surface }}>
              {cats.map(c => <MenuItem key={c} value={c} sx={{ fontSize: 12 }}>{c === "ALL" ? "All Categories" : c}</MenuItem>)}
            </Select>
          </FormControl>
          <Box sx={{ ml: "auto" }}>
            <Typography sx={{ fontSize: 12, color: C.textMuted }}>{filtered.length} ticket{filtered.length !== 1 ? "s" : ""}</Typography>
          </Box>
        </Box>

        {loading ? (
          <Box sx={{ py: 6, textAlign: "center" }}><CircularProgress size={28} sx={{ color: C.accent }} /></Box>
        ) : filtered.length === 0 ? (
          <Box sx={{ py: 6, textAlign: "center" }}>
            <Assignment sx={{ fontSize: 36, color: C.border, mb: 1 }} />
            <Typography sx={{ color: C.textMuted, fontSize: 14 }}>No tickets found</Typography>
          </Box>
        ) : (
          <Box sx={{ border: `1px solid ${C.border}`, borderRadius: "10px", overflow: "hidden", bgcolor: C.surface }}>
            <Table size="small" aria-label="Tickets table">
              <TableHead>
                <TableRow sx={{ bgcolor: C.surfaceAlt }}>
                  {["ID", "Title", "Category", "Priority", "Status", "Date"].map(h => (
                    <TableCell key={h} scope="col" sx={{ fontWeight: 700, fontSize: 11, color: C.textMuted, textTransform: "uppercase", letterSpacing: ".05em", py: 1.2 }}>{h}</TableCell>
                  ))}
                </TableRow>
              </TableHead>
              <TableBody>
                {filtered.map(t => (
                  <TableRow key={t.id} hover onClick={() => setSelected(selected?.id === t.id ? null : t)}
                    sx={{ cursor: "pointer", bgcolor: selected?.id === t.id ? C.accentLight : "transparent",
                          transition: "background .15s", "&:last-child td": { border: 0 } }}>
                    <TableCell sx={{ fontFamily: C.mono, fontSize: 11, color: C.textMuted, py: 1.2, whiteSpace: "nowrap" }}>{t.id}</TableCell>
                    <TableCell sx={{ py: 1.2, maxWidth: 220 }}>
                      <Typography sx={{ fontSize: 13, fontWeight: 600, color: C.text, lineHeight: 1.3 }}>{t.title}</Typography>
                      {t.description && <Typography sx={{ fontSize: 11, color: C.textMuted, mt: 0.2, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{t.description}</Typography>}
                    </TableCell>
                    <TableCell sx={{ py: 1.2 }}>
                      <Chip label={t.category} size="small" sx={{ bgcolor: C.surfaceAlt, color: C.textMuted, fontSize: 10, borderRadius: "6px" }} />
                    </TableCell>
                    <TableCell sx={{ py: 1.2 }}><PriorityPill priority={t.priority} /></TableCell>
                    <TableCell sx={{ py: 1.2 }}><StatusBadge status={t.status} /></TableCell>
                    <TableCell sx={{ py: 1.2 }}>
                      <Typography sx={{ fontSize: 11, color: C.textMuted, whiteSpace: "nowrap" }}>
                        {t.created_at ? new Date(t.created_at).toLocaleDateString() : "—"}
                      </Typography>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box>
        )}
      </Box>

      {/* Detail panel */}
      {selected && (
        <Box sx={{ width: 400, flexShrink: 0, border: `1px solid ${C.border}`, borderRadius: "10px", overflow: "hidden" }}>
          <TicketDetail ticket={selected} userId={userId} onClose={() => setSelected(null)} onUpdate={handleUpdate} />
        </Box>
      )}
    </Box>
  )
}

// ── New Request Form ────────────────────────────────────────────────────────
function NewRequestForm({ userId, onCreated }: { userId: string; onCreated: () => void }) {
  const [form, setForm] = useState({ title: "", description: "", category: "leave", priority: "medium" })
  const [loading, setLoading] = useState(false)
  const [success, setSuccess] = useState("")
  const [err, setErr] = useState("")
  const [dupes, setDupes] = useState<any[]>([])
  const [checkingDupe, setCheckingDupe] = useState(false)
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  // Duplicate detection
  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current)
    if (form.title.trim().length < 10) { setDupes([]); return }
    debounceRef.current = setTimeout(async () => {
      setCheckingDupe(true)
      try {
        const res = await fetch(`${API}/tickets/check-duplicate?title=${encodeURIComponent(form.title)}&user_id=${encodeURIComponent(userId)}`)
        if (res.ok) { const d = await res.json(); setDupes(d.duplicates || []) }
      } finally { setCheckingDupe(false) }
    }, 600)
  }, [form.title, userId])

  const submit = async () => {
    if (!form.title.trim()) { setErr("Title is required"); return }
    setLoading(true); setErr(""); setSuccess("")
    try {
      const t = await createTicketAPI({ ...form, employee_id: userId })
      setSuccess(`Ticket ${t.id} submitted — the agent pipeline has started processing.`)
      setForm({ title: "", description: "", category: "leave", priority: "medium" })
      setDupes([])
      setTimeout(onCreated, 2000)
    } catch (e: any) { setErr(e.message || "Submission failed — please try again.") }
    finally { setLoading(false) }
  }

  const categoryInfo: Record<string, { desc: string; auto: boolean }> = {
    leave:      { desc: "Requests ≤3 days are auto-approved by the agent if your balance allows.", auto: true },
    salary:     { desc: "Salary & payroll issues are reviewed by HR. Agent attaches a policy recommendation.", auto: false },
    access:     { desc: "Password resets resolve automatically. VPN access goes to manager for approval.", auto: true },
    policy:     { desc: "Policy questions are answered automatically from approved company documents.", auto: true },
    benefits:   { desc: "Benefits queries are answered from approved policy documents.", auto: true },
    grievance:  { desc: "Grievances are confidentially routed to HR — no AI handling.", auto: false },
    onboarding: { desc: "Onboarding steps are processed automatically by the workflow agent.", auto: true },
    compliance: { desc: "Compliance requests are reviewed by HR after agent policy check.", auto: false },
  }

  const catInfo = categoryInfo[form.category] || categoryInfo.policy

  return (
    <Box sx={{ maxWidth: 580 }}>
      {success && (
        <Alert severity="success" icon={<TaskAlt />}
          sx={{ mb: 2.5, borderRadius: "10px" }}>
          {success}
        </Alert>
      )}
      {err && (
        <Alert severity="error" onClose={() => setErr("")} sx={{ mb: 2.5, borderRadius: "10px" }}>
          {err}
        </Alert>
      )}

      {dupes.length > 0 && (
        <Alert severity="warning" icon={<ContentCopy sx={{ fontSize: 16 }} />}
          sx={{ mb: 2.5, borderRadius: "10px", fontSize: 12 }}>
          <Typography sx={{ fontWeight: 700, mb: 0.5, fontSize: 12 }}>Possible duplicates found</Typography>
          {dupes.map(d => (
            <Box key={d.id} sx={{ display: "flex", justifyContent: "space-between", py: 0.3 }}>
              <Typography sx={{ fontSize: 11 }}>{d.id}: {d.title}</Typography>
              <StatusBadge status={d.status} />
            </Box>
          ))}
          <Typography sx={{ fontSize: 11, mt: 0.5, color: C.textMuted }}>You can still submit — the system will link related tickets automatically.</Typography>
        </Alert>
      )}

      <FormControl fullWidth sx={{ mb: 2 }}>
        <InputLabel>Request Category</InputLabel>
        <Select value={form.category} label="Request Category"
          onChange={e => setForm(f => ({ ...f, category: e.target.value as string }))}
          sx={{ borderRadius: "10px" }}>
          {Object.keys(categoryInfo).map(c => (
            <MenuItem key={c} value={c}>
              <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                <Typography sx={{ textTransform: "capitalize", fontSize: 13 }}>{c}</Typography>
                {categoryInfo[c].auto && <Chip label="auto" size="small" sx={{ bgcolor: C.successLight, color: C.success, fontSize: 9, height: 16 }} />}
              </Box>
            </MenuItem>
          ))}
        </Select>
      </FormControl>

      <Alert severity={catInfo.auto ? "success" : "info"} icon={<SmartToy sx={{ fontSize: 16 }} />}
        sx={{ mb: 2.5, borderRadius: "10px", fontSize: 12 }}>
        {catInfo.desc}
      </Alert>

      <TextField fullWidth label="Title" value={form.title} onChange={e => setForm(f => ({ ...f, title: e.target.value }))}
        placeholder="e.g. Need 3 days annual leave for family trip"
        inputProps={{ maxLength: 200, "aria-label": "Ticket title", "aria-required": "true" }}
        sx={{ mb: 2, "& .MuiOutlinedInput-root": { borderRadius: "10px" } }}
        InputProps={{ endAdornment: checkingDupe ? <CircularProgress size={14} /> : undefined }} />

      <TextField fullWidth multiline rows={3} label="Details (optional)"
        value={form.description} onChange={e => setForm(f => ({ ...f, description: e.target.value }))}
        placeholder="Provide dates, context or any relevant information…"
        inputProps={{ maxLength: 1000, "aria-label": "Request details" }}
        sx={{ mb: 2, "& .MuiOutlinedInput-root": { borderRadius: "10px" } }} />

      <FormControl fullWidth sx={{ mb: 3 }}>
        <InputLabel>Priority</InputLabel>
        <Select value={form.priority} label="Priority"
          onChange={e => setForm(f => ({ ...f, priority: e.target.value as string }))}
          sx={{ borderRadius: "10px" }}>
          {["low", "medium", "high", "urgent"].map(p => (
            <MenuItem key={p} value={p}>
              <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                <Circle sx={{ fontSize: 8, color: priorityMeta[p].dot }} />
                <Typography sx={{ textTransform: "capitalize", fontSize: 13 }}>{p}</Typography>
              </Box>
            </MenuItem>
          ))}
        </Select>
      </FormControl>

      <Button fullWidth variant="contained" onClick={submit} disabled={loading || !form.title.trim()}
        startIcon={loading ? <CircularProgress size={15} sx={{ color: "white" }} /> : <Add />}
        sx={{ bgcolor: C.accent, borderRadius: "10px", py: 1.4, fontSize: 14, fontWeight: 700,
              textTransform: "none", "&:hover": { bgcolor: "#4338ca" }, "&:disabled": { bgcolor: `${C.accent}60` } }}>
        {loading ? "Submitting…" : "Submit Request"}
      </Button>
    </Box>
  )
}

// ── Gemini Chat Interface ───────────────────────────────────────────────────
function ChatInterface({ user, onCreateTicket, onMessageSent }: { user: any; onCreateTicket: (category: string) => void; onMessageSent?: () => void }) {
  const chatKey = `hiredesk_chat_${user.id}`
  const [messages, setMessages] = useState<ChatMessage[]>(() => {
    try {
      const saved = localStorage.getItem(`hiredesk_chat_${user.id}`)
      if (saved) {
        const parsed = JSON.parse(saved)
        if (Array.isArray(parsed) && parsed.length > 0)
          return parsed.map((m: any) => ({ ...m, timestamp: new Date(m.timestamp) }))
      }
    } catch {}
    return [{
      role: "model" as const,
      text: `Hello ${user.name?.split(" ")[0] || user.id}! 👋 I'm HireDesk AI, your HR assistant.\n\nI can help you with leave requests, payroll questions, IT access, policy queries, benefits, and more.\n\nWhat do you need help with today?`,
      timestamp: new Date(),
    }]
  })
  const [input, setInput] = useState("")
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    try { localStorage.setItem(chatKey, JSON.stringify(messages.slice(-100))) } catch {}
  }, [messages, chatKey])

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }) }, [messages])

  const send = async () => {
    if (!input.trim() || loading) return
    const userMsg: ChatMessage = { role: "user", text: input, timestamp: new Date() }
    setMessages(m => [...m, userMsg])
    setInput("")
    setLoading(true)
    try {
      const reply = await sendGeminiMessage(messages, input, user.id)
      setMessages(m => [...m, reply])
      onMessageSent?.()
    } finally { setLoading(false) }
  }

  const formatText = (text: string) => {
    return text.split("\n").map((line, i) => {
      if (line.startsWith("**") && line.endsWith("**")) {
        return <Typography key={i} sx={{ fontWeight: 700, fontSize: 13, mt: i > 0 ? 0.8 : 0 }}>{line.slice(2, -2)}</Typography>
      }
      if (line.startsWith("• ")) {
        return <Typography key={i} sx={{ fontSize: 13, pl: 1.5, "&::before": { content: '"•"', mr: 0.5, color: C.accent } }}>{line.slice(2)}</Typography>
      }
      if (line.trim() === "") return <Box key={i} sx={{ height: 6 }} />
      // Bold inline
      const parts = line.split(/(\*\*[^*]+\*\*)/g)
      return (
        <Typography key={i} sx={{ fontSize: 13, lineHeight: 1.6 }}>
          {parts.map((p, j) => p.startsWith("**") ? <strong key={j}>{p.slice(2, -2)}</strong> : p)}
        </Typography>
      )
    })
  }

  return (
    <Box sx={{ display: "flex", flexDirection: "column", height: "100%", bgcolor: C.surface, borderRadius: "12px", border: `1px solid ${C.border}`, overflow: "hidden" }}>
      {/* Header */}
      <Box sx={{ px: 2.5, py: 1.8, borderBottom: `1px solid ${C.border}`, display: "flex", alignItems: "center", gap: 1.5, bgcolor: C.surfaceAlt }}>
        <Box sx={{ width: 32, height: 32, borderRadius: "50%", bgcolor: C.accentLight, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <SmartToy sx={{ fontSize: 18, color: C.accent }} />
        </Box>
        <Box>
          <Typography sx={{ fontWeight: 700, fontSize: 14 }}>HireDesk AI Assistant</Typography>
          <Box sx={{ display: "flex", alignItems: "center", gap: 0.5 }}>
            <Circle sx={{ fontSize: 7, color: C.success }} />
            <Typography sx={{ fontSize: 11, color: C.textMuted }}>
              {import.meta.env.VITE_GEMINI_API_KEY && import.meta.env.VITE_GEMINI_API_KEY !== "your_gemini_api_key_here" ? "Powered by Gemini" : "Smart HR Assistant"}
            </Typography>
          </Box>
        </Box>
      </Box>

      {/* Messages */}
      <Box sx={{ flex: 1, overflowY: "auto", p: 2, display: "flex", flexDirection: "column", gap: 1.5 }}>
        {messages.map((m, i) => (
          <Box key={i} sx={{ display: "flex", justifyContent: m.role === "user" ? "flex-end" : "flex-start", gap: 1 }}>
            {m.role === "model" && (
              <Box sx={{ width: 28, height: 28, borderRadius: "50%", bgcolor: C.accentLight, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0, mt: 0.3 }}>
                <SmartToy sx={{ fontSize: 15, color: C.accent }} />
              </Box>
            )}
            <Box sx={{ maxWidth: "78%" }}>
              <Box sx={{
                px: 1.8, py: 1.2, borderRadius: m.role === "user" ? "16px 16px 4px 16px" : "4px 16px 16px 16px",
                bgcolor: m.role === "user" ? C.accent : C.surfaceAlt,
                color: m.role === "user" ? "white" : C.text,
              }}>
                {m.role === "model" ? formatText(m.text) : (
                  <Typography sx={{ fontSize: 13, lineHeight: 1.6, color: "white" }}>{m.text}</Typography>
                )}
              </Box>
              <Typography sx={{ fontSize: 10, color: C.textLight, mt: 0.3, px: 0.5 }}>
                {m.timestamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
              </Typography>
              {m.role === "model" && m.ticketSuggestion && (
                <Button size="small" variant="outlined" startIcon={<Add sx={{ fontSize: 13 }} />}
                  onClick={() => onCreateTicket(m.ticketSuggestion!.category)}
                  sx={{ mt: 0.5, borderRadius: "8px", textTransform: "none", fontSize: 11, borderColor: C.accent, color: C.accent }}>
                  Create ticket for this
                </Button>
              )}
            </Box>
          </Box>
        ))}
        {loading && (
          <Box sx={{ display: "flex", gap: 1, alignItems: "center" }}>
            <Box sx={{ width: 28, height: 28, borderRadius: "50%", bgcolor: C.accentLight, display: "flex", alignItems: "center", justifyContent: "center" }}>
              <SmartToy sx={{ fontSize: 15, color: C.accent }} />
            </Box>
            <Box sx={{ px: 1.8, py: 1.2, borderRadius: "4px 16px 16px 16px", bgcolor: C.surfaceAlt }}>
              <Box sx={{ display: "flex", gap: 0.5, alignItems: "center" }}>
                {[0, 1, 2].map(d => (
                  <Box key={d} sx={{ width: 6, height: 6, borderRadius: "50%", bgcolor: C.textMuted,
                    animation: "pulse 1.4s ease-in-out infinite", animationDelay: `${d * 0.2}s`,
                    "@keyframes pulse": { "0%,80%,100%": { opacity: 0.3 }, "40%": { opacity: 1 } } }} />
                ))}
              </Box>
            </Box>
          </Box>
        )}
        <div ref={bottomRef} />
      </Box>

      {/* Input */}
      <Box sx={{ px: 2, py: 1.5, borderTop: `1px solid ${C.border}`, display: "flex", gap: 1 }}>
        <TextField fullWidth size="small" placeholder="Ask about leave, salary, policies, benefits…"
          value={input} onChange={e => setInput(e.target.value)}
          onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send() } }}
          disabled={loading}
          inputProps={{ "aria-label": "Chat message" }}
          sx={{ "& .MuiOutlinedInput-root": { borderRadius: "10px", fontSize: 13 } }} />
        <IconButton onClick={send} disabled={!input.trim() || loading}
          sx={{ bgcolor: C.accent, color: "white", borderRadius: "10px", width: 40, height: 40,
                "&:hover": { bgcolor: "#4338ca" }, "&:disabled": { bgcolor: C.border } }}>
          <Send sx={{ fontSize: 16 }} />
        </IconButton>
      </Box>
    </Box>
  )
}

// ── Leave Balance ───────────────────────────────────────────────────────────
function LeaveBalanceView({ userId }: { userId: string }) {
  const [balance, setBalance] = useState<any>(null)

  useEffect(() => {
    fetchLeaveBalance(userId)
      .then(setBalance)
      .catch(() => setBalance({ annual: 20, sick: 10, casual: 5 }))
  }, [userId])

  if (!balance) return <CircularProgress size={22} sx={{ color: C.accent }} />

  const types = [
    { key: "annual", label: "Annual Leave",  color: C.accent,   total: 20 },
    { key: "sick",   label: "Sick Leave",    color: C.success,  total: 10 },
    { key: "casual", label: "Casual Leave",  color: C.warning,  total: 5 },
  ]

  return (
    <Box>
      <Grid container spacing={2} sx={{ mb: 3 }}>
        {types.map(t => {
          const avail = balance[t.key] ?? 0
          const pct = Math.round((avail / t.total) * 100)
          return (
            <Grid size={{ xs: 12, sm: 4 }} key={t.key}>
              <Card sx={{ border: `1px solid ${C.border}`, borderRadius: "12px", boxShadow: "none" }}>
                <CardContent sx={{ p: 2.5, "&:last-child": { pb: 2.5 } }}>
                  <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.textMuted, textTransform: "uppercase", letterSpacing: ".06em" }}>{t.label}</Typography>
                  <Box sx={{ display: "flex", alignItems: "baseline", gap: 0.8, mt: 1 }}>
                    <Typography sx={{ fontSize: 36, fontWeight: 800, color: t.color, lineHeight: 1 }}>{avail}</Typography>
                    <Typography sx={{ fontSize: 13, color: C.textMuted }}>/ {t.total} days</Typography>
                  </Box>
                  <LinearProgress variant="determinate" value={pct}
                    sx={{ mt: 1.5, height: 6, borderRadius: 3, bgcolor: `${t.color}20`,
                          "& .MuiLinearProgress-bar": { bgcolor: t.color, borderRadius: 3 } }} />
                  <Typography sx={{ fontSize: 11, color: C.textLight, mt: 0.8 }}>{pct}% available</Typography>
                </CardContent>
              </Card>
            </Grid>
          )
        })}
      </Grid>
      <Alert severity="info" icon={<SmartToy sx={{ fontSize: 16 }} />} sx={{ borderRadius: "10px", fontSize: 12 }}>
        Requests of <strong>≤3 days</strong> with sufficient balance are <strong>auto-approved</strong> by the agent — no waiting required.
        Larger requests go to your manager with an agent recommendation attached.
      </Alert>
    </Box>
  )
}

// ── Approval Queue ──────────────────────────────────────────────────────────
function ApprovalQueue({ userId, onRefresh }: { userId: string; onRefresh?: () => void }) {
  const [approvals, setApprovals] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [acting, setActing] = useState<number | null>(null)
  const [err, setErr] = useState("")

  const load = useCallback(async () => {
    setLoading(true)
    try { setApprovals(await fetchApprovals({ approver_id: userId, status: "PENDING" })) }
    catch { setApprovals([]) }
    finally { setLoading(false) }
  }, [userId])

  useEffect(() => { load() }, [load])

  const decide = async (id: number, action: "APPROVE" | "REJECT") => {
    setErr(""); setActing(id)
    try { await decideApproval(id, action, userId); await load(); onRefresh?.() }
    catch (e: any) { setErr(e.message || "Action failed") }
    finally { setActing(null) }
  }

  if (loading) return <Box sx={{ py: 4, textAlign: "center" }}><CircularProgress size={24} sx={{ color: C.accent }} /></Box>
  if (!approvals.length) return (
    <Box sx={{ py: 6, textAlign: "center" }}>
      <TaskAlt sx={{ fontSize: 40, color: C.success, mb: 1 }} />
      <Typography sx={{ color: C.textMuted, fontSize: 14 }}>All caught up — no pending approvals</Typography>
    </Box>
  )

  return (
    <Box>
      {err && <Alert severity="error" onClose={() => setErr("")} sx={{ mb: 2, borderRadius: "10px" }}>{err}</Alert>}
      {approvals.map(a => (
        <Card key={a.id} sx={{ mb: 2, border: `1px solid ${C.border}`, borderRadius: "12px", boxShadow: "none" }}>
          <CardContent sx={{ p: 2.5 }}>
            <Box sx={{ display: "flex", justifyContent: "space-between", mb: 1.5 }}>
              <Box>
                <Typography sx={{ fontSize: 10, color: C.textLight, fontFamily: C.mono }}>#{a.id} · {a.ticket_id}</Typography>
                <Typography sx={{ fontWeight: 700, fontSize: 15, mt: 0.3, color: C.text }}>{a.reason}</Typography>
                <Typography sx={{ fontSize: 12, color: C.textMuted, mt: 0.3 }}>
                  Requested by <strong>{a.requester_id}</strong> · {a.created_at ? new Date(a.created_at).toLocaleDateString() : ""}
                </Typography>
              </Box>
              <Chip label="Pending" size="small" sx={{ bgcolor: C.warningLight, color: C.warning, fontWeight: 600, borderRadius: "6px" }} />
            </Box>

            {a.agent_recommendation && (
              <Box sx={{ p: 2, bgcolor: C.accentLight, borderRadius: "10px", mb: 2, border: `1px solid #c4b5fd` }}>
                <Box sx={{ display: "flex", gap: 0.8, alignItems: "center", mb: 0.8 }}>
                  <SmartToy sx={{ fontSize: 15, color: C.accent }} />
                  <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.accent, textTransform: "uppercase", letterSpacing: ".06em" }}>
                    Agent Analysis &amp; Recommendation
                  </Typography>
                </Box>
                <Typography sx={{ fontSize: 13, color: C.text, lineHeight: 1.6 }}>{a.agent_recommendation}</Typography>
              </Box>
            )}

            <Box sx={{ display: "flex", gap: 1 }}>
              <Button size="small" variant="contained" startIcon={acting === a.id ? <CircularProgress size={12} sx={{ color: "white" }} /> : <CheckCircle sx={{ fontSize: 15 }} />}
                disabled={acting === a.id} onClick={() => decide(a.id, "APPROVE")}
                sx={{ bgcolor: C.success, borderRadius: "8px", textTransform: "none", fontSize: 13, fontWeight: 600, "&:hover": { bgcolor: "#047857" } }}>
                Approve
              </Button>
              <Button size="small" variant="outlined" startIcon={<Cancel sx={{ fontSize: 15 }} />}
                disabled={acting === a.id} onClick={() => decide(a.id, "REJECT")}
                sx={{ borderRadius: "8px", textTransform: "none", fontSize: 13, borderColor: C.danger, color: C.danger }}>
                Reject
              </Button>
            </Box>
          </CardContent>
        </Card>
      ))}
    </Box>
  )
}

// ── Stat cards ──────────────────────────────────────────────────────────────
function StatCard({ label, value, sub, color, icon }: { label: string; value: string | number; sub?: string; color?: string; icon?: React.ReactNode }) {
  const c = color || C.text
  return (
    <Card sx={{ border: `1px solid ${C.border}`, borderRadius: "12px", boxShadow: "none", height: "100%" }}>
      <CardContent sx={{ p: 2.5, "&:last-child": { pb: 2.5 } }}>
        <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
          <Box>
            <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.textMuted, textTransform: "uppercase", letterSpacing: ".06em", mb: 0.5 }}>{label}</Typography>
            <Typography sx={{ fontSize: 32, fontWeight: 800, color: c, lineHeight: 1 }}>{value}</Typography>
            {sub && <Typography sx={{ fontSize: 11, color: C.textLight, mt: 0.5 }}>{sub}</Typography>}
          </Box>
          {icon && <Box sx={{ width: 36, height: 36, borderRadius: "10px", bgcolor: `${c}15`, display: "flex", alignItems: "center", justifyContent: "center", color: c }}>{icon}</Box>}
        </Box>
      </CardContent>
    </Card>
  )
}

// ── Policy Hub ──────────────────────────────────────────────────────────────
function PolicyHub() {
  const policies = [
    { title: "Leave Policy v2.1",         cat: "Leave & Absence",    desc: "Annual: 20d. Sick: 10d. Casual: 5d. Auto-approve ≤3d if balance OK.", icon: <EventNote /> },
    { title: "Compensation Policy v3.0",  cat: "Salary & Pay",       desc: "Annual reviews in March. Adjustments require manager + HR approval.", icon: <Payments /> },
    { title: "IT Access Policy v1.5",     cat: "IT & Security",      desc: "Password reset: auto. VPN: manager approval. Admin: security review.", icon: <Security /> },
    { title: "Onboarding Checklist v2.3", cat: "Onboarding",         desc: "Day 1: IT setup. Week 1: team intros. Month 3: probation review.", icon: <Person /> },
    { title: "Grievance Procedure v1.2",  cat: "HR & Legal",         desc: "Confidential: HR intake → mediation → formal investigation.", icon: <Flag /> },
    { title: "Data Protection Policy v4", cat: "Compliance",         desc: "GDPR compliant. Access requires documented justification.", icon: <Policy /> },
    { title: "Benefits Policy v2.0",      cat: "Benefits",           desc: "Health: 80% covered. Gym: $50/mo. Training: $2000/yr.", icon: <TrendingUp /> },
    { title: "Remote Work Policy v1.0",   cat: "Flexibility",        desc: "2 days/week WFH: no approval. 3+ days: manager approval required.", icon: <Dashboard /> },
  ]

  return (
    <Grid container spacing={2}>
      {policies.map((p, i) => (
        <Grid size={{ xs: 12, sm: 6, md: 4 }} key={i}>
          <Card sx={{ border: `1px solid ${C.border}`, borderRadius: "12px", boxShadow: "none", height: "100%",
            transition: "box-shadow .2s", "&:hover": { boxShadow: "0 4px 16px rgba(0,0,0,.08)" } }}>
            <CardContent sx={{ p: 2 }}>
              <Box sx={{ display: "flex", gap: 1.5, mb: 1.5, alignItems: "center" }}>
                <Box sx={{ width: 36, height: 36, borderRadius: "10px", bgcolor: C.accentLight, display: "flex", alignItems: "center", justifyContent: "center", color: C.accent }}>
                  {React.cloneElement(p.icon as any, { sx: { fontSize: 18 } })}
                </Box>
                <Chip label={p.cat} size="small" sx={{ bgcolor: C.surfaceAlt, color: C.textMuted, fontSize: 10, borderRadius: "6px" }} />
              </Box>
              <Typography sx={{ fontWeight: 700, fontSize: 13, mb: 0.5, color: C.text }}>{p.title}</Typography>
              <Typography sx={{ fontSize: 12, color: C.textMuted, lineHeight: 1.5 }}>{p.desc}</Typography>
            </CardContent>
          </Card>
        </Grid>
      ))}
    </Grid>
  )
}

// ── Agent Monitor (admin) ───────────────────────────────────────────────────
function AgentMonitor({ tickets }: { tickets: any[] }) {
  const [runs, setRuns] = useState<any[]>([])
  useEffect(() => {
    Promise.all(tickets.slice(0, 8).map(t => fetchTicketTrace(t.id).catch(() => null)))
      .then(results => {
        const all: any[] = []
        results.forEach((r, i) => {
          r?.runs?.forEach((run: any) => all.push({ ...run, ticket_id: tickets[i]?.id }))
        })
        setRuns(all)
      })
  }, [tickets])

  const agents = [
    { name: "Intake & Triage",       model: "Claude Haiku",  color: C.accent },
    { name: "Leave Agent",           model: "Rule-based",    color: C.success },
    { name: "Policy Agent",          model: "Claude Sonnet", color: C.purple },
    { name: "Workflow Execution",    model: "Rule-based",    color: C.warning },
    { name: "Approval Gatekeeper",   model: "Rule-based",    color: C.warning },
    { name: "Task Decomposition",    model: "Claude Sonnet", color: C.purple },
    { name: "Autonomous Resolution", model: "Claude Haiku",  color: C.success },
    { name: "Audit & Override",      model: "Rule-based",    color: "#6b7280" },
  ]

  return (
    <Box>
      <Grid container spacing={2} sx={{ mb: 3 }}>
        {agents.map(a => (
          <Grid size={{ xs: 12, sm: 6, md: 3 }} key={a.name}>
            <Card sx={{ border: `1px solid ${C.border}`, borderRadius: "10px", boxShadow: "none" }}>
              <CardContent sx={{ p: 2 }}>
                <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 0.5 }}>
                  <Circle sx={{ fontSize: 8, color: C.success }} />
                  <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.text }}>{a.name}</Typography>
                </Box>
                <Chip label={a.model} size="small" sx={{ bgcolor: `${a.color}15`, color: a.color, fontSize: 10, borderRadius: "6px" }} />
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      <Typography sx={{ fontSize: 13, fontWeight: 700, mb: 1.5 }}>Recent Pipeline Runs</Typography>
      {runs.length === 0 ? (
        <Alert severity="info" sx={{ borderRadius: "10px" }}>Submit a ticket to see the agent pipeline in action.</Alert>
      ) : runs.map((run, i) => (
        <Card key={i} sx={{ mb: 1.5, border: `1px solid ${C.border}`, borderRadius: "10px", boxShadow: "none" }}>
          <CardContent sx={{ p: 2, "&:last-child": { pb: 2 } }}>
            <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 1 }}>
              <Typography sx={{ fontFamily: C.mono, fontSize: 11, color: C.textMuted }}>
                Run {run.run_id?.slice(0, 8)} · Ticket {run.ticket_id}
              </Typography>
              <Chip label={run.status} size="small"
                sx={{ bgcolor: run.status === "COMPLETED" ? C.successLight : C.warningLight,
                      color: run.status === "COMPLETED" ? C.success : C.warning,
                      fontSize: 10, borderRadius: "6px" }} />
            </Box>
            <Box sx={{ display: "flex", gap: 0.8, flexWrap: "wrap" }}>
              {run.steps?.map((s: any, j: number) => (
                <Chip key={j} label={s.step_name} size="small"
                  sx={{ bgcolor: C.accentLight, color: C.accent, fontSize: 10, borderRadius: "6px" }} />
              ))}
            </Box>
          </CardContent>
        </Card>
      ))}
    </Box>
  )
}

// ── Sidebar nav config ──────────────────────────────────────────────────────
const ROLE_NAV: Record<string, { id: string; label: string; icon: React.ReactNode; badge?: true }[]> = {
  employee: [
    { id: "overview",    label: "Dashboard",         icon: <Dashboard sx={{ fontSize: 18 }} /> },
    { id: "my-tickets",  label: "My Tickets",         icon: <Assignment sx={{ fontSize: 18 }} /> },
    { id: "new-request", label: "New Request",        icon: <Add sx={{ fontSize: 18 }} /> },
    { id: "chat",        label: "AI Chat",            icon: <Chat sx={{ fontSize: 18 }} /> },
    { id: "leave",       label: "Leave & Benefits",   icon: <EventNote sx={{ fontSize: 18 }} /> },
    { id: "policy",      label: "Policy Hub",         icon: <HelpOutlined sx={{ fontSize: 18 }} /> },
  ],
  manager: [
    { id: "overview",        label: "Dashboard",          icon: <Dashboard sx={{ fontSize: 18 }} /> },
    { id: "m-approvals",     label: "Approval Queue",     icon: <CheckCircle sx={{ fontSize: 18 }} />, badge: true },
    { id: "m-team",          label: "Team Tickets",       icon: <Group sx={{ fontSize: 18 }} /> },
    { id: "m-notifications", label: "Notifications",      icon: <Notifications sx={{ fontSize: 18 }} />, badge: true },
    { id: "m-contested",     label: "Contested",          icon: <GavelOutlined sx={{ fontSize: 18 }} /> },
    { id: "m-audit",         label: "Audit Log",          icon: <History sx={{ fontSize: 18 }} /> },
    { id: "my-tickets",      label: "My Tickets",         icon: <Assignment sx={{ fontSize: 18 }} /> },
  ],
  hr: [
    { id: "overview",        label: "Dashboard",          icon: <Dashboard sx={{ fontSize: 18 }} /> },
    { id: "hr-inbox",        label: "HR Inbox",           icon: <Assignment sx={{ fontSize: 18 }} /> },
    { id: "hr-approvals",    label: "Approvals",          icon: <CheckCircle sx={{ fontSize: 18 }} />, badge: true },
    { id: "hr-workload",     label: "Workload",           icon: <Group sx={{ fontSize: 18 }} /> },
    { id: "hr-tasks",        label: "Tasks & Projects",   icon: <AccountTree sx={{ fontSize: 18 }} /> },
    { id: "hr-date",         label: "Date Range",         icon: <CalendarMonth sx={{ fontSize: 18 }} /> },
    { id: "hr-sla",          label: "SLA Monitor",        icon: <BarChart sx={{ fontSize: 18 }} /> },
    { id: "hr-agents",       label: "Agent Activity",     icon: <SmartToy sx={{ fontSize: 18 }} /> },
    { id: "hr-search",       label: "Search",             icon: <AutoAwesome sx={{ fontSize: 18 }} /> },
    { id: "policy-hub",      label: "Policy Hub",         icon: <Policy sx={{ fontSize: 18 }} /> },
    { id: "audit",           label: "Audit Log",          icon: <History sx={{ fontSize: 18 }} /> },
  ],
  payroll: [
    { id: "overview",        label: "Dashboard",          icon: <Dashboard sx={{ fontSize: 18 }} /> },
    { id: "pr-requests",     label: "Payroll Requests",   icon: <Payments sx={{ fontSize: 18 }} /> },
    { id: "pr-approvals",    label: "Approvals",          icon: <CheckCircle sx={{ fontSize: 18 }} />, badge: true },
    { id: "pr-workload",     label: "Workload",           icon: <Group sx={{ fontSize: 18 }} /> },
    { id: "pr-date",         label: "Date Range",         icon: <CalendarMonth sx={{ fontSize: 18 }} /> },
    { id: "pr-sla",          label: "SLA Monitor",        icon: <BarChart sx={{ fontSize: 18 }} /> },
    { id: "pr-agents",       label: "Agent Activity",     icon: <SmartToy sx={{ fontSize: 18 }} /> },
    { id: "pr-search",       label: "Search",             icon: <AutoAwesome sx={{ fontSize: 18 }} /> },
    { id: "pr-audit",        label: "Audit Log",          icon: <History sx={{ fontSize: 18 }} /> },
  ],
  admin: [
    { id: "admin-overview",   label: "Overview",       icon: <Dashboard sx={{ fontSize: 18 }} /> },
    { id: "agent-registry",   label: "Agent Registry", icon: <AccountTree sx={{ fontSize: 18 }} /> },
    { id: "telemetry",        label: "Telemetry",      icon: <BarChart sx={{ fontSize: 18 }} /> },
    { id: "agent-monitor",    label: "Agent Monitor",  icon: <SmartToy sx={{ fontSize: 18 }} /> },
    { id: "security",         label: "Security",       icon: <Security sx={{ fontSize: 18 }} /> },
    { id: "testing",          label: "Testing",        icon: <AutoAwesome sx={{ fontSize: 18 }} /> },
    { id: "access",           label: "Access Control", icon: <Group sx={{ fontSize: 18 }} /> },
    { id: "audit",            label: "Audit Log",      icon: <History sx={{ fontSize: 18 }} /> },
    { id: "runbook",          label: "Runbooks",       icon: <Policy sx={{ fontSize: 18 }} /> },
  ],
}

const ROLE_RESP: Record<string, string[]> = {
  employee: [
    "Submit via Chat or Web Form",
    "Auto-approved leave ≤3 days",
    "AI Chat for instant answers",
    "Track status & due dates",
    "Contest AI decisions",
    "Reopen unresolved tickets",
  ],
  manager: [
    "Approve / Reject / Send Back requests",
    "See Gemini agent recommendation first",
    "AR1: Cannot approve own requests",
    "AR2: Escalation warning after 20h",
    "AR3: Review contested AI decisions",
    "Filter team tickets by status/priority",
    "Notifications for SLA & approvals",
    "SP4: Immutable audit log of decisions",
  ],
  hr: [
    "Full ticket lifecycle management",
    "Approve salary & terminations",
    "Handle grievances (confidential)",
    "Halt automation & take over",
    "Monitor agent pipeline & runs",
    "Manage SLA & overdue tickets",
    "Cannot approve own requests",
    "Reassign work across team",
    "Date-range & workload analysis",
    "Maintain policy knowledge base",
    "Immutable audit log access",
  ],
  payroll: [
    "Approve/reject salary & compensation (AG3)",
    "Coordinate with Payroll & Finance Orchestrator (AG6)",
    "Collaborate on cross-department cases",
    "Cannot approve own payroll requests (AR1)",
    "Halt agent runs & take manual control (AG9/AG10)",
    "Handle escalated approvals (AR2) & contested decisions (AR3)",
    "Monitor SLA on payroll tickets",
    "Immutable audit trail (SP4) & PII masking (SP5)",
  ],
  admin: [
    "Full system oversight & governance",
    "Agent Registry CRUD (AR8) + tool audit (IT4/IT5)",
    "Telemetry: tokens, cost, latency (OB1–OB7)",
    "Halt any run / manual takeover (AG9/AG10)",
    "Prompt-injection + adversarial testing (SP1/SP6)",
    "Role & permission management (SP3/AP7/AP10)",
    "Dry runs & historical replay (AR6/AR7)",
    "Immutable audit log + fairness audit (SP4/SP7)",
    "Runbooks, ADRs, handover docs (BH1–BH4)",
  ],
}

// ══════════════════════════════════════════════════════════════════════════════
// MAIN APP SHELL
// ══════════════════════════════════════════════════════════════════════════════
interface AppShellProps { user: any; onLogout: () => void }

export default function AppShell({ user, onLogout }: AppShellProps) {
  const userId = user.id || user.username
  const role: string = user.role || "employee"

  const [page, setPage] = useState("overview")
  const [tickets, setTickets] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [pendingCount, setPendingCount] = useState(0)
  const [refreshKey, setRefreshKey] = useState(0)
  const [mobileOpen, setMobileOpen] = useState(false)
  const isMobile = useMediaQuery("(max-width:768px)")

  const refresh = useCallback(() => setRefreshKey(k => k + 1), [])
  const goTo = (p: string) => { setPage(p); window.scrollTo(0, 0) }

  useEffect(() => {
    setLoading(true)
    const params: Record<string, string> = {}
    if (role === "employee") params.user_id = userId
    else if (role === "payroll") params.category = "salary"
    fetchTickets(params)
      .then(d => setTickets(Array.isArray(d) ? d : []))
      .catch(() => setTickets([]))
      .finally(() => setLoading(false))
  }, [role, userId, refreshKey])

  useEffect(() => {
    if (!["manager", "hr", "payroll"].includes(role)) return
    fetchApprovals({ approver_id: userId, status: "PENDING" })
      .then(d => setPendingCount(Array.isArray(d) ? d.length : 0))
      .catch(() => setPendingCount(0))
  }, [role, userId, refreshKey])

  const navItems = (ROLE_NAV[role] || []).map(item => ({
    ...item,
    badgeCount: item.badge ? pendingCount : 0,
  }))

  const stats = {
    total: tickets.length,
    open:  tickets.filter(t => !["RESOLVED", "CLOSED"].includes(t.status)).length,
    pending: tickets.filter(t => t.status === "WAITING_APPROVAL").length,
    resolved: tickets.filter(t => t.status === "RESOLVED").length,
  }

  // ── Page renderer ──────────────────────────────────────────────────────
  const renderPage = () => {
    // ── MANAGER: multi-tab ManagerDashboard ──
    // key={page} forces remount so useState(initTab) picks up the new tab
    if (role === "manager") {
      return (
        <ManagerDashboard
          key={page}
          user={{ id: userId, name: user?.full_name || user?.name || userId, role, department: user?.department }}
          initialTab={page}
        />
      )
    }

    // ── ADMIN: 9-tab AdminDashboard ──
    if (role === "admin") {
      return (
        <AdminDashboard
          key={page}
          user={{ id: userId, name: user?.full_name || user?.name || userId, role, department: "Administration" }}
          initialTab={page}
        />
      )
    }

    // ── PAYROLL: 8-tab PayrollDashboard ──
    if (role === "payroll") {
      return (
        <PayrollDashboard
          key={page}
          user={{ id: userId, name: user?.full_name || user?.name || userId, role, department: user?.department || "Payroll & Finance" }}
          initialTab={page}
        />
      )
    }

    // ── HR: 7-tab HRDashboard ──
    if (role === "hr") {
      const hrTabMap: Record<string, number> = {
        "overview":         0,
        "hr-inbox":         0,
        "all-tickets":      0,
        "payroll-requests": 0,
        "hr-workload":      1,
        "hr-tasks":         2,
        "hr-date":          3,
        "hr-approvals":     4,
        "hr-sla":           4,
        "hr-agents":        5,
        "hr-search":        6,
        "audit":            6,
      }
      return (
        <HRDashboard
          key={page}
          user={{ id: userId, name: user?.full_name || user?.name || userId, role }}
          defaultTab={hrTabMap[page] ?? 0}
        />
      )
    }

    // ── OVERVIEW ──
    if (page === "overview") return (
      <Box>
        <Box sx={{ mb: 3 }}>
          <Typography sx={{ fontWeight: 800, fontSize: 22, color: C.text, letterSpacing: "-.02em" }}>
            Welcome back, {user.name?.split(" ")[0] || userId} 👋
          </Typography>
          <Typography sx={{ fontSize: 14, color: C.textMuted, mt: 0.3 }}>
            {new Date().toLocaleDateString("en-US", { weekday: "long", year: "numeric", month: "long", day: "numeric" })}
          </Typography>
        </Box>

        {pendingCount > 0 && (
          <Alert severity="warning" icon={<Pending />} sx={{ mb: 2.5, borderRadius: "10px" }}
            action={
              <Button size="small" endIcon={<ArrowForward sx={{ fontSize: 13 }} />} onClick={() => goTo(role === "manager" ? "approvals" : "hr-approvals")}
                sx={{ textTransform: "none", fontSize: 12, fontWeight: 700 }}>
                Review now
              </Button>
            }>
            <strong>{pendingCount} approval{pendingCount > 1 ? "s" : ""}</strong> waiting for your decision.
          </Alert>
        )}

        <Grid container spacing={2} sx={{ mb: 3 }}>
          <Grid size={{ xs: 6, sm: 3 }}><StatCard label="Total" value={stats.total} icon={<Assignment sx={{ fontSize: 18 }} />} /></Grid>
          <Grid size={{ xs: 6, sm: 3 }}><StatCard label="Open" value={stats.open} color={C.warning} icon={<AccessTime sx={{ fontSize: 18 }} />} /></Grid>
          <Grid size={{ xs: 6, sm: 3 }}><StatCard label="Pending Approval" value={stats.pending} color={stats.pending > 0 ? C.warning : C.success} icon={<Pending sx={{ fontSize: 18 }} />} /></Grid>
          <Grid size={{ xs: 6, sm: 3 }}><StatCard label="Resolved" value={stats.resolved} color={C.success} icon={<TaskAlt sx={{ fontSize: 18 }} />} /></Grid>
        </Grid>

        {/* Quick actions for employee */}
        {role === "employee" && (
          <Box sx={{ mb: 3 }}>
            <Typography sx={{ fontSize: 13, fontWeight: 700, color: C.textMuted, textTransform: "uppercase", letterSpacing: ".06em", mb: 1.5 }}>Quick Actions</Typography>
            <Grid container spacing={1.5}>
              {[
                { label: "Request Leave",    page: "new-request", icon: <EventNote />,    color: C.accent },
                { label: "Chat with AI",     page: "chat",         icon: <Chat />,         color: C.purple },
                { label: "Check Balance",    page: "leave",        icon: <TrendingUp />,   color: C.success },
                { label: "Policy Question",  page: "policy",       icon: <HelpOutlined />, color: C.warning },
              ].map(q => (
                <Grid size={{ xs: 6, sm: 3 }} key={q.label}>
                  <Card onClick={() => goTo(q.page)} sx={{
                    border: `1px solid ${C.border}`, borderRadius: "12px", boxShadow: "none", cursor: "pointer",
                    transition: "all .2s", "&:hover": { boxShadow: "0 4px 16px rgba(0,0,0,.1)", transform: "translateY(-2px)", borderColor: q.color },
                  }}>
                    <CardContent sx={{ p: 2, textAlign: "center", "&:last-child": { pb: 2 } }}>
                      <Box sx={{ width: 40, height: 40, borderRadius: "12px", bgcolor: `${q.color}15`, display: "flex", alignItems: "center", justifyContent: "center", mx: "auto", mb: 1, color: q.color }}>
                        {React.cloneElement(q.icon as any, { sx: { fontSize: 20 } })}
                      </Box>
                      <Typography sx={{ fontSize: 12, fontWeight: 700, color: C.text }}>{q.label}</Typography>
                    </CardContent>
                  </Card>
                </Grid>
              ))}
            </Grid>
          </Box>
        )}

        <Card sx={{ border: `1px solid ${C.border}`, borderRadius: "12px", boxShadow: "none" }}>
          <CardContent sx={{ p: 2.5 }}>
            <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 2, flexWrap: "wrap", gap: 1 }}>
              <Typography sx={{ fontWeight: 700, fontSize: 14 }}>Recent Tickets</Typography>
              <Box sx={{ display: "flex", gap: 1 }}>
                <IconButton size="small" onClick={refresh} sx={{ color: C.textMuted }}><Refresh sx={{ fontSize: 16 }} /></IconButton>
                <Button size="small" endIcon={<ArrowForward sx={{ fontSize: 13 }} />}
                  onClick={() => goTo(role === "employee" ? "my-tickets" : "all-tickets")}
                  sx={{ textTransform: "none", fontSize: 12, color: C.accent }}>
                  View all
                </Button>
              </Box>
            </Box>
            <TicketTable tickets={tickets.slice(0, 8)} loading={loading} userId={userId} onUpdate={refresh} />
          </CardContent>
        </Card>
      </Box>
    )

    // ── TICKET PAGES ──
    if (["my-tickets", "all-tickets", "team-tickets", "payroll-requests"].includes(page)) {
      const labels: Record<string, string> = {
        "my-tickets": "My Tickets", "all-tickets": "All Tickets",
        "team-tickets": "Team Tickets", "payroll-requests": "Payroll Requests",
      }
      const filtered = page === "payroll-requests"
        ? tickets.filter(t => ["salary", "payroll", "compensation"].includes(t.category))
        : tickets
      return (
        <Box>
          <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 2.5 }}>
            <Typography sx={{ fontWeight: 800, fontSize: 20, color: C.text }}>{labels[page]}</Typography>
            <IconButton size="small" onClick={refresh} sx={{ color: C.textMuted }}><Refresh sx={{ fontSize: 16 }} /></IconButton>
          </Box>
          <Card sx={{ border: `1px solid ${C.border}`, borderRadius: "12px", boxShadow: "none" }}>
            <CardContent sx={{ p: 2.5 }}>
              <TicketTable tickets={filtered} loading={loading} userId={userId} onUpdate={refresh} />
            </CardContent>
          </Card>
        </Box>
      )
    }

    // ── NEW REQUEST ──
    if (page === "new-request") return (
      <Box>
        <Typography sx={{ fontWeight: 800, fontSize: 20, color: C.text, mb: 2.5 }}>New Request</Typography>
        <Grid container spacing={3}>
          <Grid size={{ xs: 12, md: 7 }}>
            <Card sx={{ border: `1px solid ${C.border}`, borderRadius: "12px", boxShadow: "none" }}>
              <CardContent sx={{ p: 3 }}>
                <Typography sx={{ fontWeight: 700, fontSize: 15, mb: 2, display: "flex", alignItems: "center", gap: 1 }}>
                  <Assignment sx={{ fontSize: 18, color: C.accent }} /> Web Form
                </Typography>
                <NewRequestForm userId={userId} onCreated={() => { refresh(); goTo("my-tickets") }} />
              </CardContent>
            </Card>
          </Grid>
          <Grid size={{ xs: 12, md: 5 }}>
            <Card sx={{ border: `1px solid ${C.border}`, borderRadius: "12px", boxShadow: "none" }}>
              <CardContent sx={{ p: 2.5 }}>
                <Typography sx={{ fontWeight: 700, fontSize: 14, mb: 1.5, display: "flex", alignItems: "center", gap: 1 }}>
                  <SmartToy sx={{ fontSize: 16, color: C.accent }} /> How the agent pipeline works
                </Typography>
                {[
                  { step: "1. Triage", desc: "AI classifies category, priority and intent" },
                  { step: "2. Gate", desc: "Agent checks policy and decides: auto-approve or escalate" },
                  { step: "3. Act", desc: "Auto-resolved or sent to human with agent recommendation" },
                ].map(s => (
                  <Box key={s.step} sx={{ display: "flex", gap: 1.5, mb: 1.5 }}>
                    <Box sx={{ width: 24, height: 24, borderRadius: "50%", bgcolor: C.accentLight, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
                      <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.accent }}>{s.step[0]}</Typography>
                    </Box>
                    <Box>
                      <Typography sx={{ fontSize: 12, fontWeight: 700, color: C.text }}>{s.step}</Typography>
                      <Typography sx={{ fontSize: 11, color: C.textMuted }}>{s.desc}</Typography>
                    </Box>
                  </Box>
                ))}
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      </Box>
    )

    // ── AI CHAT ──
    if (page === "chat") return (
      <Box sx={{ height: { xs: "calc(100vh - 160px)", sm: "calc(100vh - 120px)" }, display: "flex", flexDirection: "column" }}>
        <Typography sx={{ fontWeight: 800, fontSize: 20, color: C.text, mb: 2 }}>AI Chat Assistant</Typography>
        <Box sx={{ flex: 1, minHeight: 0 }}>
          <ChatInterface user={{ ...user, id: userId }} onCreateTicket={cat => { goTo("new-request") }} onMessageSent={refresh} />
        </Box>
      </Box>
    )

    // ── LEAVE ──
    if (page === "leave") return (
      <Box>
        <Typography sx={{ fontWeight: 800, fontSize: 20, color: C.text, mb: 2.5 }}>Leave &amp; Benefits</Typography>
        <LeaveBalanceView userId={userId} />
        <Box sx={{ mt: 3 }}>
          <Typography sx={{ fontWeight: 700, fontSize: 15, mb: 2, color: C.text }}>Leave History</Typography>
          <Card sx={{ border: `1px solid ${C.border}`, borderRadius: "12px", boxShadow: "none" }}>
            <CardContent sx={{ p: 2.5 }}>
              <TicketTable tickets={tickets.filter(t => t.category === "leave")} loading={loading} userId={userId} onUpdate={refresh} />
            </CardContent>
          </Card>
        </Box>
      </Box>
    )

    // ── POLICY ──
    if (page === "policy" || page === "policy-hub") return (
      <Box>
        <Typography sx={{ fontWeight: 800, fontSize: 20, color: C.text, mb: 2.5 }}>Policy Hub</Typography>
        <Alert severity="info" icon={<SmartToy sx={{ fontSize: 16 }} />} sx={{ mb: 2.5, borderRadius: "10px", fontSize: 12 }}>
          All policy answers are grounded in approved company documents with exact citations. For a formal answer, submit a ticket or use the AI Chat.
        </Alert>
        <PolicyHub />
      </Box>
    )

    // ── APPROVALS ──
    if (page === "approvals") return (
      <Box>
        <Box sx={{ display: "flex", justifyContent: "space-between", mb: 2.5 }}>
          <Typography sx={{ fontWeight: 800, fontSize: 20, color: C.text }}>
            {page === "hr-approvals" ? "HR Approvals" : "Approval Queue"}
          </Typography>
          <IconButton size="small" onClick={refresh} sx={{ color: C.textMuted }}><Refresh sx={{ fontSize: 16 }} /></IconButton>
        </Box>
        <Alert severity="info" icon={<SmartToy sx={{ fontSize: 16 }} />} sx={{ mb: 2.5, borderRadius: "10px", fontSize: 12 }}>
          Each request includes an <strong>Agent Analysis</strong> — the AI checked company policy and provides a recommendation. You make the final decision.
        </Alert>
        <ApprovalQueue userId={userId} onRefresh={refresh} />
      </Box>
    )

    // ── AUDIT ──
    if (page === "audit") {
      const events: any[] = []
      tickets.forEach(t => (t.history || []).forEach((h: any) => events.push({ ...h, ticket_id: t.id })))
      events.sort((a, b) => new Date(b.occurred_at || 0).getTime() - new Date(a.occurred_at || 0).getTime())
      return (
        <Box>
          <Typography sx={{ fontWeight: 800, fontSize: 20, color: C.text, mb: 2.5 }}>Audit Log</Typography>
          <Card sx={{ border: `1px solid ${C.border}`, borderRadius: "12px", boxShadow: "none", overflow: "hidden" }}>
            <Box sx={{ overflowX: "auto" }}>
            <Table size="small" aria-label="Audit log">
              <TableHead>
                <TableRow sx={{ bgcolor: C.surfaceAlt }}>
                  {["Time", "Ticket", "Event", "Description", "Actor"].map(h => (
                    <TableCell key={h} sx={{ fontWeight: 700, fontSize: 11, color: C.textMuted, textTransform: "uppercase", letterSpacing: ".05em", py: 1.5 }}>{h}</TableCell>
                  ))}
                </TableRow>
              </TableHead>
              <TableBody>
                {events.slice(0, 60).map((e, i) => (
                  <TableRow key={i} sx={{ "&:last-child td": { border: 0 } }}>
                    <TableCell sx={{ fontSize: 11, fontFamily: C.mono, color: C.textMuted, whiteSpace: "nowrap", py: 1.2 }}>
                      {e.occurred_at ? new Date(e.occurred_at).toLocaleString() : "—"}
                    </TableCell>
                    <TableCell sx={{ fontSize: 11, fontFamily: C.mono, color: C.accent, py: 1.2 }}>{e.ticket_id}</TableCell>
                    <TableCell sx={{ py: 1.2 }}>
                      <Chip label={e.event_type} size="small" sx={{ bgcolor: C.surfaceAlt, color: C.textMuted, fontSize: 9, borderRadius: "6px" }} />
                    </TableCell>
                    <TableCell sx={{ fontSize: 12, maxWidth: 320, py: 1.2 }}>{e.description}</TableCell>
                    <TableCell sx={{ fontSize: 11, color: C.textMuted, py: 1.2 }}>{e.user_id}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            </Box>
          </Card>
        </Box>
      )
    }

    // ── AGENT MONITOR ──
    if (page === "agent-monitor") return (
      <Box>
        <Typography sx={{ fontWeight: 800, fontSize: 20, color: C.text, mb: 2.5 }}>Agent Monitor</Typography>
        <AgentMonitor tickets={tickets} />
      </Box>
    )

    return null
  }

  const pageTitle = navItems.find(i => i.id === page)?.label || "Dashboard"

  return (
    <Box sx={{ display: "flex", minHeight: "100vh", bgcolor: C.bg, fontFamily: C.sans }}>
      {/* ══ SIDEBAR ══ */}
      <Drawer
        variant={isMobile ? "temporary" : "permanent"}
        open={isMobile ? mobileOpen : true}
        onClose={() => setMobileOpen(false)}
        ModalProps={{ keepMounted: true }}
        sx={{
          width: isMobile ? 0 : SIDEBAR_W, flexShrink: 0,
          "& .MuiDrawer-paper": {
            width: SIDEBAR_W, boxSizing: "border-box",
            bgcolor: C.sidebar, color: C.text,
            borderRight: `1px solid ${C.border}`, display: "flex", flexDirection: "column",
            boxShadow: isMobile ? "4px 0 20px rgba(0,0,0,.12)" : "none",
          },
        }}>
        {/* Logo */}
        <Box sx={{ px: 2.5, py: 2.5 }}>
          <Typography sx={{ fontWeight: 900, fontSize: 18, letterSpacing: "-.02em", color: C.text }}>HireDesk</Typography>
          <Typography sx={{ fontSize: 10, color: C.textMuted, letterSpacing: ".08em", textTransform: "uppercase", mt: 0.2 }}>
            HR Intelligence
          </Typography>
        </Box>

        {/* Role badge */}
        <Box sx={{ px: 2.5, pb: 1.5 }}>
          <Box sx={{ px: 1.5, py: 0.8, bgcolor: C.surfaceAlt, borderRadius: "8px", border: `1px solid ${C.border}`, display: "flex", alignItems: "center", gap: 1 }}>
            <Box sx={{ width: 6, height: 6, borderRadius: "50%", bgcolor: "#059669" }} />
            <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.text, textTransform: "capitalize", letterSpacing: ".04em" }}>
              {role} role
            </Typography>
          </Box>
        </Box>

        <Divider sx={{ borderColor: C.border, mx: 2 }} />

        {/* Nav */}
        <Box sx={{ flex: 1, overflowY: "auto", py: 1.5, "&::-webkit-scrollbar": { width: 0 } }}>
          {/* Nav section label */}
          <Typography sx={{ px: 2.5, fontSize: 10, fontWeight: 700, color: C.textMuted, textTransform: "uppercase", letterSpacing: ".08em", mb: 0.5 }}>
            Navigation
          </Typography>
          <List dense disablePadding>
            {navItems.map(item => {
              const active = page === item.id
              return (
                <ListItem key={item.id} disablePadding sx={{ mb: 0.3 }}>
                  <ListItemButton onClick={() => goTo(item.id)}
                    aria-current={active ? "page" : undefined}
                    sx={{
                      mx: 1.5, px: 1.5, py: 0.9, borderRadius: "8px",
                      bgcolor: active ? C.sidebarActive : "transparent",
                      "&:hover": { bgcolor: active ? C.sidebarActive : C.sidebarHover },
                      transition: "background .15s",
                    }}>
                    <ListItemIcon sx={{ minWidth: 32, color: active ? C.accent : C.textMuted }}>
                      {item.badgeCount ? (
                        <Badge badgeContent={item.badgeCount} color="warning" sx={{ "& .MuiBadge-badge": { fontSize: 9, minWidth: 15, height: 15 } }}>
                          {item.icon}
                        </Badge>
                      ) : item.icon}
                    </ListItemIcon>
                    <ListItemText primary={item.label} primaryTypographyProps={{
                      fontSize: 13, fontWeight: active ? 700 : 500,
                      color: active ? C.accent : C.text,
                      letterSpacing: "-.01em",
                    }} />
                    {active && <KeyboardArrowRight sx={{ fontSize: 14, color: C.accent }} />}
                  </ListItemButton>
                </ListItem>
              )
            })}
          </List>

          {/* Role responsibilities */}
          <Box sx={{ px: 2.5, mt: 2.5 }}>
            <Divider sx={{ borderColor: C.border, mb: 2 }} />
            <Typography sx={{ fontSize: 10, fontWeight: 700, color: C.textMuted, textTransform: "uppercase", letterSpacing: ".08em", mb: 1 }}>
              Your Responsibilities
            </Typography>
            {(ROLE_RESP[role] || []).map((r, i) => (
              <Box key={i} sx={{ display: "flex", gap: 1, mb: 0.8, alignItems: "flex-start" }}>
                <TaskAlt sx={{ fontSize: 12, color: C.accent, mt: 0.2, flexShrink: 0 }} />
                <Typography sx={{ fontSize: 11, color: C.text, lineHeight: 1.4 }}>{r}</Typography>
              </Box>
            ))}
          </Box>
        </Box>

        {/* User + logout */}
        <Divider sx={{ borderColor: C.border }} />
        <Box sx={{ p: 2, display: "flex", alignItems: "center", gap: 1.5 }}>
          <Avatar sx={{ width: 32, height: 32, bgcolor: C.accent, fontSize: 13, fontWeight: 700, color: "#fff" }}>
            {(user.name || userId).charAt(0).toUpperCase()}
          </Avatar>
          <Box sx={{ flex: 1, minWidth: 0 }}>
            <Typography sx={{ fontSize: 12, fontWeight: 700, color: C.text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
              {user.name || userId}
            </Typography>
            <Typography sx={{ fontSize: 10, color: C.textMuted }}>{user.department || ""}</Typography>
          </Box>
          <Tooltip title="Sign out">
            <IconButton size="small" onClick={onLogout} sx={{ color: C.textMuted, "&:hover": { color: C.text, bgcolor: C.surfaceAlt } }}>
              <Logout sx={{ fontSize: 16 }} />
            </IconButton>
          </Tooltip>
        </Box>
      </Drawer>

      {/* ══ MAIN ══ */}
      <Box sx={{ flex: 1, minWidth: 0, display: "flex", flexDirection: "column", overflow: "hidden" }}>
        {/* Top bar */}
        <Box component="header" sx={{
          px: { xs: 1.5, sm: 3 }, height: 60, display: "flex", alignItems: "center", gap: { xs: 1, sm: 2 },
          bgcolor: C.surface, borderBottom: `1px solid ${C.border}`,
          position: "sticky", top: 0, zIndex: 100,
          boxShadow: "0 1px 4px rgba(0,0,0,.04)",
        }}>
          {isMobile && (
            <IconButton size="small" onClick={() => setMobileOpen(true)}
              sx={{ color: C.textMuted, "&:hover": { color: C.text, bgcolor: C.surfaceAlt } }}>
              <MenuIcon sx={{ fontSize: 20 }} />
            </IconButton>
          )}
          <Typography sx={{ fontWeight: 700, fontSize: { xs: 14, sm: 16 }, color: C.text, letterSpacing: "-.01em" }}>
            {pageTitle}
          </Typography>
          <Box sx={{ flex: 1 }} />
          <NotificationBell userId={userId} />
          <Tooltip title="Refresh data">
            <IconButton size="small" onClick={refresh} sx={{ color: C.textMuted, "&:hover": { color: C.text, bgcolor: C.surfaceAlt } }}>
              <Refresh sx={{ fontSize: 18 }} />
            </IconButton>
          </Tooltip>
          <Box sx={{ width: 1, height: 24, bgcolor: C.border, mx: 0.5 }} />
          <Avatar sx={{ width: 32, height: 32, bgcolor: C.accent, fontSize: 13, fontWeight: 700, cursor: "pointer" }}
            onClick={onLogout} title="Sign out">
            {(user.name || userId).charAt(0).toUpperCase()}
          </Avatar>
        </Box>

        {/* Page content */}
        <Box component="main" sx={{ flex: 1, overflowY: "auto", p: { xs: 2, sm: 3 }, maxWidth: 1200, width: "100%" }}>
          {renderPage()}
        </Box>
      </Box>
    </Box>
  )
}
