/**
 * Manager Dashboard — full feature implementation
 * AG3: approve/reject/send-back sensitive actions
 * AR1: conflict-of-interest enforcement
 * AR2: escalation timer (> 20 h warning)
 * AR3: contested-decisions tab
 * SP4: immutable audit log tab
 */
import React, { useState, useEffect, useCallback } from "react"
import {
  Box, Typography, Card, Grid, Chip, Button, IconButton,
  Table, TableBody, TableCell, TableHead, TableRow,
  TextField, MenuItem, Select, FormControl, InputLabel,
  Alert, CircularProgress, Tooltip, Badge, Tabs, Tab,
  Divider, LinearProgress, Dialog, DialogTitle,
  DialogContent, DialogActions, InputAdornment,
} from "@mui/material"
import {
  CheckCircle, Cancel, Undo, Refresh, FilterList,
  Warning, AccessTime, SmartToy, Group, Assignment,
  Notifications, History, GavelOutlined, Search,
  ArrowForward, InfoOutlined, ErrorOutline,
} from "@mui/icons-material"

const API = import.meta.env.VITE_API_URL || "http://localhost:8000"

// ── colour tokens ─────────────────────────────────────────────
const C = {
  bg:        "#f7f5f1",
  surface:   "#ffffff",
  surfaceAlt:"#f0ede8",
  border:    "#e5e7eb",
  borderHi:  "#d1d5db",
  text:      "#111827",
  textMuted: "#6b7280",
  accent:    "#4f46e5",
  ai:        "#7c3aed",
  good:      "#059669",
  warn:      "#d97706",
  danger:    "#dc2626",
  mono:      "'JetBrains Mono', monospace",
}

const priorityColor = (p: string) => ({ high: C.danger, urgent: C.danger, medium: C.warn, low: C.good }[p?.toLowerCase()] ?? C.textMuted)
const statusColor   = (s: string) => ({ RESOLVED: C.good, APPROVED: C.good, REJECTED: C.danger, SENT_BACK: C.warn, PENDING: C.warn, WAITING_APPROVAL: C.warn, CONTESTED: "#F97316", CLOSED: C.textMuted }[s] ?? C.textMuted)

// ── small helpers ─────────────────────────────────────────────
function KPI({ label, value, color, onClick }: { label: string; value: number | string; color?: string; onClick?: () => void }) {
  return (
    <Card onClick={onClick} sx={{ bgcolor: C.surface, border: `1px solid ${C.border}`, borderRadius: "12px", p: 2, cursor: onClick ? "pointer" : "default", "&:hover": onClick ? { borderColor: C.borderHi } : {} }}>
      <Typography sx={{ fontSize: 11, color: C.textMuted, textTransform: "uppercase", letterSpacing: ".08em", fontFamily: C.mono }}>{label}</Typography>
      <Typography sx={{ fontSize: 32, fontWeight: 800, color: color ?? C.text, letterSpacing: "-.03em", lineHeight: 1.1, mt: 0.5 }}>{value}</Typography>
    </Card>
  )
}

function AiPanel({ rec, decision }: { rec?: string; decision?: string }) {
  if (!rec && !decision) return null
  return (
    <Box sx={{ bgcolor: "#f5f3ff", border: `1px solid #c4b5fd`, borderRadius: "10px", p: 1.5, mt: 1.5 }}>
      <Box sx={{ display: "flex", alignItems: "center", gap: 0.8, mb: 0.8 }}>
        <SmartToy sx={{ fontSize: 13, color: C.ai }} />
        <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.ai, fontFamily: C.mono, letterSpacing: ".08em" }}>AGENT ANALYSIS</Typography>
        {decision && <Chip label={decision.replace("_", " ")} size="small" sx={{ ml: "auto", fontSize: 9, bgcolor: "#ede9fe", color: C.ai, fontFamily: C.mono }} />}
      </Box>
      <Typography sx={{ fontSize: 12, color: C.textMuted, lineHeight: 1.6 }}>{rec ?? "Agent reviewed policy and escalated for human decision."}</Typography>
    </Box>
  )
}

function EscalationTimer({ hoursPending, warning }: { hoursPending: number; warning: boolean }) {
  if (!warning) return null
  const hoursLeft = Math.max(0, 24 - hoursPending)
  return (
    <Box sx={{ display: "flex", alignItems: "center", gap: 0.8, mt: 1 }}>
      <AccessTime sx={{ fontSize: 13, color: C.warn }} />
      <Typography sx={{ fontSize: 11, color: C.warn, fontFamily: C.mono }}>
        Escalates in ~{hoursLeft.toFixed(0)}h if no action
      </Typography>
    </Box>
  )
}

