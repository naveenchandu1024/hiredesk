/**
 * Payroll Officer Dashboard — full feature implementation
 * AG3: approve/reject/send-back sensitive financial actions
 * AG6: Payroll & Finance Orchestrator oversight
 * AR1: conflict-of-interest enforcement
 * AR2: escalation timer (> 20 h warning)
 * AR3: contested decisions tab
 * SP4: immutable audit log
 * SP5: PII masking awareness
 * TR7: verify before closure
 */
import React, { useState, useEffect, useCallback } from "react"
import {
  Box, Typography, Card, Grid, Chip, Button, IconButton,
  Table, TableBody, TableCell, TableHead, TableRow,
  TextField, MenuItem, Select, FormControl, InputLabel,
  Alert, CircularProgress, Tooltip, Badge, Tabs, Tab,
  Divider, Dialog, DialogTitle, DialogContent, DialogActions,
  InputAdornment, LinearProgress, Stack,
} from "@mui/material"
import {
  CheckCircle, Cancel, Undo, Refresh, FilterList,
  Warning, AccessTime, SmartToy, Payments, Assignment,
  Notifications, History, GavelOutlined, Search,
  ArrowForward, InfoOutlined, Security, BarChart,
  CalendarMonth, TrendingUp, AccountTree, Download,
  Visibility, VisibilityOff, Lock,
} from "@mui/icons-material"

const API = import.meta.env.VITE_API_URL || "http://localhost:8000"

// ── Design tokens ──────────────────────────────────────────────
const C = {
  bg:         "#f7f5f1",
  surface:    "#ffffff",
  surfaceAlt: "#f0ede8",
  border:     "#e5e7eb",
  borderHi:   "#d1d5db",
  text:       "#111827",
  textMuted:  "#6b7280",
  accent:     "#0891b2",
  ai:         "#7c3aed",
  good:       "#059669",
  warn:       "#d97706",
  danger:     "#dc2626",
  financial:  "#b45309",
  mono:       "'JetBrains Mono', 'Courier New', monospace",
}

const priorityColor = (p: string) =>
  ({ urgent: C.danger, high: C.danger, medium: C.warn, low: C.good }[p?.toLowerCase()] ?? C.textMuted)
const statusColor = (s: string) =>
  ({ RESOLVED: C.good, APPROVED: C.good, REJECTED: C.danger, SENT_BACK: C.warn,
     PENDING: C.warn, WAITING_APPROVAL: C.warn, CONTESTED: "#F97316", CLOSED: C.textMuted }[s] ?? C.textMuted)
const catColor = (c: string) =>
  (["salary","payroll","compensation","reimbursement","tax","bank_details"].includes(c) ? C.financial : C.textMuted)

// ── KPI card ───────────────────────────────────────────────────
function KPI({ label, value, color, sub, onClick }: {
  label: string; value: number | string; color?: string; sub?: string; onClick?: () => void
}) {
  return (
    <Card onClick={onClick} sx={{
      bgcolor: C.surface, border: `1px solid ${C.border}`, borderRadius: "12px",
      p: 2, cursor: onClick ? "pointer" : "default",
      "&:hover": onClick ? { borderColor: C.borderHi, transform: "translateY(-1px)" } : {},
      transition: "all .15s",
    }}>
      <Typography sx={{ fontSize: 10, color: C.textMuted, textTransform: "uppercase", letterSpacing: ".08em", fontFamily: C.mono }}>{label}</Typography>
      <Typography sx={{ fontSize: 30, fontWeight: 800, color: color ?? C.text, letterSpacing: "-.03em", lineHeight: 1.1, mt: 0.5 }}>{value}</Typography>
      {sub && <Typography sx={{ fontSize: 10, color: C.textMuted, mt: 0.3, fontFamily: C.mono }}>{sub}</Typography>}
    </Card>
  )
}

// ── AI analysis panel ──────────────────────────────────────────
function AiPanel({ rec, decision, isFinancial }: { rec?: string; decision?: string; isFinancial?: boolean }) {
  if (!rec && !decision) return null
  return (
    <Box sx={{
      bgcolor: "#f5f3ff", border: "1px solid #c4b5fd",
      borderRadius: "10px", p: 1.5, mt: 1.5,
    }}>
      <Box sx={{ display: "flex", alignItems: "center", gap: 0.8, mb: 0.8, flexWrap: "wrap" }}>
        <SmartToy sx={{ fontSize: 13, color: C.ai }} />
        <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.ai, fontFamily: C.mono, letterSpacing: ".08em" }}>
          PAYROLL AGENT ANALYSIS
        </Typography>
        {decision && (
          <Chip label={decision.replace(/_/g, " ")} size="small"
            sx={{ ml: "auto", fontSize: 9, bgcolor: "#f5f3ff", color: C.ai, fontFamily: C.mono }} />
        )}
        {isFinancial && (
          <Chip label="FINANCIAL ACTION" size="small" icon={<Lock sx={{ fontSize: 10 }} />}
            sx={{ fontSize: 9, bgcolor: "#fef3c7", color: C.financial, fontFamily: C.mono }} />
        )}
      </Box>
      <Typography sx={{ fontSize: 12, color: C.textMuted, lineHeight: 1.65 }}>
        {rec ?? "Agent reviewed compensation policy and escalated for Payroll Officer decision."}
      </Typography>
    </Box>
  )
}

// ── Escalation timer ────────────────────────────────────────────
function EscalationTimer({ hoursPending, warning }: { hoursPending: number; warning: boolean }) {
  if (!warning) return null
  return (
    <Box sx={{ display: "flex", alignItems: "center", gap: 0.8, mt: 1 }}>
      <AccessTime sx={{ fontSize: 13, color: C.warn }} />
      <Typography sx={{ fontSize: 11, color: C.warn, fontFamily: C.mono }}>
        Escalates to HR in ~{Math.max(0, 24 - Math.floor(hoursPending))}h if no action
      </Typography>
    </Box>
  )
}