// ── Approval Card ─────────────────────────────────────────────
function ApprovalCard({ item, managerId, onAction }: { item: any; managerId: string; onAction: () => void }) {
  const [loading, setLoading] = useState(false)
  const [sendBackOpen, setSendBackOpen] = useState(false)
  const [sendBackComment, setSendBackComment] = useState("")
  const [error, setError] = useState("")

  const act = async (action: string, comment?: string) => {
    setLoading(true); setError("")
    try {
      const params = new URLSearchParams({ action, approver_id: managerId })
      if (comment) params.append("comment", comment)
      const r = await fetch(`${API}/approvals/${item.id}/action?${params}`, { method: "POST" })
      if (!r.ok) { const d = await r.json(); throw new Error(d.detail || "Action failed") }
      onAction()
    } catch (e: any) { setError(e.message) }
    finally { setLoading(false) }
  }

  const isConflict = item.conflict_of_interest
  const priorityBorderColor = { urgent: C.danger, high: C.danger, medium: C.warn, low: C.good }[item.ticket_priority?.toLowerCase()] ?? C.border

  return (
    <Card sx={{ bgcolor: C.surface, border: `1px solid ${priorityBorderColor}`, borderRadius: "12px", p: 2.5, mb: 2 }}>
      {/* Header */}
      <Box sx={{ display: "flex", alignItems: "flex-start", gap: 1.5, mb: 1.5 }}>
        <Box sx={{ flex: 1 }}>
          <Box sx={{ display: "flex", alignItems: "center", gap: 1, flexWrap: "wrap" }}>
            <Typography sx={{ fontFamily: C.mono, fontSize: 11, color: C.accent }}>{item.ticket_id}</Typography>
            <Chip label={item.ticket_priority?.toUpperCase() ?? "MEDIUM"} size="small"
              sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${priorityBorderColor}`, color: priorityBorderColor, fontFamily: C.mono }} />
            <Chip label={item.ticket_category} size="small"
              sx={{ fontSize: 9, bgcolor: C.surfaceAlt, color: C.textMuted, fontFamily: C.mono }} />
            {item.hours_pending > 0 && (
              <Chip label={`${item.hours_pending}h pending`} size="small"
                sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${C.border}`, color: C.textMuted, fontFamily: C.mono }} />
            )}
          </Box>
          <Typography sx={{ fontWeight: 700, fontSize: 15, color: C.text, mt: 0.5 }}>{item.ticket_title}</Typography>
          <Typography sx={{ fontSize: 12, color: C.textMuted, mt: 0.3 }}>
            Requested by <strong style={{ color: C.text }}>{item.requester_id}</strong> · {item.reason}
          </Typography>
        </Box>
      </Box>

      {/* AR1: conflict-of-interest warning */}
      {isConflict && (
        <Alert severity="error" icon={<Warning />} sx={{ mb: 1.5, borderRadius: "8px", fontSize: 12 }}>
          <strong>Conflict of interest (AR1):</strong> You cannot approve your own request. This will be escalated to HR.
        </Alert>
      )}

      {/* AI recommendation */}
      <AiPanel rec={item.agent_recommendation} decision={item.agent_decision} />

      {/* Escalation timer */}
      <EscalationTimer hoursPending={item.hours_pending} warning={item.escalation_warning} />

      {error && <Alert severity="error" sx={{ mt: 1.5, borderRadius: "8px", fontSize: 12 }}>{error}</Alert>}

      {/* Actions */}
      {!isConflict && (
        <Box sx={{ display: "flex", gap: 1, mt: 2, flexWrap: "wrap" }}>
          <Button size="small" variant="contained" startIcon={<CheckCircle sx={{ fontSize: 14 }} />}
            disabled={loading} onClick={() => act("APPROVE")}
            sx={{ bgcolor: `${C.good}20 !important`, color: C.good, border: `1px solid ${C.good}40`, borderRadius: "8px", fontSize: 12, fontWeight: 700, textTransform: "none", "&:hover": { bgcolor: `${C.good}35 !important` } }}>
            Approve
          </Button>
          <Button size="small" variant="outlined" startIcon={<Cancel sx={{ fontSize: 14 }} />}
            disabled={loading} onClick={() => act("REJECT")}
            sx={{ color: C.danger, borderColor: `${C.danger}40`, borderRadius: "8px", fontSize: 12, fontWeight: 700, textTransform: "none", "&:hover": { borderColor: C.danger, bgcolor: `${C.danger}10` } }}>
            Reject
          </Button>
          <Button size="small" variant="outlined" startIcon={<Undo sx={{ fontSize: 14 }} />}
            disabled={loading} onClick={() => setSendBackOpen(true)}
            sx={{ color: C.warn, borderColor: `${C.warn}40`, borderRadius: "8px", fontSize: 12, fontWeight: 700, textTransform: "none", "&:hover": { borderColor: C.warn, bgcolor: `${C.warn}10` } }}>
            Send Back
          </Button>
          {loading && <CircularProgress size={18} sx={{ color: C.accent, alignSelf: "center" }} />}
        </Box>
      )}

      {/* Send-back dialog */}
      <Dialog open={sendBackOpen} onClose={() => setSendBackOpen(false)} PaperProps={{ sx: { bgcolor: C.surface, border: `1px solid ${C.border}`, borderRadius: "16px" } }}>
        <DialogTitle sx={{ color: C.text, fontSize: 16, fontWeight: 700 }}>Send Back for Clarification</DialogTitle>
        <DialogContent>
          <Typography sx={{ fontSize: 13, color: C.textMuted, mb: 2 }}>
            The employee will receive a notification with your comment and can resubmit with more information.
          </Typography>
          <TextField fullWidth multiline rows={3} label="Reason / what's needed"
            value={sendBackComment} onChange={e => setSendBackComment(e.target.value)}
            sx={{ "& .MuiOutlinedInput-root": { borderRadius: "10px", color: C.text, "& fieldset": { borderColor: C.border } }, "& .MuiInputLabel-root": { color: C.textMuted } }} />
        </DialogContent>
        <DialogActions sx={{ p: 2, gap: 1 }}>
          <Button onClick={() => setSendBackOpen(false)} sx={{ color: C.textMuted, textTransform: "none" }}>Cancel</Button>
          <Button variant="contained" onClick={() => { act("SEND_BACK", sendBackComment); setSendBackOpen(false) }}
            sx={{ bgcolor: `${C.warn}20 !important`, color: C.warn, border: `1px solid ${C.warn}40`, borderRadius: "8px", textTransform: "none" }}>
            Send Back
          </Button>
        </DialogActions>
      </Dialog>
    </Card>
  )
}