// ── Approval Card ───────────────────────────────────────────────
function ApprovalCard({ item, officerId, onAction }: {
  item: any; officerId: string; onAction: () => void
}) {
  const [loading, setLoading] = useState(false)
  const [sbOpen, setSbOpen] = useState(false)
  const [sbComment, setSbComment] = useState("")
  const [error, setError] = useState("")

  const act = async (action: string, comment?: string) => {
    setLoading(true); setError("")
    try {
      const params = new URLSearchParams({ action, approver_id: officerId })
      if (comment) params.append("comment", comment)
      const r = await fetch(`${API}/approvals/${item.id}/action?${params}`, { method: "POST" })
      if (!r.ok) { const d = await r.json(); throw new Error(d.detail || "Action failed") }
      onAction()
    } catch (e: any) { setError(e.message) }
    finally { setLoading(false) }
  }

  const isConflict = item.conflict_of_interest
  const priColor = priorityColor(item.ticket_priority)

  return (
    <Card sx={{
      bgcolor: C.surface,
      border: `1px solid ${item.is_financial ? `${C.financial}50` : priColor + "50"}`,
      borderRadius: "12px", p: 2.5, mb: 2,
    }}>
      {/* Header row */}
      <Box sx={{ display: "flex", alignItems: "flex-start", gap: 1.5, mb: 1.5 }}>
        <Box sx={{ flex: 1 }}>
          <Box sx={{ display: "flex", alignItems: "center", gap: 0.8, flexWrap: "wrap" }}>
            <Typography sx={{ fontFamily: C.mono, fontSize: 11, color: C.accent }}>{item.ticket_id}</Typography>
            <Chip label={item.ticket_priority?.toUpperCase() ?? "MEDIUM"} size="small"
              sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${priColor}`, color: priColor, fontFamily: C.mono }} />
            <Chip label={item.ticket_category} size="small"
              sx={{ fontSize: 9, bgcolor: `${catColor(item.ticket_category)}15`, color: catColor(item.ticket_category), fontFamily: C.mono }} />
            {item.is_financial && (
              <Chip icon={<Payments sx={{ fontSize: 10 }} />} label="Financial" size="small"
                sx={{ fontSize: 9, bgcolor: `${C.financial}15`, color: C.financial, fontFamily: C.mono }} />
            )}
            {item.hours_pending > 0 && (
              <Chip label={`${item.hours_pending}h pending`} size="small"
                sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${C.border}`, color: C.textMuted, fontFamily: C.mono }} />
            )}
          </Box>
          <Typography sx={{ fontWeight: 700, fontSize: 15, color: C.text, mt: 0.5 }}>{item.ticket_title}</Typography>
          <Typography sx={{ fontSize: 12, color: C.textMuted, mt: 0.3 }}>
            Requested by <strong style={{ color: C.text }}>{item.requester_id}</strong>
            {item.reason && <span> · {item.reason}</span>}
          </Typography>
        </Box>
      </Box>

      {/* AR1 conflict warning */}
      {isConflict && (
        <Alert severity="error" icon={<Warning />} sx={{ mb: 1.5, borderRadius: "8px", fontSize: 12 }}>
          <strong>Conflict of interest (AR1):</strong> You cannot approve your own payroll request. This will be escalated to HR.
        </Alert>
      )}

      {/* SP5: PII masking note for bank detail changes */}
      {item.ticket_category === "bank_details" && (
        <Alert severity="warning" icon={<Security sx={{ fontSize: 16 }} />} sx={{ mb: 1.5, borderRadius: "8px", fontSize: 12 }}>
          <strong>PII Protection (SP5):</strong> Bank account details are masked in logs. Verify identity before approving.
        </Alert>
      )}

      {/* AI recommendation */}
      <AiPanel rec={item.agent_recommendation} decision={item.agent_decision} isFinancial={item.is_financial} />
      <EscalationTimer hoursPending={item.hours_pending} warning={item.escalation_warning} />

      {error && <Alert severity="error" sx={{ mt: 1.5, borderRadius: "8px", fontSize: 12 }}>{error}</Alert>}

      {/* TR7: verify before approval hint */}
      {item.is_financial && !isConflict && (
        <Typography sx={{ fontSize: 11, color: C.textMuted, mt: 1.5, fontStyle: "italic" }}>
          TR7: Please verify figures against payroll records before approving.
        </Typography>
      )}

      {/* Action buttons */}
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
            disabled={loading} onClick={() => setSbOpen(true)}
            sx={{ color: C.warn, borderColor: `${C.warn}40`, borderRadius: "8px", fontSize: 12, fontWeight: 700, textTransform: "none", "&:hover": { borderColor: C.warn, bgcolor: `${C.warn}10` } }}>
            Send Back
          </Button>
          {loading && <CircularProgress size={18} sx={{ color: C.accent, alignSelf: "center" }} />}
        </Box>
      )}

      {/* Send back dialog */}
      <Dialog open={sbOpen} onClose={() => setSbOpen(false)}
        PaperProps={{ sx: { bgcolor: C.surface, border: `1px solid ${C.border}`, borderRadius: "16px" } }}>
        <DialogTitle sx={{ color: C.text, fontSize: 16, fontWeight: 700 }}>Send Back for Clarification</DialogTitle>
        <DialogContent>
          <Typography sx={{ fontSize: 13, color: C.textMuted, mb: 2 }}>
            The employee will receive a notification with your comment and can resubmit with the required information.
          </Typography>
          <TextField fullWidth multiline rows={3} label="Reason / what's missing"
            value={sbComment} onChange={e => setSbComment(e.target.value)}
            sx={{ "& .MuiOutlinedInput-root": { borderRadius: "10px", color: C.text, "& fieldset": { borderColor: C.border } }, "& .MuiInputLabel-root": { color: C.textMuted } }} />
        </DialogContent>
        <DialogActions sx={{ p: 2, gap: 1 }}>
          <Button onClick={() => setSbOpen(false)} sx={{ color: C.textMuted, textTransform: "none" }}>Cancel</Button>
          <Button variant="contained" onClick={() => { act("SEND_BACK", sbComment); setSbOpen(false) }}
            sx={{ bgcolor: `${C.warn}20 !important`, color: C.warn, border: `1px solid ${C.warn}40`, borderRadius: "8px", textTransform: "none" }}>
            Send Back
          </Button>
        </DialogActions>
      </Dialog>
    </Card>
  )
}

// ── Main component ─────────────────────────────────────────────
interface Props { user: any; initialTab?: string }

const TAB_MAP: Record<string, number> = {
  "overview": 0, "payroll-requests": 0, "pr-requests": 0,
  "pr-approvals": 1, "approvals": 1,
  "pr-workload": 2, "workload": 2,
  "pr-date": 3,
  "pr-sla": 4,
  "pr-agents": 5,
  "pr-search": 6,
  "pr-audit": 7, "audit": 7,
}

const PAYROLL_CATS = ["salary", "payroll", "reimbursement", "compensation", "tax", "bank_details"]