// ── Main component ────────────────────────────────────────────
interface Props { user: any; initialTab?: string }

const ManagerDashboard: React.FC<Props> = ({ user, initialTab }) => {
  const managerId = user.id || user.username

  const TAB_MAP: Record<string, number> = {
    "m-approvals": 0, "approvals": 0, "overview": 0,
    "m-team": 1, "team-tickets": 1,
    "m-notifications": 2,
    "m-contested": 3,
    "m-audit": 4,
  }
  const tabFromProp = initialTab ? (TAB_MAP[initialTab] ?? 0) : 0

  // Global state
  const [tab, setTab] = useState(tabFromProp)

  // Sync when prop changes (sidebar click after mount)
  useEffect(() => { setTab(tabFromProp) }, [initialTab])
  const [loading, setLoading] = useState(true)

  // Approval queue
  const [approvals, setApprovals] = useState<any[]>([])

  // Team tickets
  const [teamTickets, setTeamTickets] = useState<any[]>([])
  const [teamStats, setTeamStats] = useState<any>({})
  const [ticketSearch, setTicketSearch] = useState("")
  const [ticketStatus, setTicketStatus] = useState("")
  const [ticketPriority, setTicketPriority] = useState("")
  const [overdueOnly, setOverdueOnly] = useState(false)

  // Notifications
  const [notifications, setNotifications] = useState<any[]>([])

  // Contested
  const [contested, setContested] = useState<any[]>([])

  // Audit history
  const [auditHistory, setAuditHistory] = useState<any[]>([])

  // ── data loading ───────────────────────────────────────────
  const loadApprovals = useCallback(async () => {
    try {
      const r = await fetch(`${API}/approvals/manager-queue?manager_id=${managerId}`)
      if (r.ok) setApprovals(await r.json())
    } catch { setApprovals([]) }
  }, [managerId])

  const loadTeamTickets = useCallback(async () => {
    try {
      const params = new URLSearchParams({ manager_id: managerId })
      if (ticketSearch) params.append("search", ticketSearch)
      if (ticketStatus) params.append("status", ticketStatus)
      if (ticketPriority) params.append("priority", ticketPriority)
      if (overdueOnly) params.append("overdue_only", "true")
      const [tR, sR] = await Promise.all([
        fetch(`${API}/tickets/team?${params}`),
        fetch(`${API}/tickets/team/stats?manager_id=${managerId}`),
      ])
      if (tR.ok) setTeamTickets(await tR.json())
      if (sR.ok) setTeamStats(await sR.json())
    } catch { setTeamTickets([]) }
  }, [managerId, ticketSearch, ticketStatus, ticketPriority, overdueOnly])

  const loadNotifications = useCallback(async () => {
    try {
      const r = await fetch(`${API}/tickets/me/notifications?user_id=${managerId}`)
      if (r.ok) {
        const data = await r.json()
        setNotifications(Array.isArray(data) ? data : data.notifications ?? [])
      }
    } catch { setNotifications([]) }
  }, [managerId])

  const loadContested = useCallback(async () => {
    try {
      const r = await fetch(`${API}/tickets/contested?manager_id=${managerId}`)
      if (r.ok) setContested(await r.json())
    } catch { setContested([]) }
  }, [managerId])

  const loadAudit = useCallback(async () => {
    try {
      const r = await fetch(`${API}/approvals/history?approver_id=${managerId}`)
      if (r.ok) setAuditHistory(await r.json())
    } catch { setAuditHistory([]) }
  }, [managerId])

  const loadAll = useCallback(async () => {
    setLoading(true)
    await Promise.all([loadApprovals(), loadTeamTickets(), loadNotifications(), loadContested(), loadAudit()])
    setLoading(false)
  }, [loadApprovals, loadTeamTickets, loadNotifications, loadContested, loadAudit])

  useEffect(() => { loadAll() }, [loadAll])
  useEffect(() => { loadTeamTickets() }, [loadTeamTickets])

  const markNotifRead = async (id: number) => {
    await fetch(`${API}/tickets/me/notifications/${id}/read`, { method: "POST" })
    setNotifications(prev => prev.map(n => n.id === id ? { ...n, is_read: true } : n))
  }

  const markAllRead = async () => {
    await Promise.all(notifications.filter(n => !n.is_read).map(n => markNotifRead(n.id)))
  }

  // tabs
  const pendingCount = approvals.filter(a => !a.conflict_of_interest).length
  const unreadCount  = notifications.filter(n => !n.is_read).length
  const contestedCount = contested.length

  const TABS = [
    { label: "Approval Queue", badge: pendingCount },
    { label: "Team Tickets",   badge: teamStats.overdue ?? 0 },
    { label: "Notifications",  badge: unreadCount },
    { label: "Contested",      badge: contestedCount },
    { label: "Audit Log",      badge: 0 },
  ]

  // ── render tabs ─────────────────────────────────────────────

  const renderApprovals = () => (
    <Box>
      <Alert severity="info" icon={<SmartToy sx={{ fontSize: 16 }} />}
        sx={{ mb: 2.5, borderRadius: "10px", fontSize: 12, bgcolor: "#f5f3ff", border: "1px solid #c4b5fd", color: C.text }}>
        Each request shows the <strong>Agent Analysis</strong> — Gemini checked company policy and provides a recommendation. <strong>You make the final decision.</strong> Approval, rejection, and send-back are all logged immutably (SP4).
      </Alert>

      {loading ? (
        <Box sx={{ display: "flex", justifyContent: "center", py: 5 }}><CircularProgress sx={{ color: C.accent }} /></Box>
      ) : approvals.length === 0 ? (
        <Box sx={{ textAlign: "center", py: 6 }}>
          <CheckCircle sx={{ fontSize: 48, color: C.good, mb: 1 }} />
          <Typography sx={{ color: C.text, fontWeight: 700, fontSize: 16 }}>All caught up!</Typography>
          <Typography sx={{ color: C.textMuted, fontSize: 13, mt: 0.5 }}>No pending approvals in your queue.</Typography>
        </Box>
      ) : (
        approvals.map(a => (
          <ApprovalCard key={a.id} item={a} managerId={managerId} onAction={() => { loadApprovals(); loadTeamTickets(); loadNotifications() }} />
        ))
      )}
    </Box>
  )

  const renderTeamTickets = () => (
    <Box>
      {/* Filters */}
      <Box sx={{ display: "flex", gap: 1.5, mb: 2.5, flexWrap: "wrap", alignItems: "flex-end" }}>
        <TextField size="small" placeholder="Search tickets…" value={ticketSearch}
          onChange={e => setTicketSearch(e.target.value)}
          InputProps={{ startAdornment: <InputAdornment position="start"><Search sx={{ fontSize: 16, color: C.textMuted }} /></InputAdornment> }}
          sx={{ minWidth: 220, "& .MuiOutlinedInput-root": { borderRadius: "10px", color: C.text, "& fieldset": { borderColor: C.border }, bgcolor: C.surface } }} />
        <FormControl size="small" sx={{ minWidth: 130 }}>
          <InputLabel sx={{ color: C.textMuted }}>Status</InputLabel>
          <Select value={ticketStatus} label="Status" onChange={e => setTicketStatus(e.target.value)}
            sx={{ borderRadius: "10px", color: C.text, "& .MuiOutlinedInput-notchedOutline": { borderColor: C.border }, bgcolor: C.surface }}>
            <MenuItem value="">All</MenuItem>
            {["NEW","TRIAGED","IN_PROGRESS","WAITING_APPROVAL","RESOLVED","REOPENED","ESCALATED","CONTESTED"].map(s => <MenuItem key={s} value={s}>{s}</MenuItem>)}
          </Select>
        </FormControl>
        <FormControl size="small" sx={{ minWidth: 120 }}>
          <InputLabel sx={{ color: C.textMuted }}>Priority</InputLabel>
          <Select value={ticketPriority} label="Priority" onChange={e => setTicketPriority(e.target.value)}
            sx={{ borderRadius: "10px", color: C.text, "& .MuiOutlinedInput-notchedOutline": { borderColor: C.border }, bgcolor: C.surface }}>
            <MenuItem value="">All</MenuItem>
            {["urgent","high","medium","low"].map(p => <MenuItem key={p} value={p}>{p}</MenuItem>)}
          </Select>
        </FormControl>
        <Button size="small" variant={overdueOnly ? "contained" : "outlined"}
          onClick={() => setOverdueOnly(v => !v)}
          sx={{ borderRadius: "8px", textTransform: "none", fontSize: 12,
            ...(overdueOnly ? { bgcolor: `${C.danger}20 !important`, color: C.danger, border: `1px solid ${C.danger}60` }
                            : { color: C.textMuted, borderColor: C.border }) }}>
          <Warning sx={{ fontSize: 13, mr: 0.5 }} />Overdue only
        </Button>
        <Button size="small" onClick={() => { setTicketSearch(""); setTicketStatus(""); setTicketPriority(""); setOverdueOnly(false) }}
          sx={{ color: C.textMuted, textTransform: "none", fontSize: 12 }}>Clear</Button>
        <Typography sx={{ ml: "auto", fontSize: 12, color: C.textMuted, alignSelf: "center" }}>
          {teamTickets.length} ticket{teamTickets.length !== 1 ? "s" : ""}
        </Typography>
      </Box>

      {/* Table */}
      <Card sx={{ bgcolor: C.surface, border: `1px solid ${C.border}`, borderRadius: "12px", overflow: "hidden" }}>
        <Table size="small" aria-label="Team tickets">
          <TableHead>
            <TableRow sx={{ bgcolor: C.surfaceAlt }}>
              {["ID","Title","Employee","Priority","Status","Due","Multi-dept"].map(h => (
                <TableCell key={h} sx={{ color: C.textMuted, fontFamily: C.mono, fontSize: 10, textTransform: "uppercase", letterSpacing: ".06em", py: 1.5, border: "none" }}>{h}</TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {teamTickets.length === 0 ? (
              <TableRow><TableCell colSpan={7} sx={{ textAlign: "center", py: 4, color: C.textMuted, border: "none" }}>No tickets match the current filters</TableCell></TableRow>
            ) : teamTickets.map(t => (
              <TableRow key={t.id} sx={{ "&:hover": { bgcolor: C.surfaceAlt }, "&:last-child td": { border: "none" } }}>
                <TableCell sx={{ fontFamily: C.mono, fontSize: 11, color: C.accent, py: 1.2, border: "none" }}>{t.id}</TableCell>
                <TableCell sx={{ maxWidth: 240, py: 1.2, border: "none" }}>
                  <Typography sx={{ fontSize: 13, color: C.text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{t.title}</Typography>
                </TableCell>
                <TableCell sx={{ fontSize: 12, color: C.textMuted, py: 1.2, border: "none" }}>{t.owner}</TableCell>
                <TableCell sx={{ py: 1.2, border: "none" }}>
                  <Chip label={t.priority} size="small" sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${priorityColor(t.priority)}`, color: priorityColor(t.priority), fontFamily: C.mono }} />
                </TableCell>
                <TableCell sx={{ py: 1.2, border: "none" }}>
                  <Chip label={t.status} size="small" sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${statusColor(t.status)}40`, color: statusColor(t.status), fontFamily: C.mono }} />
                </TableCell>
                <TableCell sx={{ py: 1.2, border: "none" }}>
                  {t.due_date ? (
                    <Box sx={{ display: "flex", alignItems: "center", gap: 0.5 }}>
                      {t.is_overdue && <Warning sx={{ fontSize: 12, color: C.danger }} />}
                      <Typography sx={{ fontSize: 11, fontFamily: C.mono, color: t.is_overdue ? C.danger : C.textMuted }}>
                        {new Date(t.due_date).toLocaleDateString()}
                      </Typography>
                    </Box>
                  ) : <Typography sx={{ fontSize: 11, color: C.border }}>—</Typography>}
                </TableCell>
                <TableCell sx={{ py: 1.2, border: "none" }}>
                  {t.is_multi_dept && <Chip label="Multi-dept" size="small" sx={{ fontSize: 9, bgcolor: "#f0f9ff", color: C.accent, border: `1px solid #bae6fd` }} />}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>
    </Box>
  )

  const renderNotifications = () => (
    <Box>
      <Box sx={{ display: "flex", justifyContent: "space-between", mb: 2 }}>
        <Typography sx={{ color: C.textMuted, fontSize: 13 }}>{unreadCount} unread</Typography>
        {unreadCount > 0 && (
          <Button size="small" onClick={markAllRead} sx={{ color: C.accent, textTransform: "none", fontSize: 12 }}>Mark all read</Button>
        )}
      </Box>
      {notifications.length === 0 ? (
        <Box sx={{ textAlign: "center", py: 5 }}>
          <Notifications sx={{ fontSize: 40, color: C.border, mb: 1 }} />
          <Typography sx={{ color: C.textMuted }}>No notifications yet</Typography>
        </Box>
      ) : notifications.map(n => (
        <Card key={n.id} onClick={() => !n.is_read && markNotifRead(n.id)}
          sx={{ bgcolor: n.is_read ? C.surface : "#f0f9ff", border: `1px solid ${n.is_read ? C.border : "#bae6fd"}`, borderRadius: "10px", p: 2, mb: 1.5, cursor: n.is_read ? "default" : "pointer", "&:hover": { borderColor: C.borderHi } }}>
          <Box sx={{ display: "flex", justifyContent: "space-between", mb: 0.5 }}>
            <Typography sx={{ fontSize: 13, fontWeight: n.is_read ? 400 : 700, color: C.text }}>{n.title}</Typography>
            {!n.is_read && <Box sx={{ width: 8, height: 8, borderRadius: "50%", bgcolor: C.accent, mt: 0.5, flexShrink: 0 }} />}
          </Box>
          <Typography sx={{ fontSize: 12, color: C.textMuted, lineHeight: 1.5 }}>{n.message}</Typography>
          {n.created_at && <Typography sx={{ fontSize: 10, color: C.border, fontFamily: C.mono, mt: 0.8 }}>{new Date(n.created_at).toLocaleString()}</Typography>}
        </Card>
      ))}
    </Box>
  )

  const renderContested = () => (
    <Box>
      <Alert severity="warning" icon={<GavelOutlined />} sx={{ mb: 2.5, borderRadius: "10px", fontSize: 12 }}>
        These employees have <strong>contested an agent decision (AR3)</strong>. Each needs an independent human review — the agent's conclusion cannot stand without your sign-off.
      </Alert>
      {contested.length === 0 ? (
        <Box sx={{ textAlign: "center", py: 5 }}>
          <GavelOutlined sx={{ fontSize: 40, color: C.border, mb: 1 }} />
          <Typography sx={{ color: C.textMuted }}>No contested decisions in your team</Typography>
        </Box>
      ) : contested.map(t => (
        <Card key={t.id} sx={{ bgcolor: C.surface, border: `1px solid #fdba74`, borderRadius: "12px", p: 2.5, mb: 2 }}>
          <Box sx={{ display: "flex", gap: 1, mb: 1, flexWrap: "wrap" }}>
            <Typography sx={{ fontFamily: C.mono, fontSize: 11, color: C.accent }}>{t.id}</Typography>
            <Chip label={t.category} size="small" sx={{ fontSize: 9, bgcolor: C.surfaceAlt, color: C.textMuted, fontFamily: C.mono }} />
            <Chip label={t.priority} size="small" sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${priorityColor(t.priority)}`, color: priorityColor(t.priority), fontFamily: C.mono }} />
          </Box>
          <Typography sx={{ fontWeight: 700, fontSize: 15, color: C.text }}>{t.title}</Typography>
          <Typography sx={{ fontSize: 12, color: C.textMuted, mt: 0.5 }}>Raised by <strong style={{ color: C.text }}>{t.owner}</strong></Typography>
          <Box sx={{ bgcolor: "#fff7ed", border: "1px solid #fdba74", borderRadius: "8px", p: 1.5, mt: 1.5 }}>
            <Typography sx={{ fontSize: 12, color: "#FB923C" }}><strong>Contest reason:</strong> {t.contest_reason}</Typography>
            {t.contested_at && <Typography sx={{ fontSize: 10, color: C.textMuted, fontFamily: C.mono, mt: 0.5 }}>{new Date(t.contested_at).toLocaleString()}</Typography>}
          </Box>
          <Box sx={{ display: "flex", gap: 1, mt: 2 }}>
            <Button size="small" variant="outlined"
              sx={{ color: C.accent, borderColor: `${C.accent}40`, borderRadius: "8px", fontSize: 12, textTransform: "none" }}>
              <ArrowForward sx={{ fontSize: 13, mr: 0.5 }} /> Review Ticket
            </Button>
            <Button size="small" variant="outlined"
              sx={{ color: C.warn, borderColor: `${C.warn}40`, borderRadius: "8px", fontSize: 12, textTransform: "none" }}>
              Escalate to HR
            </Button>
          </Box>
        </Card>
      ))}
    </Box>
  )

  const renderAudit = () => (
    <Box>
      <Alert severity="info" icon={<InfoOutlined />} sx={{ mb: 2.5, borderRadius: "10px", fontSize: 12, bgcolor: "#f0f9ff", border: "1px solid #bae6fd", color: C.text }}>
        <strong>Immutable audit log (SP4).</strong> Every approval, rejection, and send-back you made is recorded with who requested it, what changed, who approved it, and when.
      </Alert>
      <Card sx={{ bgcolor: C.surface, border: `1px solid ${C.border}`, borderRadius: "12px", overflow: "hidden" }}>
        <Table size="small" aria-label="Audit log">
          <TableHead>
            <TableRow sx={{ bgcolor: C.surfaceAlt }}>
              {["Ticket","Title","Requested by","Your Decision","Agent Recommendation","Decided At"].map(h => (
                <TableCell key={h} sx={{ color: C.textMuted, fontFamily: C.mono, fontSize: 10, textTransform: "uppercase", letterSpacing: ".06em", py: 1.5, border: "none" }}>{h}</TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {auditHistory.length === 0 ? (
              <TableRow><TableCell colSpan={6} sx={{ textAlign: "center", py: 4, color: C.textMuted, border: "none" }}>No approval history yet</TableCell></TableRow>
            ) : auditHistory.map(a => (
              <TableRow key={a.id} sx={{ "&:last-child td": { border: "none" }, "&:hover": { bgcolor: C.surfaceAlt } }}>
                <TableCell sx={{ fontFamily: C.mono, fontSize: 11, color: C.accent, py: 1.2, border: "none" }}>{a.ticket_id}</TableCell>
                <TableCell sx={{ maxWidth: 200, py: 1.2, border: "none" }}>
                  <Typography sx={{ fontSize: 12, color: C.text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{a.ticket_title}</Typography>
                </TableCell>
                <TableCell sx={{ fontSize: 12, color: C.textMuted, py: 1.2, border: "none" }}>{a.requester_id}</TableCell>
                <TableCell sx={{ py: 1.2, border: "none" }}>
                  <Chip label={a.status} size="small" sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${statusColor(a.status)}40`, color: statusColor(a.status), fontFamily: C.mono }} />
                </TableCell>
                <TableCell sx={{ maxWidth: 220, py: 1.2, border: "none" }}>
                  <Typography sx={{ fontSize: 11, color: C.textMuted, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                    {a.agent_recommendation ?? "—"}
                  </Typography>
                </TableCell>
                <TableCell sx={{ fontSize: 11, fontFamily: C.mono, color: C.textMuted, whiteSpace: "nowrap", py: 1.2, border: "none" }}>
                  {a.resolved_at ? new Date(a.resolved_at).toLocaleString() : "—"}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>
    </Box>
  )

  // ── layout ─────────────────────────────────────────────────
  return (
    <Box sx={{ bgcolor: C.bg, minHeight: "100vh", color: C.text }}>
      {/* KPI strip */}
      <Box sx={{ px: { xs: 2, md: 3 }, pt: 3, pb: 2 }}>
        <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 2 }}>
          <Box>
            <Typography sx={{ fontWeight: 800, fontSize: 22, color: C.text, letterSpacing: "-.02em" }}>
              Manager Dashboard
            </Typography>
            <Typography sx={{ fontSize: 13, color: C.textMuted, mt: 0.3 }}>
              Welcome back, <strong style={{ color: C.text }}>{user.name || user.username}</strong> · {user.department}
            </Typography>
          </Box>
          <IconButton onClick={loadAll} disabled={loading} sx={{ color: C.textMuted, border: `1px solid ${C.border}`, borderRadius: "10px" }}>
            <Refresh sx={{ fontSize: 18 }} />
          </IconButton>
        </Box>

        <Grid container spacing={2}>
          <Grid size={{ xs: 6, sm: 4, md: 2 }}>
            <KPI label="Pending Approvals" value={pendingCount} color={pendingCount > 0 ? C.warn : C.good} onClick={() => setTab(0)} />
          </Grid>
          <Grid size={{ xs: 6, sm: 4, md: 2 }}>
            <KPI label="Team Tickets" value={teamStats.open ?? "—"} onClick={() => setTab(1)} />
          </Grid>
          <Grid size={{ xs: 6, sm: 4, md: 2 }}>
            <KPI label="Overdue" value={teamStats.overdue ?? 0} color={teamStats.overdue > 0 ? C.danger : C.good} onClick={() => { setTab(1); setOverdueOnly(true) }} />
          </Grid>
          <Grid size={{ xs: 6, sm: 4, md: 2 }}>
            <KPI label="Contested" value={contestedCount} color={contestedCount > 0 ? "#F97316" : C.good} onClick={() => setTab(3)} />
          </Grid>
          <Grid size={{ xs: 6, sm: 4, md: 2 }}>
            <KPI label="Unread Alerts" value={unreadCount} color={unreadCount > 0 ? C.accent : C.textMuted} onClick={() => setTab(2)} />
          </Grid>
          <Grid size={{ xs: 6, sm: 4, md: 2 }}>
            <KPI label="Team Size" value={teamStats.team_size ?? "—"} />
          </Grid>
        </Grid>
      </Box>

      <Divider sx={{ borderColor: C.border }} />

      {/* Tabs */}
      <Box sx={{ px: { xs: 2, md: 3 }, pt: 2 }}>
        <Tabs
          value={tab}
          onChange={(_, v) => setTab(v)}
          variant="scrollable"
          scrollButtons="auto"
          sx={{
            mb: 3,
            "& .MuiTab-root": { color: C.textMuted, textTransform: "none", fontSize: 13, fontWeight: 600, minHeight: 40 },
            "& .Mui-selected": { color: C.accent },
            "& .MuiTabs-indicator": { bgcolor: C.accent },
          }}
        >
          {TABS.map((t, i) => (
            <Tab key={i} label={
              <Box sx={{ display: "flex", alignItems: "center", gap: 0.8 }}>
                {t.label}
                {t.badge > 0 && (
                  <Chip label={t.badge} size="small" sx={{ height: 18, fontSize: 10, bgcolor: i === 0 ? `${C.warn}25` : i === 2 ? `${C.accent}25` : `${C.danger}25`, color: i === 0 ? C.warn : i === 2 ? C.accent : C.danger, fontFamily: C.mono }} />
                )}
              </Box>
            } />
          ))}
        </Tabs>

        {tab === 0 && renderApprovals()}
        {tab === 1 && renderTeamTickets()}
        {tab === 2 && renderNotifications()}
        {tab === 3 && renderContested()}
        {tab === 4 && renderAudit()}
      </Box>
    </Box>
  )
}

export default ManagerDashboard