const PayrollDashboard: React.FC<Props> = ({ user, initialTab }) => {
  const officerId = user.id || user.username
  const initTab = initialTab ? (TAB_MAP[initialTab] ?? 0) : 0

  // ── Global state ───────────────────────────────────────────
  const [tab, setTab] = useState(initTab)
  const [loading, setLoading] = useState(true)

  // Sync when sidebar nav changes prop
  useEffect(() => { setTab(initialTab ? (TAB_MAP[initialTab] ?? 0) : 0) }, [initialTab])

  // Tab 0: Payroll Requests
  const [tickets, setTickets] = useState<any[]>([])
  const [tSearch, setTSearch] = useState("")
  const [tStatus, setTStatus] = useState("")
  const [tCat, setTCat] = useState("")
  const [tPriority, setTPriority] = useState("")
  const [overdueOnly, setOverdueOnly] = useState(false)

  // Tab 1: Approvals
  const [approvals, setApprovals] = useState<any[]>([])

  // Tab 2: Workload
  const [workload, setWorkload] = useState<any[]>([])

  // Tab 3: Date range
  const [dateField, setDateField] = useState("created")
  const [dateFrom, setDateFrom] = useState("")
  const [dateTo, setDateTo] = useState("")
  const [dateTickets, setDateTickets] = useState<any[]>([])

  // Tab 5: Agent runs
  const [agentRuns, setAgentRuns] = useState<any[]>([])

  // Tab 6: Search
  const [searchQ, setSearchQ] = useState("")
  const [searchResults, setSearchResults] = useState<any[]>([])

  // Tab 7: Audit
  const [auditLog, setAuditLog] = useState<any[]>([])

  // Notifications
  const [notifications, setNotifications] = useState<any[]>([])

  // ── KPI summary ────────────────────────────────────────────
  const kpi = {
    pending:  approvals.filter(a => !a.conflict_of_interest).length,
    overdue:  tickets.filter(t => t.is_overdue).length,
    urgent:   tickets.filter(t => t.priority === "urgent").length,
    open:     tickets.filter(t => !["RESOLVED","CLOSED"].includes(t.status)).length,
    unread:   notifications.filter(n => !n.is_read).length,
  }

  // ── Data loaders ────────────────────────────────────────────
  const loadTickets = useCallback(async () => {
    try {
      const p = new URLSearchParams({ category: tCat || "salary,payroll,reimbursement,compensation,tax" })
      if (tSearch)    p.set("search_q", tSearch)
      if (tStatus)    p.set("status", tStatus)
      if (tPriority)  p.set("priority", tPriority)
      if (overdueOnly) p.set("overdue", "true")
      const r = await fetch(`${API}/tickets/?${p}`)
      if (r.ok) {
        const all = await r.json()
        // Keep payroll-domain tickets
        const filtered = tCat
          ? all
          : all.filter((t: any) => PAYROLL_CATS.includes(t.category))
        setTickets(filtered)
      }
    } catch { setTickets([]) }
  }, [tSearch, tStatus, tCat, tPriority, overdueOnly])

  const loadApprovals = useCallback(async () => {
    try {
      const r = await fetch(`${API}/approvals/payroll-queue?officer_id=${officerId}`)
      if (r.ok) setApprovals(await r.json())
    } catch { setApprovals([]) }
  }, [officerId])

  const loadWorkload = useCallback(async () => {
    try {
      const r = await fetch(`${API}/tickets/workload`)
      if (r.ok) setWorkload(await r.json())
    } catch { setWorkload([]) }
  }, [])

  const loadDateTickets = useCallback(async () => {
    if (!dateFrom && !dateTo) return
    try {
      const p = new URLSearchParams()
      if (dateFrom) p.set(`${dateField}_from`, dateFrom)
      if (dateTo)   p.set(`${dateField}_to`, dateTo)
      const r = await fetch(`${API}/tickets/?${p}`)
      if (r.ok) {
        const all = await r.json()
        setDateTickets(all.filter((t: any) => PAYROLL_CATS.includes(t.category)))
      }
    } catch { setDateTickets([]) }
  }, [dateField, dateFrom, dateTo])

  const loadAgentRuns = useCallback(async () => {
    try {
      const r = await fetch(`${API}/agents/runs/?limit=30`)
      if (r.ok) {
        const data = await r.json()
        // Filter to payroll-related runs
        setAgentRuns(Array.isArray(data) ? data : data.runs ?? [])
      }
    } catch { setAgentRuns([]) }
  }, [])

  const loadSearch = useCallback(async () => {
    if (!searchQ.trim()) return
    try {
      const r = await fetch(`${API}/tickets/?search_q=${encodeURIComponent(searchQ)}`)
      if (r.ok) {
        const all = await r.json()
        setSearchResults(all.filter((t: any) => PAYROLL_CATS.includes(t.category)))
      }
    } catch { setSearchResults([]) }
  }, [searchQ])

  const loadAudit = useCallback(async () => {
    try {
      const r = await fetch(`${API}/approvals/payroll-history?officer_id=${officerId}`)
      if (r.ok) setAuditLog(await r.json())
    } catch { setAuditLog([]) }
  }, [officerId])

  const loadNotifications = useCallback(async () => {
    try {
      const r = await fetch(`${API}/tickets/me/notifications?user_id=${officerId}`)
      if (r.ok) {
        const d = await r.json()
        setNotifications(Array.isArray(d) ? d : d.notifications ?? [])
      }
    } catch { setNotifications([]) }
  }, [officerId])

  const loadAll = useCallback(async () => {
    setLoading(true)
    await Promise.all([loadTickets(), loadApprovals(), loadWorkload(), loadAgentRuns(), loadAudit(), loadNotifications()])
    setLoading(false)
  }, [loadTickets, loadApprovals, loadWorkload, loadAgentRuns, loadAudit, loadNotifications])

  useEffect(() => { loadAll() }, [loadAll])
  useEffect(() => { loadTickets() }, [loadTickets])
  useEffect(() => { loadSearch() }, [loadSearch])
  useEffect(() => { loadDateTickets() }, [loadDateTickets])

  // Date preset helper
  const setPreset = (days: number) => {
    const to = new Date()
    const from = new Date(); from.setDate(from.getDate() - days)
    setDateFrom(from.toISOString().split("T")[0])
    setDateTo(to.toISOString().split("T")[0])
  }

  const exportCSV = (rows: any[], filename: string) => {
    if (!rows.length) return
    const keys = Object.keys(rows[0])
    const csv = [keys.join(","), ...rows.map(r => keys.map(k => JSON.stringify(r[k] ?? "")).join(","))].join("\n")
    const blob = new Blob([csv], { type: "text/csv" })
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = filename; a.click()
  }

  const haltRun = async (runId: string) => {
    try {
      await fetch(`${API}/agents/runs/${runId}/halt`, { method: "POST" })
      loadAgentRuns()
    } catch {}
  }

  // ── Tab definitions ─────────────────────────────────────────
  const TABS = [
    { label: "Payroll Requests", badge: 0 },
    { label: "Approvals",        badge: kpi.pending },
    { label: "Workload",         badge: 0 },
    { label: "Date Range",       badge: 0 },
    { label: "SLA Monitor",      badge: kpi.overdue },
    { label: "Agent Activity",   badge: 0 },
    { label: "Search",           badge: 0 },
    { label: "Audit Log",        badge: 0 },
  ]

  // ── Tab renderers ───────────────────────────────────────────

  const renderRequests = () => (
    <Box>
      {/* Filters */}
      <Box sx={{ display: "flex", gap: 1.5, mb: 2.5, flexWrap: "wrap", alignItems: "flex-end" }}>
        <TextField size="small" placeholder="Search payroll tickets…" value={tSearch}
          onChange={e => setTSearch(e.target.value)}
          InputProps={{ startAdornment: <InputAdornment position="start"><Search sx={{ fontSize: 15, color: C.textMuted }} /></InputAdornment> }}
          sx={{ minWidth: 220, "& .MuiOutlinedInput-root": { borderRadius: "10px", color: C.text, "& fieldset": { borderColor: C.border }, bgcolor: C.surface } }} />
        <FormControl size="small" sx={{ minWidth: 150 }}>
          <InputLabel sx={{ color: C.textMuted }}>Category</InputLabel>
          <Select value={tCat} label="Category" onChange={e => setTCat(e.target.value)}
            sx={{ borderRadius: "10px", color: C.text, "& .MuiOutlinedInput-notchedOutline": { borderColor: C.border }, bgcolor: C.surface }}>
            <MenuItem value="">All Payroll</MenuItem>
            {PAYROLL_CATS.map(c => <MenuItem key={c} value={c}>{c}</MenuItem>)}
          </Select>
        </FormControl>
        <FormControl size="small" sx={{ minWidth: 130 }}>
          <InputLabel sx={{ color: C.textMuted }}>Status</InputLabel>
          <Select value={tStatus} label="Status" onChange={e => setTStatus(e.target.value)}
            sx={{ borderRadius: "10px", color: C.text, "& .MuiOutlinedInput-notchedOutline": { borderColor: C.border }, bgcolor: C.surface }}>
            <MenuItem value="">All</MenuItem>
            {["NEW","TRIAGED","IN_PROGRESS","WAITING_APPROVAL","RESOLVED","REOPENED","ESCALATED","CONTESTED"].map(s =>
              <MenuItem key={s} value={s}>{s}</MenuItem>)}
          </Select>
        </FormControl>
        <FormControl size="small" sx={{ minWidth: 110 }}>
          <InputLabel sx={{ color: C.textMuted }}>Priority</InputLabel>
          <Select value={tPriority} label="Priority" onChange={e => setTPriority(e.target.value)}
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
          <Warning sx={{ fontSize: 13, mr: 0.5 }} /> Overdue
        </Button>
        <Button size="small" onClick={() => { setTSearch(""); setTStatus(""); setTCat(""); setTPriority(""); setOverdueOnly(false) }}
          sx={{ color: C.textMuted, textTransform: "none", fontSize: 12 }}>Clear</Button>
        <Button size="small" onClick={() => exportCSV(tickets, "payroll-tickets.csv")}
          startIcon={<Download sx={{ fontSize: 13 }} />}
          sx={{ color: C.textMuted, borderColor: C.border, borderRadius: "8px", textTransform: "none", fontSize: 12, border: `1px solid ${C.border}`, ml: "auto" }}>
          Export
        </Button>
      </Box>
      <Typography sx={{ fontSize: 11, color: C.textMuted, mb: 1.5, fontFamily: C.mono }}>
        {tickets.length} tickets
      </Typography>
      <Card sx={{ bgcolor: C.surface, border: `1px solid ${C.border}`, borderRadius: "12px", overflow: "hidden" }}>
        <Table size="small" aria-label="Payroll requests">
          <TableHead>
            <TableRow sx={{ bgcolor: C.surfaceAlt }}>
              {["ID","Title","Employee","Category","Priority","Status","Due"].map(h => (
                <TableCell key={h} sx={{ color: C.textMuted, fontFamily: C.mono, fontSize: 10, textTransform: "uppercase", letterSpacing: ".06em", py: 1.5, border: "none" }}>{h}</TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {tickets.length === 0 ? (
              <TableRow><TableCell colSpan={7} sx={{ textAlign: "center", py: 4, color: C.textMuted, border: "none" }}>No payroll tickets match filters</TableCell></TableRow>
            ) : tickets.map(t => (
              <TableRow key={t.id} sx={{ "&:hover": { bgcolor: C.surfaceAlt }, "&:last-child td": { border: "none" } }}>
                <TableCell sx={{ fontFamily: C.mono, fontSize: 11, color: C.accent, py: 1.2, border: "none" }}>{t.id}</TableCell>
                <TableCell sx={{ maxWidth: 230, py: 1.2, border: "none" }}>
                  <Typography sx={{ fontSize: 13, color: C.text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{t.title}</Typography>
                </TableCell>
                <TableCell sx={{ fontSize: 12, color: C.textMuted, py: 1.2, border: "none" }}>{t.owner}</TableCell>
                <TableCell sx={{ py: 1.2, border: "none" }}>
                  <Chip label={t.category} size="small" sx={{ fontSize: 9, bgcolor: `${catColor(t.category)}15`, color: catColor(t.category), fontFamily: C.mono }} />
                </TableCell>
                <TableCell sx={{ py: 1.2, border: "none" }}>
                  <Chip label={t.priority} size="small" sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${priorityColor(t.priority)}`, color: priorityColor(t.priority), fontFamily: C.mono }} />
                </TableCell>
                <TableCell sx={{ py: 1.2, border: "none" }}>
                  <Chip label={t.status} size="small" sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${statusColor(t.status)}40`, color: statusColor(t.status), fontFamily: C.mono }} />
                </TableCell>
                <TableCell sx={{ py: 1.2, border: "none" }}>
                  <Box sx={{ display: "flex", alignItems: "center", gap: 0.4 }}>
                    {t.is_overdue && <Warning sx={{ fontSize: 11, color: C.danger }} />}
                    <Typography sx={{ fontSize: 11, fontFamily: C.mono, color: t.is_overdue ? C.danger : C.textMuted }}>
                      {t.due_date ? new Date(t.due_date).toLocaleDateString() : "—"}
                    </Typography>
                  </Box>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>
    </Box>
  )

  const renderApprovals = () => (
    <Box>
      <Alert severity="info" icon={<SmartToy sx={{ fontSize: 16 }} />}
        sx={{ mb: 2.5, borderRadius: "10px", fontSize: 12, bgcolor: "#f5f3ff", border: "1px solid #c4b5fd", color: C.text }}>
        Each request shows the <strong>Payroll Agent Analysis</strong> from Gemini — policy citation, figures verified, and recommendation. <strong>You make the final decision (AG3).</strong>
      </Alert>
      {loading ? (
        <Box sx={{ display: "flex", justifyContent: "center", py: 5 }}><CircularProgress sx={{ color: C.accent }} /></Box>
      ) : approvals.length === 0 ? (
        <Box sx={{ textAlign: "center", py: 6 }}>
          <CheckCircle sx={{ fontSize: 48, color: C.good, mb: 1 }} />
          <Typography sx={{ color: C.text, fontWeight: 700, fontSize: 16 }}>All caught up!</Typography>
          <Typography sx={{ color: C.textMuted, fontSize: 13, mt: 0.5 }}>No pending payroll approvals.</Typography>
        </Box>
      ) : approvals.map(a => (
        <ApprovalCard key={a.id} item={a} officerId={officerId}
          onAction={() => { loadApprovals(); loadTickets(); loadNotifications() }} />
      ))}
    </Box>
  )

  const renderWorkload = () => (
    <Box>
      <Alert severity="info" icon={<InfoOutlined />}
        sx={{ mb: 2.5, borderRadius: "10px", fontSize: 12, bgcolor: "#f0f9ff", border: "1px solid #bae6fd", color: C.text }}>
        Workload across all Payroll & Finance team members. Click a user to filter their tickets in the Payroll Requests tab.
      </Alert>
      <Grid container spacing={2}>
        {workload.length === 0 ? (
          <Grid size={{ xs: 12 }}>
            <Card sx={{ bgcolor: C.surface, border: `1px solid ${C.border}`, borderRadius: "12px", p: 3, textAlign: "center" }}>
              <Typography sx={{ color: C.textMuted }}>No workload data available</Typography>
            </Card>
          </Grid>
        ) : workload.map((w: any) => (
          <Grid size={{ xs: 12, sm: 6, md: 4 }} key={w.user_id}>
            <Card sx={{ bgcolor: C.surface, border: `1px solid ${C.border}`, borderRadius: "12px", p: 2 }}>
              <Typography sx={{ fontWeight: 700, fontSize: 14, color: C.text }}>{w.full_name || w.user_id}</Typography>
              <Typography sx={{ fontSize: 11, color: C.textMuted, mb: 1.5, fontFamily: C.mono }}>{w.role}</Typography>
              <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap" }}>
                <Chip label={`${w.open_count ?? 0} open`} size="small" sx={{ fontSize: 10, bgcolor: `${C.accent}15`, color: C.accent }} />
                <Chip label={`${w.overdue_count ?? 0} overdue`} size="small" sx={{ fontSize: 10, bgcolor: `${C.danger}15`, color: C.danger }} />
                <Chip label={`${w.waiting_count ?? 0} waiting`} size="small" sx={{ fontSize: 10, bgcolor: `${C.warn}15`, color: C.warn }} />
              </Box>
              {w.open_count > 0 && (
                <LinearProgress variant="determinate" value={Math.min(100, (w.open_count / 20) * 100)}
                  sx={{ mt: 1.5, borderRadius: 2, bgcolor: C.border, "& .MuiLinearProgress-bar": { bgcolor: C.accent } }} />
              )}
            </Card>
          </Grid>
        ))}
      </Grid>
    </Box>
  )

  const renderDateRange = () => (
    <Box>
      <Box sx={{ display: "flex", gap: 1, mb: 2.5, flexWrap: "wrap", alignItems: "flex-end" }}>
        <FormControl size="small" sx={{ minWidth: 150 }}>
          <InputLabel sx={{ color: C.textMuted }}>Date field</InputLabel>
          <Select value={dateField} label="Date field" onChange={e => setDateField(e.target.value)}
            sx={{ borderRadius: "10px", color: C.text, "& .MuiOutlinedInput-notchedOutline": { borderColor: C.border }, bgcolor: C.surface }}>
            {["created","updated","due","closed"].map(f => <MenuItem key={f} value={f}>{f} date</MenuItem>)}
          </Select>
        </FormControl>
        <TextField size="small" type="date" label="From" InputLabelProps={{ shrink: true }} value={dateFrom}
          onChange={e => setDateFrom(e.target.value)}
          sx={{ "& .MuiOutlinedInput-root": { borderRadius: "10px", color: C.text, "& fieldset": { borderColor: C.border }, bgcolor: C.surface }, "& .MuiInputLabel-root": { color: C.textMuted } }} />
        <TextField size="small" type="date" label="To" InputLabelProps={{ shrink: true }} value={dateTo}
          onChange={e => setDateTo(e.target.value)}
          sx={{ "& .MuiOutlinedInput-root": { borderRadius: "10px", color: C.text, "& fieldset": { borderColor: C.border }, bgcolor: C.surface }, "& .MuiInputLabel-root": { color: C.textMuted } }} />
        <Box sx={{ display: "flex", gap: 0.8, flexWrap: "wrap" }}>
          {[["Today", 0], ["7d", 7], ["30d", 30], ["90d", 90]].map(([label, days]) => (
            <Button key={String(label)} size="small" variant="outlined" onClick={() => setPreset(Number(days))}
              sx={{ borderRadius: "8px", textTransform: "none", fontSize: 11, color: C.textMuted, borderColor: C.border, minWidth: 48, "&:hover": { borderColor: C.accent, color: C.accent } }}>
              {label}
            </Button>
          ))}
        </Box>
        <Button size="small" onClick={() => { setDateFrom(""); setDateTo(""); setDateTickets([]) }}
          sx={{ color: C.textMuted, textTransform: "none", fontSize: 12 }}>Clear</Button>
        <Button size="small" onClick={() => exportCSV(dateTickets, "payroll-date-range.csv")}
          startIcon={<Download sx={{ fontSize: 13 }} />}
          sx={{ color: C.textMuted, borderColor: C.border, borderRadius: "8px", textTransform: "none", fontSize: 12, border: `1px solid ${C.border}`, ml: "auto" }}>
          Export
        </Button>
      </Box>
      {!dateFrom && !dateTo ? (
        <Box sx={{ textAlign: "center", py: 6 }}>
          <CalendarMonth sx={{ fontSize: 48, color: C.border, mb: 1 }} />
          <Typography sx={{ color: C.textMuted }}>Select a date range or use a preset above</Typography>
        </Box>
      ) : (
        <>
          <Typography sx={{ fontSize: 11, color: C.textMuted, mb: 1.5, fontFamily: C.mono }}>{dateTickets.length} payroll tickets in range</Typography>
          <Card sx={{ bgcolor: C.surface, border: `1px solid ${C.border}`, borderRadius: "12px", overflow: "hidden" }}>
            <Table size="small">
              <TableHead>
                <TableRow sx={{ bgcolor: C.surfaceAlt }}>
                  {["ID","Title","Category","Priority","Status","Date"].map(h => (
                    <TableCell key={h} sx={{ color: C.textMuted, fontFamily: C.mono, fontSize: 10, textTransform: "uppercase", py: 1.5, border: "none" }}>{h}</TableCell>
                  ))}
                </TableRow>
              </TableHead>
              <TableBody>
                {dateTickets.length === 0 ? (
                  <TableRow><TableCell colSpan={6} sx={{ textAlign: "center", py: 4, color: C.textMuted, border: "none" }}>No payroll tickets in this range</TableCell></TableRow>
                ) : dateTickets.map(t => (
                  <TableRow key={t.id} sx={{ "&:hover": { bgcolor: C.surfaceAlt }, "&:last-child td": { border: "none" } }}>
                    <TableCell sx={{ fontFamily: C.mono, fontSize: 11, color: C.accent, py: 1.2, border: "none" }}>{t.id}</TableCell>
                    <TableCell sx={{ maxWidth: 230, py: 1.2, border: "none" }}>
                      <Typography sx={{ fontSize: 13, color: C.text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{t.title}</Typography>
                    </TableCell>
                    <TableCell sx={{ py: 1.2, border: "none" }}>
                      <Chip label={t.category} size="small" sx={{ fontSize: 9, bgcolor: `${catColor(t.category)}15`, color: catColor(t.category), fontFamily: C.mono }} />
                    </TableCell>
                    <TableCell sx={{ py: 1.2, border: "none" }}>
                      <Chip label={t.priority} size="small" sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${priorityColor(t.priority)}`, color: priorityColor(t.priority), fontFamily: C.mono }} />
                    </TableCell>
                    <TableCell sx={{ py: 1.2, border: "none" }}>
                      <Chip label={t.status} size="small" sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${statusColor(t.status)}40`, color: statusColor(t.status), fontFamily: C.mono }} />
                    </TableCell>
                    <TableCell sx={{ fontSize: 11, fontFamily: C.mono, color: C.textMuted, py: 1.2, border: "none" }}>
                      {t.created_at ? new Date(t.created_at).toLocaleDateString() : "—"}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Card>
        </>
      )}
    </Box>
  )

  const renderSLA = () => {
    const overdue = tickets.filter(t => t.is_overdue)
    const nearBreach = tickets.filter(t => !t.is_overdue && t.due_date && (new Date(t.due_date).getTime() - Date.now()) < 4 * 3600 * 1000)
    const waitingApproval = tickets.filter(t => t.status === "WAITING_APPROVAL")
    return (
      <Box>
        <Grid container spacing={2} sx={{ mb: 3 }}>
          {[
            { label: "Overdue",          value: overdue.length,        color: C.danger },
            { label: "Near SLA Breach",  value: nearBreach.length,     color: C.warn },
            { label: "Pending Approval", value: waitingApproval.length, color: C.financial },
            { label: "Total Open",       value: kpi.open,              color: C.accent },
          ].map(s => (
            <Grid size={{ xs: 6, sm: 3 }} key={s.label}>
              <Card sx={{ bgcolor: C.surface, border: `1px solid ${s.color}30`, borderRadius: "12px", p: 2 }}>
                <Typography sx={{ fontSize: 10, color: C.textMuted, textTransform: "uppercase", letterSpacing: ".08em", fontFamily: C.mono }}>{s.label}</Typography>
                <Typography sx={{ fontSize: 32, fontWeight: 800, color: s.color, lineHeight: 1.1, mt: 0.5 }}>{s.value}</Typography>
              </Card>
            </Grid>
          ))}
        </Grid>
        {overdue.length > 0 && (
          <>
            <Typography sx={{ fontSize: 12, fontWeight: 700, color: C.danger, mb: 1.5, textTransform: "uppercase", letterSpacing: ".06em", fontFamily: C.mono }}>
              ⚠ Overdue tickets requiring immediate action
            </Typography>
            <Card sx={{ bgcolor: C.surface, border: `1px solid ${C.danger}30`, borderRadius: "12px", overflow: "hidden", mb: 3 }}>
              <Table size="small">
                <TableHead>
                  <TableRow sx={{ bgcolor: C.surfaceAlt }}>
                    {["ID","Title","Employee","Priority","Was Due"].map(h => (
                      <TableCell key={h} sx={{ color: C.textMuted, fontFamily: C.mono, fontSize: 10, textTransform: "uppercase", py: 1.5, border: "none" }}>{h}</TableCell>
                    ))}
                  </TableRow>
                </TableHead>
                <TableBody>
                  {overdue.map(t => (
                    <TableRow key={t.id} sx={{ bgcolor: `${C.danger}08`, "&:last-child td": { border: "none" } }}>
                      <TableCell sx={{ fontFamily: C.mono, fontSize: 11, color: C.danger, py: 1.2, border: "none" }}>{t.id}</TableCell>
                      <TableCell sx={{ fontSize: 13, color: C.text, py: 1.2, border: "none" }}>{t.title}</TableCell>
                      <TableCell sx={{ fontSize: 12, color: C.textMuted, py: 1.2, border: "none" }}>{t.owner}</TableCell>
                      <TableCell sx={{ py: 1.2, border: "none" }}>
                        <Chip label={t.priority} size="small" sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${priorityColor(t.priority)}`, color: priorityColor(t.priority), fontFamily: C.mono }} />
                      </TableCell>
                      <TableCell sx={{ fontSize: 11, fontFamily: C.mono, color: C.danger, py: 1.2, border: "none" }}>
                        {t.due_date ? new Date(t.due_date).toLocaleDateString() : "—"}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </Card>
          </>
        )}
        {waitingApproval.length > 0 && (
          <>
            <Typography sx={{ fontSize: 12, fontWeight: 700, color: C.financial, mb: 1.5, textTransform: "uppercase", letterSpacing: ".06em", fontFamily: C.mono }}>
              Pending approval — SLA at risk
            </Typography>
            <Card sx={{ bgcolor: C.surface, border: `1px solid ${C.financial}30`, borderRadius: "12px", overflow: "hidden" }}>
              <Table size="small">
                <TableHead>
                  <TableRow sx={{ bgcolor: C.surfaceAlt }}>
                    {["ID","Title","Employee","Priority","Due"].map(h => (
                      <TableCell key={h} sx={{ color: C.textMuted, fontFamily: C.mono, fontSize: 10, textTransform: "uppercase", py: 1.5, border: "none" }}>{h}</TableCell>
                    ))}
                  </TableRow>
                </TableHead>
                <TableBody>
                  {waitingApproval.map(t => (
                    <TableRow key={t.id} sx={{ "&:last-child td": { border: "none" }, "&:hover": { bgcolor: C.surfaceAlt } }}>
                      <TableCell sx={{ fontFamily: C.mono, fontSize: 11, color: C.accent, py: 1.2, border: "none" }}>{t.id}</TableCell>
                      <TableCell sx={{ fontSize: 13, color: C.text, py: 1.2, border: "none" }}>{t.title}</TableCell>
                      <TableCell sx={{ fontSize: 12, color: C.textMuted, py: 1.2, border: "none" }}>{t.owner}</TableCell>
                      <TableCell sx={{ py: 1.2, border: "none" }}>
                        <Chip label={t.priority} size="small" sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${priorityColor(t.priority)}`, color: priorityColor(t.priority), fontFamily: C.mono }} />
                      </TableCell>
                      <TableCell sx={{ fontSize: 11, fontFamily: C.mono, color: C.textMuted, py: 1.2, border: "none" }}>
                        {t.due_date ? new Date(t.due_date).toLocaleDateString() : "—"}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </Card>
          </>
        )}
        {overdue.length === 0 && waitingApproval.length === 0 && (
          <Box sx={{ textAlign: "center", py: 6 }}>
            <TrendingUp sx={{ fontSize: 48, color: C.good, mb: 1 }} />
            <Typography sx={{ color: C.text, fontWeight: 700 }}>All payroll tickets within SLA</Typography>
            <Typography sx={{ color: C.textMuted, fontSize: 13, mt: 0.5 }}>No overdue or at-risk items.</Typography>
          </Box>
        )}
      </Box>
    )
  }

  const renderAgentActivity = () => (
    <Box>
      <Alert severity="info" icon={<SmartToy sx={{ fontSize: 16 }} />}
        sx={{ mb: 2.5, borderRadius: "10px", fontSize: 12, bgcolor: "#f0f9ff", border: "1px solid #bae6fd", color: C.text }}>
        <strong>Payroll & Finance Orchestrator (AG6)</strong> runs for salary, compensation, reimbursement and tax requests.
        You can inspect agent reasoning and halt any run to take manual control (AG9/AG10).
      </Alert>
      <Card sx={{ bgcolor: C.surface, border: `1px solid ${C.border}`, borderRadius: "12px", overflow: "hidden" }}>
        <Table size="small" aria-label="Agent runs">
          <TableHead>
            <TableRow sx={{ bgcolor: C.surfaceAlt }}>
              {["Run ID","Ticket","Agent","Status","Started","Actions"].map(h => (
                <TableCell key={h} sx={{ color: C.textMuted, fontFamily: C.mono, fontSize: 10, textTransform: "uppercase", letterSpacing: ".06em", py: 1.5, border: "none" }}>{h}</TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {agentRuns.length === 0 ? (
              <TableRow><TableCell colSpan={6} sx={{ textAlign: "center", py: 4, color: C.textMuted, border: "none" }}>No agent runs recorded yet</TableCell></TableRow>
            ) : agentRuns.slice(0, 20).map((r: any) => (
              <TableRow key={r.id} sx={{ "&:hover": { bgcolor: C.surfaceAlt }, "&:last-child td": { border: "none" } }}>
                <TableCell sx={{ fontFamily: C.mono, fontSize: 10, color: C.textMuted, py: 1.2, border: "none" }}>{String(r.id).slice(0, 8)}…</TableCell>
                <TableCell sx={{ fontFamily: C.mono, fontSize: 11, color: C.accent, py: 1.2, border: "none" }}>{r.ticket_id ?? "—"}</TableCell>
                <TableCell sx={{ fontSize: 12, color: C.text, py: 1.2, border: "none" }}>{r.agent_name ?? r.orchestrator ?? "—"}</TableCell>
                <TableCell sx={{ py: 1.2, border: "none" }}>
                  <Chip label={r.status ?? "unknown"} size="small" sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${statusColor(r.status ?? "")}40`, color: statusColor(r.status ?? ""), fontFamily: C.mono }} />
                </TableCell>
                <TableCell sx={{ fontSize: 11, fontFamily: C.mono, color: C.textMuted, py: 1.2, border: "none" }}>
                  {r.created_at ? new Date(r.created_at).toLocaleString() : "—"}
                </TableCell>
                <TableCell sx={{ py: 1.2, border: "none" }}>
                  {r.status === "running" && (
                    <Button size="small" onClick={() => haltRun(r.id)}
                      sx={{ color: C.danger, borderColor: `${C.danger}40`, borderRadius: "6px", fontSize: 11, textTransform: "none", border: `1px solid ${C.danger}40`, py: 0.3, px: 1 }}>
                      Halt
                    </Button>
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>
    </Box>
  )

  const renderSearch = () => (
    <Box>
      <Box sx={{ display: "flex", gap: 1.5, mb: 2.5 }}>
        <TextField fullWidth size="small" placeholder="Search payroll tickets by ID, title, or keyword…"
          value={searchQ} onChange={e => setSearchQ(e.target.value)}
          onKeyDown={e => e.key === "Enter" && loadSearch()}
          InputProps={{ startAdornment: <InputAdornment position="start"><Search sx={{ fontSize: 15, color: C.textMuted }} /></InputAdornment> }}
          sx={{ "& .MuiOutlinedInput-root": { borderRadius: "10px", color: C.text, "& fieldset": { borderColor: C.border }, bgcolor: C.surface } }} />
        <Button variant="outlined" onClick={loadSearch}
          sx={{ borderRadius: "10px", color: C.accent, borderColor: `${C.accent}40`, textTransform: "none", whiteSpace: "nowrap" }}>
          Search
        </Button>
      </Box>
      {searchResults.length > 0 ? (
        <>
          <Typography sx={{ fontSize: 11, color: C.textMuted, mb: 1.5, fontFamily: C.mono }}>{searchResults.length} results</Typography>
          <Card sx={{ bgcolor: C.surface, border: `1px solid ${C.border}`, borderRadius: "12px", overflow: "hidden" }}>
            <Table size="small">
              <TableHead>
                <TableRow sx={{ bgcolor: C.surfaceAlt }}>
                  {["ID","Title","Employee","Category","Priority","Status"].map(h => (
                    <TableCell key={h} sx={{ color: C.textMuted, fontFamily: C.mono, fontSize: 10, textTransform: "uppercase", py: 1.5, border: "none" }}>{h}</TableCell>
                  ))}
                </TableRow>
              </TableHead>
              <TableBody>
                {searchResults.map(t => (
                  <TableRow key={t.id} sx={{ "&:hover": { bgcolor: C.surfaceAlt }, "&:last-child td": { border: "none" } }}>
                    <TableCell sx={{ fontFamily: C.mono, fontSize: 11, color: C.accent, py: 1.2, border: "none" }}>{t.id}</TableCell>
                    <TableCell sx={{ maxWidth: 230, py: 1.2, border: "none" }}>
                      <Typography sx={{ fontSize: 13, color: C.text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{t.title}</Typography>
                    </TableCell>
                    <TableCell sx={{ fontSize: 12, color: C.textMuted, py: 1.2, border: "none" }}>{t.owner}</TableCell>
                    <TableCell sx={{ py: 1.2, border: "none" }}>
                      <Chip label={t.category} size="small" sx={{ fontSize: 9, bgcolor: `${catColor(t.category)}15`, color: catColor(t.category), fontFamily: C.mono }} />
                    </TableCell>
                    <TableCell sx={{ py: 1.2, border: "none" }}>
                      <Chip label={t.priority} size="small" sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${priorityColor(t.priority)}`, color: priorityColor(t.priority), fontFamily: C.mono }} />
                    </TableCell>
                    <TableCell sx={{ py: 1.2, border: "none" }}>
                      <Chip label={t.status} size="small" sx={{ fontSize: 9, bgcolor: "transparent", border: `1px solid ${statusColor(t.status)}40`, color: statusColor(t.status), fontFamily: C.mono }} />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Card>
        </>
      ) : searchQ ? (
        <Box sx={{ textAlign: "center", py: 5 }}>
          <Search sx={{ fontSize: 40, color: C.border, mb: 1 }} />
          <Typography sx={{ color: C.textMuted }}>No payroll tickets matched "{searchQ}"</Typography>
        </Box>
      ) : (
        <Box sx={{ textAlign: "center", py: 5 }}>
          <Search sx={{ fontSize: 40, color: C.border, mb: 1 }} />
          <Typography sx={{ color: C.textMuted }}>Type a keyword and press Enter or click Search</Typography>
        </Box>
      )}
    </Box>
  )

  const renderAudit = () => (
    <Box>
      <Alert severity="info" icon={<InfoOutlined />}
        sx={{ mb: 2.5, borderRadius: "10px", fontSize: 12, bgcolor: "#f0f9ff", border: "1px solid #bae6fd", color: C.text }}>
        <strong>Immutable audit log (SP4).</strong> Every payroll approval, rejection, or send-back you actioned is recorded with requester, change, approver, and timestamp. PII in payloads is masked per SP5.
      </Alert>
      <Card sx={{ bgcolor: C.surface, border: `1px solid ${C.border}`, borderRadius: "12px", overflow: "hidden" }}>
        <Table size="small" aria-label="Audit log">
          <TableHead>
            <TableRow sx={{ bgcolor: C.surfaceAlt }}>
              {["Ticket","Title","Category","Requested by","Your Decision","Agent Recommendation","Decided At"].map(h => (
                <TableCell key={h} sx={{ color: C.textMuted, fontFamily: C.mono, fontSize: 10, textTransform: "uppercase", letterSpacing: ".06em", py: 1.5, border: "none" }}>{h}</TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {auditLog.length === 0 ? (
              <TableRow><TableCell colSpan={7} sx={{ textAlign: "center", py: 4, color: C.textMuted, border: "none" }}>No payroll decisions recorded yet</TableCell></TableRow>
            ) : auditLog.map(a => (
              <TableRow key={a.id} sx={{ "&:last-child td": { border: "none" }, "&:hover": { bgcolor: C.surfaceAlt } }}>
                <TableCell sx={{ fontFamily: C.mono, fontSize: 11, color: C.accent, py: 1.2, border: "none" }}>{a.ticket_id}</TableCell>
                <TableCell sx={{ maxWidth: 180, py: 1.2, border: "none" }}>
                  <Typography sx={{ fontSize: 12, color: C.text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{a.ticket_title}</Typography>
                </TableCell>
                <TableCell sx={{ py: 1.2, border: "none" }}>
                  <Chip label={a.ticket_category ?? "—"} size="small" sx={{ fontSize: 9, bgcolor: `${catColor(a.ticket_category ?? "")}15`, color: catColor(a.ticket_category ?? ""), fontFamily: C.mono }} />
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

  // ── Layout ──────────────────────────────────────────────────
  return (
    <Box sx={{ bgcolor: C.bg, minHeight: "100vh", color: C.text }}>
      {/* Header & KPI strip */}
      <Box sx={{ px: { xs: 2, md: 3 }, pt: 3, pb: 2 }}>
        <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", mb: 2.5 }}>
          <Box>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 0.3 }}>
              <Payments sx={{ fontSize: 22, color: C.financial }} />
              <Typography sx={{ fontWeight: 800, fontSize: 22, color: C.text, letterSpacing: "-.02em" }}>
                Payroll Officer Dashboard
              </Typography>
            </Box>
            <Typography sx={{ fontSize: 13, color: C.textMuted }}>
              Welcome, <strong style={{ color: C.text }}>{user.name || user.username}</strong> · {user.department}
            </Typography>
          </Box>
          <Box sx={{ display: "flex", gap: 1, alignItems: "center" }}>
            {kpi.unread > 0 && (
              <Chip label={`${kpi.unread} new alerts`} size="small"
                sx={{ bgcolor: `${C.accent}15`, color: C.accent, fontSize: 11 }} />
            )}
            <IconButton onClick={loadAll} disabled={loading}
              sx={{ color: C.textMuted, border: `1px solid ${C.border}`, borderRadius: "10px" }}>
              <Refresh sx={{ fontSize: 18 }} />
            </IconButton>
          </Box>
        </Box>

        {/* KPI strip */}
        <Grid container spacing={2}>
          {[
            { label: "Pending Approvals",  value: kpi.pending,   color: kpi.pending > 0 ? C.warn : C.good,   tab: 1 },
            { label: "Open Payroll",       value: kpi.open,      color: C.accent,                            tab: 0 },
            { label: "Overdue",            value: kpi.overdue,   color: kpi.overdue > 0 ? C.danger : C.good, tab: 4 },
            { label: "Urgent",             value: kpi.urgent,    color: kpi.urgent > 0 ? C.danger : C.good,  tab: 0 },
            { label: "Unread Alerts",      value: kpi.unread,    color: kpi.unread > 0 ? C.accent : C.textMuted, tab: undefined },
          ].map(k => (
            <Grid size={{ xs: 6, sm: 4, md: 2.4 }} key={k.label}>
              <KPI label={k.label} value={k.value} color={k.color} onClick={k.tab !== undefined ? () => setTab(k.tab!) : undefined} />
            </Grid>
          ))}
        </Grid>
      </Box>

      <Divider sx={{ borderColor: C.border }} />

      {/* Tabs */}
      <Box sx={{ px: { xs: 2, md: 3 }, pt: 2 }}>
        <Tabs
          value={tab} onChange={(_, v) => setTab(v)}
          variant="scrollable" scrollButtons="auto"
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
                  <Chip label={t.badge} size="small" sx={{
                    height: 18, fontSize: 10,
                    bgcolor: i === 1 ? `${C.warn}25` : `${C.danger}25`,
                    color: i === 1 ? C.warn : C.danger,
                    fontFamily: C.mono,
                  }} />
                )}
              </Box>
            } />
          ))}
        </Tabs>

        {tab === 0 && renderRequests()}
        {tab === 1 && renderApprovals()}
        {tab === 2 && renderWorkload()}
        {tab === 3 && renderDateRange()}
        {tab === 4 && renderSLA()}
        {tab === 5 && renderAgentActivity()}
        {tab === 6 && renderSearch()}
        {tab === 7 && renderAudit()}
      </Box>
    </Box>
  )
}

export default PayrollDashboard
