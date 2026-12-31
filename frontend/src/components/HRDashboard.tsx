/**
 * HRDashboard — complete HR Officer / Payroll Officer portal.
 *
 * Layout:
 *   Overview strip (always visible) → 7 independent-filter tabs
 *
 * Tabs:
 *   0 Employee   1 Workload   2 Projects & Tasks
 *   3 Date Range  4 Status & SLA  5 Agent Activity  6 Search
 *
 * Design: solid WCAG-AA colors, production-grade layout.
 */
import React, { useState, useEffect, useCallback, useMemo, useRef } from "react"
import {
  Box, Typography, Tabs, Tab, TextField, MenuItem, Select, FormControl,
  InputLabel, Button, Chip, Avatar, IconButton, Card, CardContent,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  CircularProgress, Alert, Tooltip, LinearProgress, Stack,
  Dialog, DialogTitle, DialogContent, DialogActions, Divider, Paper,
  Collapse, Badge, Switch, FormControlLabel, Grid,
} from "@mui/material"
import {
  Search, FilterList, Refresh, PauseCircle, PersonAdd, Flag,
  TrendingUp, Warning, CheckCircle, AccessTime, Person, SmartToy,
  Assignment, ExpandMore, ExpandLess, Circle, Add, Edit,
  TaskAlt, SwapHoriz, Stop, PlayArrow, OpenInNew, InfoOutlined,
  People, ReportProblemOutlined, CalendarMonth, BarChart,
  ViewKanban, FormatListBulleted, Download, Save, Close,
  Gavel, Verified, ArrowUpward, Notifications, Lock, AccountTree,
  Cancel, Replay, ArrowForward, ErrorOutlineOutlined,
  AutoAwesome, Psychology, Bolt, CheckBox, CheckBoxOutlineBlank,
  HourglassEmpty, GroupWork, Timeline,
} from "@mui/icons-material"

const API = import.meta.env.VITE_API_URL || "http://localhost:8000"

// ── Design system (solid colors — WCAG AA throughout) ─────────────────────
const C = {
  bg:            "#f4f6f8",
  surface:       "#ffffff",
  surfaceAlt:    "#f8fafc",
  surfaceHover:  "#f1f5f9",
  border:        "#e2e8f0",
  borderStrong:  "#cbd5e1",
  text:          "#0f172a",   // slate-900
  textSub:       "#334155",   // slate-700
  textMuted:     "#64748b",   // slate-500
  textDisabled:  "#94a3b8",   // slate-400
  accent:        "#4f46e5",   // indigo-600
  accentHover:   "#4338ca",
  accentLight:   "#eef2ff",
  accentBorder:  "#c7d2fe",
  success:       "#16a34a",   // green-600
  successLight:  "#dcfce7",
  successBorder: "#86efac",
  warning:       "#d97706",   // amber-600
  warningLight:  "#fef3c7",
  warningBorder: "#fde68a",
  danger:        "#dc2626",   // red-600
  dangerLight:   "#fee2e2",
  dangerBorder:  "#fca5a5",
  purple:        "#7c3aed",   // violet-600
  purpleLight:   "#ede9fe",
  purpleBorder:  "#c4b5fd",
  info:          "#0284c7",   // sky-600
  infoLight:     "#e0f2fe",
  infoBorder:    "#7dd3fc",
  amber:         "#b45309",   // amber-700
  amberLight:    "#fffbeb",
  amberBorder:   "#fde68a",
  teal:          "#0d9488",
  tealLight:     "#ccfbf1",
  gemini:        "#1a73e8",   // Google brand blue for Gemini
  geminiLight:   "#e8f0fe",
  geminiDark:    "#0d47a1",
}

// ── Status / Priority meta ────────────────────────────────────────────────
const STATUS: Record<string, { color: string; bg: string; border: string; label: string }> = {
  NEW:              { color: C.textSub,    bg: C.surfaceAlt,    border: C.border,         label: "New" },
  TRIAGED:          { color: C.accent,     bg: C.accentLight,   border: C.accentBorder,   label: "Triaged" },
  IN_PROGRESS:      { color: C.warning,    bg: C.warningLight,  border: C.warningBorder,  label: "In Progress" },
  WAITING_APPROVAL: { color: "#b45309",    bg: C.amberLight,    border: C.amberBorder,    label: "Pending Approval" },
  RESOLVED:         { color: C.success,    bg: C.successLight,  border: C.successBorder,  label: "Resolved" },
  CLOSED:           { color: C.textMuted,  bg: "#f8fafc",       border: C.border,         label: "Closed" },
  HUMAN_TAKEOVER:   { color: C.danger,     bg: C.dangerLight,   border: C.dangerBorder,   label: "Human Review" },
  ESCALATED:        { color: "#b91c1c",    bg: "#fee2e2",       border: "#fca5a5",        label: "Escalated" },
  REOPENED:         { color: C.purple,     bg: C.purpleLight,   border: C.purpleBorder,   label: "Reopened" },
}
const PRIORITY: Record<string, { color: string; label: string }> = {
  low:    { color: C.textMuted,  label: "Low" },
  medium: { color: C.accent,     label: "Medium" },
  high:   { color: C.warning,    label: "High" },
  urgent: { color: C.danger,     label: "Urgent" },
}

// ── Shared micro-components ───────────────────────────────────────────────
function StatusChip({ status }: { status: string }) {
  const m = STATUS[status] || STATUS.NEW
  return (
    <Chip label={m.label} size="small" sx={{
      bgcolor: m.bg, color: m.color, border: `1px solid ${m.border}`,
      fontWeight: 700, fontSize: 10, borderRadius: "6px", height: 20, px: 0.3,
    }} />
  )
}

function PriorityDot({ priority }: { priority: string }) {
  const m = PRIORITY[priority?.toLowerCase()] || PRIORITY.medium
  return (
    <Box sx={{ display: "flex", alignItems: "center", gap: 0.5 }}>
      <Box sx={{ width: 6, height: 6, borderRadius: "50%", bgcolor: m.color, flexShrink: 0 }} />
      <Typography sx={{ fontSize: 11, color: m.color, fontWeight: 600, textTransform: "capitalize" }}>
        {priority}
      </Typography>
    </Box>
  )
}

function SLABadge({ dueDate }: { dueDate: string | null }) {
  if (!dueDate) return null
  const due = new Date(dueDate)
  const diff = Math.floor((due.getTime() - Date.now()) / 3600000)
  if (diff < 0)
    return <Chip label="Overdue" size="small" sx={{ bgcolor: C.dangerLight, color: C.danger, fontWeight: 700, fontSize: 10, height: 18, border: `1px solid ${C.dangerBorder}` }} />
  if (diff < 4)
    return <Chip label={`${diff}h left`} size="small" sx={{ bgcolor: C.amberLight, color: C.amber, fontWeight: 700, fontSize: 10, height: 18, border: `1px solid ${C.amberBorder}` }} />
  return null
}

function ago(dt: string) {
  const diff = Date.now() - new Date(dt).getTime()
  const m = Math.floor(diff / 60000)
  if (m < 1) return "just now"
  if (m < 60) return `${m}m ago`
  const h = Math.floor(m / 60)
  if (h < 24) return `${h}h ago`
  return `${Math.floor(h / 24)}d ago`
}

// ── Stat card ─────────────────────────────────────────────────────────────
function KPICard({ label, value, sub, color, bg, border, icon, onClick }: {
  label: string; value: number | string; sub?: string
  color: string; bg: string; border: string; icon: React.ReactNode; onClick?: () => void
}) {
  return (
    <Card variant="outlined" onClick={onClick} sx={{
      borderRadius: "12px", bgcolor: bg, borderColor: border, cursor: onClick ? "pointer" : "default",
      transition: "box-shadow .15s", "&:hover": onClick ? { boxShadow: `0 4px 16px ${color}22` } : {},
    }}>
      <CardContent sx={{ p: "16px 20px !important" }}>
        <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
          <Box>
            <Typography sx={{ fontSize: 11, fontWeight: 700, color, textTransform: "uppercase", letterSpacing: "0.07em", mb: 0.5 }}>
              {label}
            </Typography>
            <Typography sx={{ fontSize: 32, fontWeight: 800, color, lineHeight: 1.1 }}>
              {value}
            </Typography>
            {sub && <Typography sx={{ fontSize: 11, color, opacity: 0.75, mt: 0.5 }}>{sub}</Typography>}
          </Box>
          <Box sx={{ color, opacity: 0.5, mt: 0.5 }}>{icon}</Box>
        </Box>
      </CardContent>
    </Card>
  )
}

// ── Props ─────────────────────────────────────────────────────────────────
interface Props {
  user: { id: string; name: string; role: string }
  defaultTab?: number
}

// ══════════════════════════════════════════════════════════════════════════
export default function HRDashboard({ user, defaultTab = 0 }: Props) {
  const [tab, setTab] = useState(defaultTab)

  // Sync when sidebar nav changes the defaultTab prop (key remount also covers this)
  useEffect(() => { setTab(defaultTab) }, [defaultTab])

  // ── Per-tab independent filter states ────────────────────────────────
  const [f0, setF0] = useState({ owner: "", dept: "", manager: "", country: "", status: "", search: "" })
  const [f1, setF1] = useState({ assignee: "", team: "", unassigned: false, status: "" })
  const [f2, setF2] = useState({ view: "list" as "list" | "board", projectId: "", taskStatus: "", taskOwner: "" })
  const [f3, setF3] = useState({ preset: "30d", from: "", to: "", field: "created" })
  const [f4, setF4] = useState({ category: "", priority: "", status: "", onlyOverdue: false })
  const [f5, setF5] = useState({ agentName: "", runStatus: "", ticketId: "", mode: "" })
  const [f6, setF6] = useState({ q: "", sort: "date", category: "", status: "" })

  // ── Shared data ───────────────────────────────────────────────────────
  const [tickets,          setTickets]          = useState<any[]>([])
  const [workload,         setWorkload]         = useState<any[]>([])
  const [projects,         setProjects]         = useState<any[]>([])
  const [runs,             setRuns]             = useState<any[]>([])
  const [hrUsers,          setHRUsers]          = useState<any[]>([])
  const [pendingApprovals, setPendingApprovals] = useState<any[]>([])
  const [overview,         setOverview]         = useState<any>(null)
  const [geminiStatus,     setGeminiStatus]     = useState<any>(null)
  const [aiDecisions,      setAiDecisions]      = useState<any>(null)
  const [loading,          setLoading]          = useState(false)
  const [error,            setError]            = useState("")

  // ── Modal state ───────────────────────────────────────────────────────
  const [detailTicket,  setDetailTicket]  = useState<any>(null)
  const [showReassign,  setShowReassign]  = useState(false)
  const [showTakeover,  setShowTakeover]  = useState(false)
  const [showProject,   setShowProject]   = useState(false)
  const [showVerify,    setShowVerify]    = useState(false)
  const [haltRunId,     setHaltRunId]     = useState("")
  const [actionLoading, setActionLoading] = useState("")
  const [msg,           setMsg]           = useState("")

  // ── Fetchers ──────────────────────────────────────────────────────────
  const loadTickets = useCallback(async (params: Record<string, string> = {}) => {
    setLoading(true); setError("")
    try {
      const qs = new URLSearchParams({ user_role: "hr", user_id: user.id, ...params }).toString()
      const r = await fetch(`${API}/tickets/?${qs}`)
      if (!r.ok) throw new Error(await r.text())
      setTickets(await r.json())
    } catch (e: any) { setError(e.message) }
    finally { setLoading(false) }
  }, [user.id])

  const loadPendingApprovals = useCallback(async () => {
    try {
      const r = await fetch(`${API}/approvals/?approver_id=${user.id}&status=PENDING`)
      if (r.ok) setPendingApprovals(await r.json())
    } catch {}
  }, [user.id])

  const loadWorkload  = useCallback(async () => {
    try { const r = await fetch(`${API}/tickets/workload`); if (r.ok) setWorkload(await r.json()) } catch {}
  }, [])

  const loadProjects  = useCallback(async () => {
    try { const r = await fetch(`${API}/projects/`); if (r.ok) setProjects(await r.json()) } catch {}
  }, [])

  const loadRuns      = useCallback(async (params: Record<string, string> = {}) => {
    try {
      const qs = new URLSearchParams(params).toString()
      const r  = await fetch(`${API}/agents/runs/?${qs}`)
      if (r.ok) {
        const data = await r.json()
        setRuns(Array.isArray(data) ? data : data.runs || [])
      }
    } catch {}
  }, [])

  const loadHRUsers   = useCallback(async () => {
    try { const r = await fetch(`${API}/auth/users`); if (r.ok) setHRUsers(await r.json()) } catch {}
  }, [])

  const loadOverview  = useCallback(async () => {
    try {
      const r = await fetch(`${API}/tickets/hr-overview`)
      if (r.ok) setOverview(await r.json())
    } catch {}
  }, [])

  const loadGeminiStatus = useCallback(async () => {
    try {
      const r = await fetch(`${API}/agents/gemini-status`)
      if (r.ok) setGeminiStatus(await r.json())
    } catch {}
  }, [])

  const loadAiDecisions = useCallback(async () => {
    try {
      const r = await fetch(`${API}/agents/decisions/summary?days=7`)
      if (r.ok) setAiDecisions(await r.json())
    } catch {}
  }, [])

  // ── Mount: load always-needed data ───────────────────────────────────
  useEffect(() => {
    loadHRUsers()
    loadWorkload()
    loadPendingApprovals()
    loadOverview()
    loadGeminiStatus()
    loadAiDecisions()
  }, [loadHRUsers, loadWorkload, loadPendingApprovals, loadOverview, loadGeminiStatus, loadAiDecisions])

  // ── Tab switch: load tab-specific data ───────────────────────────────
  useEffect(() => {
    if (tab === 0) loadTickets({ ...(f0.owner && { owner_id: f0.owner }), ...(f0.status && { status: f0.status }), ...(f0.search && { search_q: f0.search }), ...(f0.dept && { department: f0.dept }) })
    if (tab === 1) { loadTickets({ ...(f1.assignee && { assigned_to_hr: f1.assignee }), ...(f1.status && { status: f1.status }) }); loadWorkload() }
    if (tab === 2) loadProjects()
    if (tab === 3) loadTickets(buildDateParams())
    if (tab === 4) { loadTickets(buildSLAParams()); loadPendingApprovals() }
    if (tab === 5) { loadRuns({ ...(f5.agentName && { agent: f5.agentName }), ...(f5.runStatus && { status: f5.runStatus }) }); loadGeminiStatus(); loadAiDecisions() }
    if (tab === 6 && f6.q) loadTickets({ search_q: f6.q })
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab])

  function buildDateParams() {
    const now = new Date()
    let from = f3.from, to = f3.to
    if (!from || !to) {
      to = now.toISOString().slice(0, 10)
      const ago = new Date()
      if (f3.preset === "today")   ago.setHours(0, 0, 0, 0)
      else if (f3.preset === "7d")    ago.setDate(now.getDate() - 7)
      else if (f3.preset === "30d")   ago.setDate(now.getDate() - 30)
      else if (f3.preset === "month") { ago.setDate(1); ago.setHours(0, 0, 0, 0) }
      from = ago.toISOString().slice(0, 10)
    }
    return {
      date_from: from, date_to: to,
      ...(f3.field && f3.field !== "created" && { date_field: f3.field }),
    }
  }

  function buildSLAParams() {
    return {
      ...(f4.category    && { category: f4.category }),
      ...(f4.priority    && { priority: f4.priority }),
      ...(f4.status      && { status:   f4.status }),
      ...(f4.onlyOverdue && { overdue:  "true" }),
    }
  }

  // ── SLA stats computed from tickets ───────────────────────────────────
  const slaStats = useMemo(() => {
    const now = new Date()
    return {
      overdue:        tickets.filter(t => t.due_date && new Date(t.due_date) < now && !["RESOLVED","CLOSED"].includes(t.status)).length,
      nearBreach:     tickets.filter(t => { if (!t.due_date) return false; const h = (new Date(t.due_date).getTime() - now.getTime())/3600000; return h >= 0 && h < 4 }).length,
      pendingApproval: tickets.filter(t => t.status === "WAITING_APPROVAL").length,
      humanTakeover:  tickets.filter(t => t.status === "HUMAN_TAKEOVER").length,
    }
  }, [tickets])

  // ── Actions ───────────────────────────────────────────────────────────
  async function doAction(url: string, method = "POST") {
    const r = await fetch(url, { method })
    if (!r.ok) throw new Error(await r.text())
    return r.json()
  }

  async function reassignTicket(ticketId: string, toUser: string) {
    setActionLoading(ticketId)
    try {
      await doAction(`${API}/tickets/${ticketId}/reassign?to_user=${toUser}&from_user=${user.id}`)
      setMsg("Ticket reassigned"); setShowReassign(false)
      await loadTickets()
    } catch (e: any) { setMsg(`Error: ${e.message}`) }
    finally { setActionLoading("") }
  }

  async function takeoverTicket(ticketId: string, note: string) {
    setActionLoading(ticketId)
    try {
      await doAction(`${API}/tickets/${ticketId}/takeover?hr_user_id=${user.id}&note=${encodeURIComponent(note)}`)
      setMsg("Automation halted — ticket assigned to you"); setShowTakeover(false)
      setDetailTicket(null); await loadTickets()
    } catch (e: any) { setMsg(`Error: ${e.message}`) }
    finally { setActionLoading("") }
  }

  async function escalateTicket(ticketId: string) {
    setActionLoading(ticketId)
    try {
      await doAction(`${API}/tickets/${ticketId}/escalate?reason=Escalated+by+HR`)
      setMsg("Ticket escalated"); await loadTickets()
    } catch (e: any) { setMsg(`Error: ${e.message}`) }
    finally { setActionLoading("") }
  }

  async function haltRun(runId: string) {
    setActionLoading(runId)
    try {
      await doAction(`${API}/agents/runs/${runId}/halt?hr_user_id=${user.id}`)
      setMsg("Agent run halted"); setHaltRunId(""); await loadRuns()
    } catch (e: any) { setMsg(`Error: ${e.message}`) }
    finally { setActionLoading("") }
  }

  async function approveTicket(approvalId: string | number, comment = "Approved") {
    setActionLoading(String(approvalId))
    try {
      await doAction(`${API}/approvals/${approvalId}/action?action=APPROVE&approver_id=${user.id}&comment=${encodeURIComponent(comment)}`)
      setMsg("✓ Approved — agent pipeline resuming")
      await Promise.all([loadTickets(), loadPendingApprovals(), loadOverview()])
    } catch (e: any) { setMsg(`Error: ${e.message}`) }
    finally { setActionLoading("") }
  }

  async function rejectApproval(approvalId: string | number, comment = "Rejected by HR") {
    setActionLoading(String(approvalId))
    try {
      await doAction(`${API}/approvals/${approvalId}/action?action=REJECT&approver_id=${user.id}&comment=${encodeURIComponent(comment)}`)
      setMsg("Rejected"); await Promise.all([loadTickets(), loadPendingApprovals(), loadOverview()])
    } catch (e: any) { setMsg(`Error: ${e.message}`) }
    finally { setActionLoading("") }
  }

  // ── Export CSV ────────────────────────────────────────────────────────
  function exportCSV(data: any[], filename: string) {
    if (!data.length) return
    const keys = ["id", "title", "owner", "status", "priority", "category", "created_at", "assigned_to", "due_date"]
    const rows = [keys.join(","), ...data.map(t => keys.map(k => `"${(t[k] || "").toString().replace(/"/g, '""')}"`).join(","))]
    const a = Object.assign(document.createElement("a"), {
      href: URL.createObjectURL(new Blob([rows.join("\n")], { type: "text/csv" })),
      download: filename,
    })
    a.click(); URL.revokeObjectURL(a.href)
  }

  // ── Overview strip ────────────────────────────────────────────────────
  function OverviewStrip() {
    const isPayroll = user.role === "payroll"
    const ov = overview || {}
    return (
      <Box sx={{ mb: 3 }}>
        {/* Title row */}
        <Box sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", mb: 2 }}>
          <Box>
            <Typography sx={{ fontWeight: 800, fontSize: 22, color: C.text, letterSpacing: "-.02em" }}>
              {isPayroll ? "Payroll Dashboard" : "HR Dashboard"}
            </Typography>
            <Typography sx={{ fontSize: 13, color: C.textMuted, mt: 0.2 }}>
              Logged in as <strong style={{ color: C.textSub }}>{user.name || user.id}</strong> · {new Date().toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric" })}
            </Typography>
          </Box>
          <Box sx={{ display: "flex", gap: 1.5, alignItems: "center" }}>
            {geminiStatus && (
              <Chip
                icon={<SmartToy sx={{ fontSize: 13 }} />}
                label={geminiStatus.configured ? `Gemini Active · ${geminiStatus.model}` : "Rule-based Mode"}
                size="small"
                sx={{
                  height: 24, fontSize: 11, fontWeight: 700,
                  bgcolor: geminiStatus.configured ? C.geminiLight : C.surfaceAlt,
                  color: geminiStatus.configured ? C.gemini : C.textMuted,
                  border: `1px solid ${geminiStatus.configured ? "#a8c7fa" : C.border}`,
                  "& .MuiChip-icon": { color: geminiStatus.configured ? C.gemini : C.textMuted },
                }}
              />
            )}
            {pendingApprovals.length > 0 && (
              <Chip
                icon={<Gavel sx={{ fontSize: 13 }} />}
                label={`${pendingApprovals.length} Pending Approval${pendingApprovals.length > 1 ? "s" : ""}`}
                size="small"
                onClick={() => setTab(4)}
                sx={{
                  height: 24, fontSize: 11, fontWeight: 700, cursor: "pointer",
                  bgcolor: C.amberLight, color: C.amber, border: `1px solid ${C.amberBorder}`,
                  "& .MuiChip-icon": { color: C.amber },
                  "&:hover": { bgcolor: "#fde68a" },
                }}
              />
            )}
            <IconButton size="small" onClick={() => { loadOverview(); loadPendingApprovals(); loadWorkload() }}
              sx={{ color: C.textMuted, "&:hover": { color: C.accent, bgcolor: C.accentLight } }}>
              <Refresh sx={{ fontSize: 18 }} />
            </IconButton>
          </Box>
        </Box>

        {/* KPI cards */}
        <Grid container spacing={2} sx={{ mb: 2 }}>
          <Grid size={{ xs: 6, sm: 3 }}>
            <KPICard label="Open Tickets" value={ov.total_open ?? "—"} sub="active cases"
              color={C.accent} bg={C.accentLight} border={C.accentBorder}
              icon={<Assignment sx={{ fontSize: 28 }} />} onClick={() => { setTab(0); loadTickets() }} />
          </Grid>
          <Grid size={{ xs: 6, sm: 3 }}>
            <KPICard label="Overdue" value={ov.overdue ?? "—"} sub="past SLA target"
              color={C.danger} bg={C.dangerLight} border={C.dangerBorder}
              icon={<AccessTime sx={{ fontSize: 28 }} />} onClick={() => { setTab(4); setF4(p => ({ ...p, onlyOverdue: true })) }} />
          </Grid>
          <Grid size={{ xs: 6, sm: 3 }}>
            <KPICard label="Pending Approval" value={ov.pending_approvals_total ?? pendingApprovals.length}
              sub="awaiting decision"
              color={C.amber} bg={C.amberLight} border={C.amberBorder}
              icon={<Gavel sx={{ fontSize: 28 }} />} onClick={() => setTab(4)} />
          </Grid>
          <Grid size={{ xs: 6, sm: 3 }}>
            <KPICard label="Resolved Today" value={ov.resolved_today ?? "—"} sub="in last 24h"
              color={C.success} bg={C.successLight} border={C.successBorder}
              icon={<TaskAlt sx={{ fontSize: 28 }} />} />
          </Grid>
        </Grid>

        {/* AI decisions summary */}
        {aiDecisions && aiDecisions.total_decisions > 0 && (
          <Paper variant="outlined" sx={{
            px: 2.5, py: 1.5, borderRadius: "10px",
            bgcolor: geminiStatus?.configured ? C.geminiLight : C.surfaceAlt,
            borderColor: geminiStatus?.configured ? "#a8c7fa" : C.border,
            display: "flex", alignItems: "center", gap: 3, flexWrap: "wrap",
          }}>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
              <SmartToy sx={{ fontSize: 18, color: geminiStatus?.configured ? C.gemini : C.textMuted }} />
              <Typography sx={{ fontSize: 12, fontWeight: 700, color: geminiStatus?.configured ? C.geminiDark : C.textSub }}>
                AI Decisions (last 7 days)
              </Typography>
            </Box>
            {[
              { label: "Auto-approved", value: aiDecisions.auto_approved, color: C.success, icon: <TaskAlt sx={{ fontSize: 13 }} /> },
              { label: "Escalated", value: aiDecisions.escalated, color: C.warning, icon: <ArrowUpward sx={{ fontSize: 13 }} /> },
              { label: "Gemini used", value: aiDecisions.gemini_used, color: C.gemini, icon: <Psychology sx={{ fontSize: 13 }} /> },
              { label: "Rule-based", value: aiDecisions.rule_based, color: C.textMuted, icon: <Bolt sx={{ fontSize: 13 }} /> },
            ].map(d => (
              <Box key={d.label} sx={{ display: "flex", alignItems: "center", gap: 0.6 }}>
                <Box sx={{ color: d.color }}>{d.icon}</Box>
                <Typography sx={{ fontSize: 12, fontWeight: 700, color: d.color }}>{d.value}</Typography>
                <Typography sx={{ fontSize: 11, color: C.textMuted }}>{d.label}</Typography>
              </Box>
            ))}
          </Paper>
        )}

        {/* Conflict-of-interest + Gemini setup info */}
        {msg && (
          <Alert severity={msg.startsWith("Error") ? "error" : "success"} onClose={() => setMsg("")}
            sx={{ mt: 1.5, borderRadius: "10px", fontSize: 12 }}>
            {msg}
          </Alert>
        )}
        {error && <Alert severity="error" onClose={() => setError("")} sx={{ mt: 1.5, borderRadius: "10px", fontSize: 12 }}>{error}</Alert>}
      </Box>
    )
  }

  // ── FilterBar ─────────────────────────────────────────────────────────
  function FilterBar({ children, count, onClear, onExport, onApply }: {
    children: React.ReactNode; count: number;
    onClear: () => void; onExport?: () => void; onApply?: () => void
  }) {
    return (
      <Paper variant="outlined" sx={{ p: 2, mb: 2.5, borderRadius: "10px", bgcolor: C.surfaceAlt, borderColor: C.border }}>
        <Box sx={{ display: "flex", gap: 1.5, flexWrap: "wrap", alignItems: "flex-end" }}>
          {children}
          <Box sx={{ ml: "auto", display: "flex", gap: 1, alignItems: "center", flexShrink: 0 }}>
            <Typography sx={{ fontSize: 11, color: C.textMuted, fontWeight: 500, whiteSpace: "nowrap" }}>
              {loading ? "Loading…" : `${count} result${count !== 1 ? "s" : ""}`}
            </Typography>
            <Button size="small" onClick={onClear}
              sx={{ fontSize: 11, color: C.textMuted, textTransform: "none", minWidth: 0, px: 1 }}>
              Clear
            </Button>
            {onExport && (
              <Button size="small" startIcon={<Download sx={{ fontSize: 13 }} />} onClick={onExport}
                sx={{ fontSize: 11, color: C.textMuted, textTransform: "none", border: `1px solid ${C.border}`, borderRadius: "6px", px: 1 }}>
                CSV
              </Button>
            )}
            {onApply && (
              <Button size="small" variant="contained" onClick={onApply}
                sx={{ bgcolor: C.accent, "&:hover": { bgcolor: C.accentHover }, fontSize: 11, textTransform: "none", borderRadius: "6px" }}>
                Apply
              </Button>
            )}
            <Tooltip title="Refresh">
              <IconButton size="small" onClick={() => setTab(t => t)} sx={{ color: C.textMuted }}>
                <Refresh sx={{ fontSize: 16 }} />
              </IconButton>
            </Tooltip>
          </Box>
        </Box>
      </Paper>
    )
  }

  // ── Ticket table ──────────────────────────────────────────────────────
  function TicketRow({ t, showOwner = true }: { t: any; showOwner?: boolean }) {
    const isConflict = t.owner === user.id
    const busy = actionLoading === t.id
    return (
      <TableRow hover sx={{ cursor: "pointer", "&:hover td": { bgcolor: C.surfaceHover } }}
        onClick={() => setDetailTicket(t)}>
        <TableCell sx={{ py: 1 }}>
          <Box sx={{ display: "flex", alignItems: "center", gap: 0.5 }}>
            <Typography sx={{ fontSize: 11, color: C.accent, fontWeight: 700, fontFamily: "monospace", whiteSpace: "nowrap" }}>
              {t.id}
            </Typography>
            {isConflict && (
              <Tooltip title="Conflict of interest — you own this ticket (AR1)">
                <Warning sx={{ fontSize: 12, color: C.warning }} />
              </Tooltip>
            )}
          </Box>
        </TableCell>
        <TableCell sx={{ py: 1, maxWidth: 260 }}>
          <Typography sx={{ fontSize: 12, fontWeight: 600, color: C.text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
            {t.title}
          </Typography>
        </TableCell>
        {showOwner && <TableCell sx={{ fontSize: 11, color: C.textSub, py: 1 }}>{t.owner}</TableCell>}
        <TableCell sx={{ py: 1 }}><StatusChip status={t.status} /></TableCell>
        <TableCell sx={{ py: 1 }}><PriorityDot priority={t.priority} /></TableCell>
        <TableCell sx={{ fontSize: 11, color: C.textMuted, py: 1, textTransform: "capitalize" }}>{t.category}</TableCell>
        <TableCell sx={{ py: 1 }}><SLABadge dueDate={t.due_date} /></TableCell>
        <TableCell sx={{ fontSize: 10, color: C.textMuted, py: 1, whiteSpace: "nowrap" }}>
          {t.created_at ? ago(t.created_at) : "—"}
        </TableCell>
        <TableCell sx={{ fontSize: 11, color: t.assigned_to ? C.textSub : C.textDisabled, py: 1 }}>
          {t.assigned_to || "Unassigned"}
        </TableCell>
        <TableCell sx={{ py: 1 }}>
          <Box sx={{ display: "flex", gap: 0.3 }}>
            <Tooltip title="Reassign">
              <IconButton size="small" disabled={busy} onClick={e => { e.stopPropagation(); setDetailTicket(t); setShowReassign(true) }}>
                <SwapHoriz sx={{ fontSize: 14, color: C.textMuted }} />
              </IconButton>
            </Tooltip>
            <Tooltip title="Escalate">
              <IconButton size="small" disabled={busy} onClick={e => { e.stopPropagation(); escalateTicket(t.id) }}>
                <Flag sx={{ fontSize: 14, color: C.warning }} />
              </IconButton>
            </Tooltip>
            <Tooltip title="Take over (halt automation)">
              <IconButton size="small" disabled={busy} onClick={e => { e.stopPropagation(); setDetailTicket(t); setShowTakeover(true) }}>
                <Lock sx={{ fontSize: 14, color: C.danger }} />
              </IconButton>
            </Tooltip>
          </Box>
        </TableCell>
      </TableRow>
    )
  }

  function TicketTable({ data, showOwner = true }: { data: any[]; showOwner?: boolean }) {
    if (!data.length)
      return (
        <Box sx={{ py: 6, textAlign: "center" }}>
          <Assignment sx={{ fontSize: 36, color: C.border, mb: 1 }} />
          <Typography sx={{ fontSize: 13, color: C.textMuted }}>No tickets match the current filters.</Typography>
        </Box>
      )
    const cols = ["ID", "Title", showOwner && "Owner", "Status", "Priority", "Category", "SLA", "Created", "Assigned", "Actions"].filter(Boolean)
    return (
      <TableContainer component={Paper} variant="outlined" sx={{ borderRadius: "10px", borderColor: C.border }}>
        <Table size="small">
          <TableHead>
            <TableRow sx={{ bgcolor: C.surfaceAlt }}>
              {cols.map(h => (
                <TableCell key={String(h)} sx={{ fontSize: 10, fontWeight: 700, color: C.textMuted, textTransform: "uppercase", letterSpacing: "0.07em", py: 1.2, borderBottom: `1px solid ${C.border}` }}>
                  {h}
                </TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {data.map(t => <TicketRow key={t.id} t={t} showOwner={showOwner} />)}
          </TableBody>
        </Table>
      </TableContainer>
    )
  }

  // ── Tab 0: Employee View ──────────────────────────────────────────────
  function Tab0() {
    const apply = () => loadTickets({
      ...(f0.owner   && { owner_id:   f0.owner }),
      ...(f0.status  && { status:     f0.status }),
      ...(f0.search  && { search_q:   f0.search }),
      ...(f0.dept    && { department: f0.dept }),
      ...(f0.manager && { manager_id: f0.manager }),
    })
    return (
      <Box>
        <FilterBar count={tickets.length}
          onClear={() => { setF0({ owner: "", dept: "", manager: "", country: "", status: "", search: "" }); loadTickets() }}
          onExport={() => exportCSV(tickets, "employee-tickets.csv")}
          onApply={apply}>
          <TextField size="small" label="Employee ID / Name" value={f0.owner}
            onChange={e => setF0(p => ({ ...p, owner: e.target.value }))}
            onKeyDown={e => e.key === "Enter" && apply()}
            sx={{ minWidth: 180 }} inputProps={{ "aria-label": "Employee ID filter" }} />
          <TextField size="small" label="Department" value={f0.dept}
            onChange={e => setF0(p => ({ ...p, dept: e.target.value }))}
            sx={{ minWidth: 140 }} inputProps={{ "aria-label": "Department filter" }} />
          <FormControl size="small" sx={{ minWidth: 160 }}>
            <InputLabel>Manager</InputLabel>
            <Select label="Manager" value={f0.manager} onChange={e => setF0(p => ({ ...p, manager: e.target.value }))}>
              <MenuItem value="">All managers</MenuItem>
              {hrUsers.filter(u => u.role === "manager").map(u => (
                <MenuItem key={u.username} value={u.username}>{u.full_name || u.username}</MenuItem>
              ))}
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 160 }}>
            <InputLabel>Status</InputLabel>
            <Select label="Status" value={f0.status} onChange={e => setF0(p => ({ ...p, status: e.target.value }))}>
              <MenuItem value="">All statuses</MenuItem>
              {Object.keys(STATUS).map(s => <MenuItem key={s} value={s}>{STATUS[s].label}</MenuItem>)}
            </Select>
          </FormControl>
          <TextField size="small" label="Search…" value={f0.search}
            onChange={e => setF0(p => ({ ...p, search: e.target.value }))}
            onKeyDown={e => e.key === "Enter" && apply()}
            InputProps={{ startAdornment: <Search sx={{ fontSize: 15, mr: 0.5, color: C.textMuted }} /> }}
            sx={{ minWidth: 180 }} inputProps={{ "aria-label": "Keyword search" }} />
        </FilterBar>
        {loading ? <Box sx={{ py: 4, textAlign: "center" }}><CircularProgress size={28} sx={{ color: C.accent }} /></Box>
          : <TicketTable data={tickets} />}
      </Box>
    )
  }

  // ── Tab 1: Workload / Assigned ────────────────────────────────────────
  function Tab1() {
    const [selectedUser, setSelectedUser] = useState(f1.assignee)
    const apply = () => loadTickets({
      ...(selectedUser     && { assigned_to_hr: selectedUser }),
      ...(f1.unassigned    && { assigned_to_hr: "NONE" }),
      ...(f1.status        && { status: f1.status }),
      ...(f1.team          && { team: f1.team }),
    })

    return (
      <Box>
        <Typography sx={{ fontSize: 14, fontWeight: 700, color: C.text, mb: 2 }}>
          Team Workload — click a card to filter tickets
        </Typography>

        {/* Workload cards grid */}
        <Grid container spacing={2} sx={{ mb: 3 }}>
          {workload.length === 0 && (
            <Grid size={{ xs: 12 }}>
              <Box sx={{ py: 3, textAlign: "center", color: C.textMuted, fontSize: 13 }}>Loading workload data…</Box>
            </Grid>
          )}
          {workload.map(u => {
            const isSelected = selectedUser === u.user_id
            return (
              <Grid size={{ xs: 12, sm: 6, md: 4, lg: 3 }} key={u.user_id}>
                <Card variant="outlined" onClick={() => { setSelectedUser(u.user_id); setF1(p => ({ ...p, assignee: u.user_id })) }}
                  sx={{
                    borderRadius: "12px", cursor: "pointer",
                    transition: "all .15s",
                    borderColor: isSelected ? C.accent : C.border,
                    bgcolor: isSelected ? C.accentLight : C.surface,
                    "&:hover": { borderColor: C.accent, boxShadow: `0 4px 12px ${C.accent}18` },
                  }}>
                  <CardContent sx={{ p: "14px 16px !important" }}>
                    <Box sx={{ display: "flex", alignItems: "center", gap: 1.5, mb: 1.5 }}>
                      <Avatar sx={{ width: 32, height: 32, bgcolor: isSelected ? C.accent : "#94a3b8", fontSize: 13 }}>
                        {(u.full_name || u.user_id)?.[0]?.toUpperCase() || "?"}
                      </Avatar>
                      <Box sx={{ flex: 1, minWidth: 0 }}>
                        <Typography sx={{ fontSize: 12, fontWeight: 700, color: C.text, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                          {u.full_name || u.user_id}
                        </Typography>
                        <Typography sx={{ fontSize: 10, color: C.textMuted, textTransform: "capitalize" }}>
                          {u.role} · {u.department || "HR"}
                        </Typography>
                      </Box>
                      {isSelected && <CheckCircle sx={{ fontSize: 16, color: C.accent, flexShrink: 0 }} />}
                    </Box>
                    <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 1 }}>
                      {[
                        { label: "Open",    val: u.open,              color: C.accent },
                        { label: "Overdue", val: u.overdue,           color: C.danger },
                        { label: "Waiting", val: u.waiting_approval,  color: C.amber },
                      ].map(d => (
                        <Box key={d.label} sx={{ textAlign: "center", p: 0.5, borderRadius: "8px", bgcolor: `${d.color}10` }}>
                          <Typography sx={{ fontSize: 18, fontWeight: 800, color: d.color, lineHeight: 1 }}>{d.val}</Typography>
                          <Typography sx={{ fontSize: 9, color: C.textMuted, mt: 0.2 }}>{d.label}</Typography>
                        </Box>
                      ))}
                    </Box>
                  </CardContent>
                </Card>
              </Grid>
            )
          })}
        </Grid>

        <Divider sx={{ mb: 2 }} />

        <FilterBar count={tickets.length}
          onClear={() => { setSelectedUser(""); setF1({ assignee: "", team: "", unassigned: false, status: "" }); loadTickets() }}
          onExport={() => exportCSV(tickets, "workload.csv")}
          onApply={apply}>
          <FormControl size="small" sx={{ minWidth: 190 }}>
            <InputLabel>Assigned To</InputLabel>
            <Select label="Assigned To" value={selectedUser} onChange={e => { setSelectedUser(e.target.value); setF1(p => ({ ...p, assignee: e.target.value })) }}>
              <MenuItem value="">All HR Staff</MenuItem>
              {hrUsers.map(u => <MenuItem key={u.username} value={u.username}>{u.full_name || u.username}</MenuItem>)}
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 150 }}>
            <InputLabel>Team</InputLabel>
            <Select label="Team" value={f1.team} onChange={e => setF1(p => ({ ...p, team: e.target.value }))}>
              <MenuItem value="">All Teams</MenuItem>
              <MenuItem value="hr">HR Operations</MenuItem>
              <MenuItem value="payroll">Payroll & Finance</MenuItem>
              <MenuItem value="it">IT / Access</MenuItem>
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 160 }}>
            <InputLabel>Status</InputLabel>
            <Select label="Status" value={f1.status} onChange={e => setF1(p => ({ ...p, status: e.target.value }))}>
              <MenuItem value="">All</MenuItem>
              {Object.keys(STATUS).map(s => <MenuItem key={s} value={s}>{STATUS[s].label}</MenuItem>)}
            </Select>
          </FormControl>
          <FormControlLabel
            control={<Switch size="small" checked={f1.unassigned} onChange={e => setF1(p => ({ ...p, unassigned: e.target.checked }))} />}
            label={<Typography sx={{ fontSize: 12, color: C.textSub }}>Unassigned only</Typography>} />
        </FilterBar>
        {loading ? <Box sx={{ py: 3, textAlign: "center" }}><CircularProgress size={24} sx={{ color: C.accent }} /></Box> : <TicketTable data={tickets} />}
      </Box>
    )
  }

  // ── Tab 2: Projects & Tasks ───────────────────────────────────────────
  function Tab2() {
    const [expandedProj, setExpandedProj] = useState<Record<string, boolean>>({})

    function progress(proj: any) {
      const tasks = proj.tasks || []
      if (!tasks.length) return 0
      return Math.round((tasks.filter((t: any) => t.status === "done").length / tasks.length) * 100)
    }

    const allTasks = projects.flatMap((p: any) =>
      (p.tasks || [])
        .filter((t: any) => !f2.taskStatus || t.status === f2.taskStatus)
        .filter((t: any) => !f2.taskOwner || (t.assigned_to || "").toLowerCase().includes(f2.taskOwner.toLowerCase()))
        .map((t: any) => ({ ...t, project_name: p.name, project_id: p.id }))
    )

    function BoardView() {
      const cols = [
        { key: "todo",        label: "To Do",       color: C.textMuted  },
        { key: "in_progress", label: "In Progress", color: C.accent      },
        { key: "done",        label: "Done",        color: C.success     },
        { key: "blocked",     label: "Blocked",     color: C.danger      },
      ]
      const boardTasks = projects.flatMap((p: any) => (p.tasks || []).map((t: any) => ({ ...t, project: p.name })))
      return (
        <Box sx={{ display: "flex", gap: 2, overflowX: "auto", pb: 2, minHeight: 300 }}>
          {cols.map(col => {
            const colTasks = boardTasks.filter(t => t.status === col.key)
            return (
              <Box key={col.key} sx={{ minWidth: 240, flex: "0 0 240px" }}>
                <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 1.5, px: 0.5 }}>
                  <Box sx={{ width: 10, height: 10, borderRadius: "50%", bgcolor: col.color }} />
                  <Typography sx={{ fontSize: 11, fontWeight: 700, color: col.color, textTransform: "uppercase", letterSpacing: "0.08em" }}>
                    {col.label}
                  </Typography>
                  <Chip label={colTasks.length} size="small" sx={{ height: 18, minWidth: 20, fontSize: 10, bgcolor: `${col.color}18`, color: col.color }} />
                </Box>
                <Stack spacing={1}>
                  {colTasks.map((t: any) => (
                    <Paper key={t.id} variant="outlined" sx={{ p: 1.5, borderRadius: "10px", bgcolor: C.surface, borderColor: C.border, "&:hover": { borderColor: col.color } }}>
                      <Typography sx={{ fontSize: 12, fontWeight: 600, color: C.text, mb: 0.5 }}>{t.title}</Typography>
                      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                        <Typography sx={{ fontSize: 10, color: C.textMuted }}>{t.project_name || t.project}</Typography>
                        <Chip label={t.priority || "medium"} size="small"
                          sx={{ height: 15, fontSize: 9, color: PRIORITY[t.priority]?.color || PRIORITY.medium.color, bgcolor: "transparent" }} />
                      </Box>
                      {t.assigned_to && (
                        <Box sx={{ display: "flex", alignItems: "center", gap: 0.5, mt: 0.5 }}>
                          <Person sx={{ fontSize: 11, color: C.textMuted }} />
                          <Typography sx={{ fontSize: 10, color: C.textSub }}>{t.assigned_to}</Typography>
                        </Box>
                      )}
                      {t.blocked_by && (
                        <Chip label={`Blocked: ${t.blocked_by}`} size="small" icon={<Warning sx={{ fontSize: 9 }} />}
                          sx={{ height: 15, fontSize: 9, mt: 0.5, color: C.danger, bgcolor: C.dangerLight }} />
                      )}
                    </Paper>
                  ))}
                  {colTasks.length === 0 && (
                    <Box sx={{ py: 2, textAlign: "center", border: `1px dashed ${C.border}`, borderRadius: "8px" }}>
                      <Typography sx={{ fontSize: 11, color: C.textDisabled }}>Empty</Typography>
                    </Box>
                  )}
                </Stack>
              </Box>
            )
          })}
        </Box>
      )
    }

    return (
      <Box>
        {/* Toolbar */}
        <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 2.5, flexWrap: "wrap", gap: 1 }}>
          <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap", alignItems: "center" }}>
            {[{ key: "list", icon: <FormatListBulleted sx={{ fontSize: 15 }} />, label: "List" },
              { key: "board", icon: <ViewKanban sx={{ fontSize: 15 }} />, label: "Board" }].map(v => (
              <Button key={v.key} size="small" variant={f2.view === v.key ? "contained" : "outlined"}
                startIcon={v.icon} onClick={() => setF2(p => ({ ...p, view: v.key as "list" | "board" }))}
                sx={{ textTransform: "none", fontSize: 11, minWidth: 0,
                  ...(f2.view === v.key ? { bgcolor: C.accent } : { borderColor: C.border, color: C.textSub }) }}>
                {v.label}
              </Button>
            ))}
            <Divider orientation="vertical" flexItem />
            <FormControl size="small" sx={{ minWidth: 130 }}>
              <InputLabel>Task status</InputLabel>
              <Select label="Task status" value={f2.taskStatus} onChange={e => setF2(p => ({ ...p, taskStatus: e.target.value }))}>
                <MenuItem value="">All</MenuItem>
                {["todo","in_progress","done","blocked"].map(s => (
                  <MenuItem key={s} value={s} sx={{ textTransform: "capitalize" }}>{s.replace("_", " ")}</MenuItem>
                ))}
              </Select>
            </FormControl>
            <TextField size="small" label="Owner" value={f2.taskOwner}
              onChange={e => setF2(p => ({ ...p, taskOwner: e.target.value }))}
              sx={{ width: 130 }} inputProps={{ "aria-label": "Task owner filter" }} />
            {(f2.taskStatus || f2.taskOwner) && (
              <Button size="small" onClick={() => setF2(p => ({ ...p, taskStatus: "", taskOwner: "" }))}
                sx={{ fontSize: 11, color: C.textMuted, textTransform: "none" }}>
                Clear
              </Button>
            )}
          </Box>
          <Button variant="contained" size="small" startIcon={<Add sx={{ fontSize: 15 }} />}
            onClick={() => setShowProject(true)}
            sx={{ bgcolor: C.success, "&:hover": { bgcolor: "#15803d" }, textTransform: "none", fontSize: 12 }}>
            New Project
          </Button>
        </Box>

        {f2.view === "board" ? <BoardView /> : (
          projects.length === 0
            ? (
              <Box sx={{ py: 6, textAlign: "center" }}>
                <AccountTree sx={{ fontSize: 40, color: C.border, mb: 1 }} />
                <Typography sx={{ fontSize: 13, color: C.textMuted, mb: 2 }}>No projects yet.</Typography>
                <Button variant="contained" size="small" startIcon={<Add />} onClick={() => setShowProject(true)}
                  sx={{ bgcolor: C.accent, textTransform: "none" }}>Create First Project</Button>
              </Box>
            ) : (
              <Stack spacing={2}>
                {projects.map((proj: any) => (
                  <Paper key={proj.id} variant="outlined" sx={{ borderRadius: "12px", overflow: "hidden", borderColor: C.border }}>
                    {/* Project header */}
                    <Box sx={{ p: 2, display: "flex", alignItems: "center", gap: 1.5, bgcolor: C.surfaceAlt, cursor: "pointer", "&:hover": { bgcolor: C.surfaceHover } }}
                      onClick={() => setExpandedProj(p => ({ ...p, [proj.id]: !p[proj.id] }))}>
                      {expandedProj[proj.id] ? <ExpandLess sx={{ fontSize: 18, color: C.textMuted }} /> : <ExpandMore sx={{ fontSize: 18, color: C.textMuted }} />}
                      <Box sx={{ flex: 1, minWidth: 0 }}>
                        <Typography sx={{ fontSize: 14, fontWeight: 700, color: C.text }}>{proj.name}</Typography>
                        {proj.description && <Typography sx={{ fontSize: 11, color: C.textMuted, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{proj.description}</Typography>}
                      </Box>
                      <Box sx={{ display: "flex", alignItems: "center", gap: 2, flexShrink: 0 }}>
                        <Box sx={{ width: 120 }}>
                          <Box sx={{ display: "flex", justifyContent: "space-between", mb: 0.3 }}>
                            <Typography sx={{ fontSize: 10, color: C.textMuted }}>Progress</Typography>
                            <Typography sx={{ fontSize: 10, fontWeight: 700, color: progress(proj) === 100 ? C.success : C.accent }}>
                              {progress(proj)}%
                            </Typography>
                          </Box>
                          <LinearProgress variant="determinate" value={progress(proj)}
                            sx={{ height: 5, borderRadius: 3, bgcolor: C.border,
                              "& .MuiLinearProgress-bar": { bgcolor: progress(proj) === 100 ? C.success : C.accent, borderRadius: 3 } }} />
                        </Box>
                        <Chip label={`${(proj.tasks || []).length} tasks`} size="small"
                          sx={{ height: 20, fontSize: 10, bgcolor: C.accentLight, color: C.accent, border: `1px solid ${C.accentBorder}` }} />
                        {(proj.overdue_count || 0) > 0 && (
                          <Chip label={`${proj.overdue_count} overdue`} size="small"
                            sx={{ height: 20, fontSize: 10, bgcolor: C.dangerLight, color: C.danger, border: `1px solid ${C.dangerBorder}` }} />
                        )}
                      </Box>
                    </Box>
                    <Collapse in={expandedProj[proj.id]}>
                      <Box sx={{ p: 2 }}>
                        {/* Milestones */}
                        {(proj.milestones || []).length > 0 && (
                          <Box sx={{ mb: 2 }}>
                            <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.textMuted, textTransform: "uppercase", letterSpacing: "0.07em", mb: 1 }}>Milestones</Typography>
                            <Stack spacing={0.5}>
                              {proj.milestones.map((ms: any) => (
                                <Box key={ms.id} sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                                  {ms.status === "done"
                                    ? <TaskAlt sx={{ fontSize: 14, color: C.success }} />
                                    : <HourglassEmpty sx={{ fontSize: 14, color: C.accent }} />}
                                  <Typography sx={{ fontSize: 12, color: C.text }}>{ms.name}</Typography>
                                  <Chip label={ms.status} size="small" sx={{ height: 16, fontSize: 9 }} />
                                  {ms.due_date && <Typography sx={{ fontSize: 11, color: C.textMuted }}>{ms.due_date}</Typography>}
                                </Box>
                              ))}
                            </Stack>
                          </Box>
                        )}
                        {/* Tasks table */}
                        <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.textMuted, textTransform: "uppercase", letterSpacing: "0.07em", mb: 1 }}>Tasks</Typography>
                        {(proj.tasks || []).length === 0
                          ? <Typography sx={{ fontSize: 12, color: C.textMuted }}>No tasks yet.</Typography>
                          : (
                            <TableContainer component={Paper} variant="outlined" sx={{ borderRadius: "8px", borderColor: C.border }}>
                              <Table size="small">
                                <TableHead sx={{ bgcolor: C.surfaceAlt }}>
                                  <TableRow>
                                    {["Task", "Owner", "Priority", "Status", "Due", "Blockers"].map(h => (
                                      <TableCell key={h} sx={{ fontSize: 10, fontWeight: 700, color: C.textMuted, textTransform: "uppercase", letterSpacing: "0.07em" }}>{h}</TableCell>
                                    ))}
                                  </TableRow>
                                </TableHead>
                                <TableBody>
                                  {(proj.tasks || []).filter((t: any) => !f2.taskStatus || t.status === f2.taskStatus).map((task: any) => (
                                    <TableRow key={task.id} hover>
                                      <TableCell sx={{ fontSize: 12, color: C.text, fontWeight: 500 }}>{task.title}</TableCell>
                                      <TableCell sx={{ fontSize: 11, color: C.textSub }}>{task.assigned_to || "—"}</TableCell>
                                      <TableCell><PriorityDot priority={task.priority || "medium"} /></TableCell>
                                      <TableCell>
                                        <Chip label={(task.status || "todo").replace("_", " ")} size="small" sx={{ height: 18, fontSize: 10, textTransform: "capitalize" }} />
                                      </TableCell>
                                      <TableCell sx={{ fontSize: 11, color: C.textMuted }}>{task.due_date || "—"}</TableCell>
                                      <TableCell>
                                        {task.blocked_by
                                          ? <Chip label={`Blocked by ${task.blocked_by}`} size="small" icon={<Warning sx={{ fontSize: 10 }} />}
                                              sx={{ height: 18, fontSize: 9, color: C.danger, bgcolor: C.dangerLight }}/>
                                          : <Typography sx={{ fontSize: 11, color: C.textDisabled }}>—</Typography>}
                                      </TableCell>
                                    </TableRow>
                                  ))}
                                </TableBody>
                              </Table>
                            </TableContainer>
                          )}
                      </Box>
                    </Collapse>
                  </Paper>
                ))}
              </Stack>
            )
        )}
      </Box>
    )
  }

  // ── Tab 3: Date Range ─────────────────────────────────────────────────
  function Tab3() {
    const presets = [
      { key: "today",  label: "Today" },
      { key: "7d",     label: "Last 7 days" },
      { key: "30d",    label: "Last 30 days" },
      { key: "month",  label: "This month" },
      { key: "custom", label: "Custom range" },
    ]
    const apply = () => loadTickets(buildDateParams())
    return (
      <Box>
        <FilterBar count={tickets.length}
          onClear={() => { setF3({ preset: "30d", from: "", to: "", field: "created" }); loadTickets(buildDateParams()) }}
          onExport={() => exportCSV(tickets, "date-range.csv")}
          onApply={apply}>
          <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap", alignItems: "center" }}>
            <Typography sx={{ fontSize: 11, color: C.textMuted, fontWeight: 600, mr: 0.5 }}>Preset:</Typography>
            {presets.map(p => (
              <Button key={p.key} size="small"
                variant={f3.preset === p.key ? "contained" : "outlined"}
                onClick={() => setF3(prev => ({ ...prev, preset: p.key }))}
                sx={{ textTransform: "none", fontSize: 11,
                  ...(f3.preset === p.key ? { bgcolor: C.accent } : { borderColor: C.border, color: C.textSub }) }}>
                {p.label}
              </Button>
            ))}
          </Box>
          {f3.preset === "custom" && (
            <Box sx={{ display: "flex", gap: 1, alignItems: "center" }}>
              <TextField size="small" label="From" type="date" value={f3.from}
                onChange={e => setF3(p => ({ ...p, from: e.target.value }))}
                InputLabelProps={{ shrink: true }} sx={{ width: 155 }} />
              <Typography sx={{ color: C.textMuted }}>–</Typography>
              <TextField size="small" label="To" type="date" value={f3.to}
                onChange={e => setF3(p => ({ ...p, to: e.target.value }))}
                InputLabelProps={{ shrink: true }} sx={{ width: 155 }} />
            </Box>
          )}
          <FormControl size="small" sx={{ minWidth: 160 }}>
            <InputLabel>Date field</InputLabel>
            <Select label="Date field" value={f3.field} onChange={e => setF3(p => ({ ...p, field: e.target.value }))}>
              <MenuItem value="created">Created date</MenuItem>
              <MenuItem value="updated">Last updated</MenuItem>
              <MenuItem value="due">Due date</MenuItem>
              <MenuItem value="closed">Closed date</MenuItem>
            </Select>
          </FormControl>
        </FilterBar>
        {loading ? <Box sx={{ py: 3, textAlign: "center" }}><CircularProgress size={24} sx={{ color: C.accent }} /></Box> : <TicketTable data={tickets} />}
      </Box>
    )
  }

  // ── Tab 4: Status & SLA ───────────────────────────────────────────────
  function Tab4() {
    const [approvalComments, setApprovalComments] = useState<Record<string | number, string>>({})
    const [expandedApproval, setExpandedApproval] = useState<Record<string | number, boolean>>({})
    const apply = () => { loadTickets(buildSLAParams()); loadPendingApprovals() }

    return (
      <Box>
        {/* KPI row */}
        <Grid container spacing={2} sx={{ mb: 3 }}>
          <Grid size={{ xs: 6, sm: 3 }}>
            <KPICard label="Overdue" value={slaStats.overdue} sub="past SLA"
              color={C.danger} bg={C.dangerLight} border={C.dangerBorder}
              icon={<AccessTime sx={{ fontSize: 28 }} />} />
          </Grid>
          <Grid size={{ xs: 6, sm: 3 }}>
            <KPICard label="Near Breach" value={slaStats.nearBreach} sub="< 4h remaining"
              color={C.amber} bg={C.amberLight} border={C.amberBorder}
              icon={<Warning sx={{ fontSize: 28 }} />} />
          </Grid>
          <Grid size={{ xs: 6, sm: 3 }}>
            <KPICard label="Pending Approval" value={pendingApprovals.length || slaStats.pendingApproval}
              sub="awaiting decision" color={C.info} bg={C.infoLight} border={C.infoBorder}
              icon={<Gavel sx={{ fontSize: 28 }} />} />
          </Grid>
          <Grid size={{ xs: 6, sm: 3 }}>
            <KPICard label="Human Review" value={slaStats.humanTakeover} sub="agent halted"
              color={C.purple} bg={C.purpleLight} border={C.purpleBorder}
              icon={<Person sx={{ fontSize: 28 }} />} />
          </Grid>
        </Grid>

        {/* Approval Queue */}
        {pendingApprovals.length > 0 && (
          <Box sx={{ mb: 3 }}>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 2 }}>
              <Gavel sx={{ fontSize: 18, color: C.info }} />
              <Typography sx={{ fontSize: 14, fontWeight: 700, color: C.text }}>Approval Queue</Typography>
              <Chip label={pendingApprovals.length} size="small"
                sx={{ height: 20, fontSize: 11, bgcolor: C.infoLight, color: C.info, fontWeight: 700, border: `1px solid ${C.infoBorder}` }} />
              <Typography sx={{ fontSize: 11, color: C.textMuted, ml: 0.5 }}>
                Each request includes an agent analysis. You make the final decision.
              </Typography>
            </Box>
            <Stack spacing={2}>
              {pendingApprovals.map((appr: any) => {
                const isMe = appr.requester_id === user.id
                const busy = actionLoading === String(appr.id)
                const isExpanded = expandedApproval[appr.id]
                return (
                  <Paper key={appr.id} variant="outlined" sx={{
                    borderRadius: "12px", overflow: "hidden",
                    borderColor: isMe ? C.warningBorder : C.infoBorder,
                  }}>
                    {/* Header */}
                    <Box sx={{ p: 2, bgcolor: isMe ? C.amberLight : C.infoLight }}>
                      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 1 }}>
                        <Box sx={{ flex: 1, minWidth: 0 }}>
                          <Box sx={{ display: "flex", gap: 1, alignItems: "center", mb: 0.5, flexWrap: "wrap" }}>
                            <Typography sx={{ fontSize: 11, color: C.accent, fontWeight: 700, fontFamily: "monospace" }}>
                              {appr.ticket_id}
                            </Typography>
                            <Chip label="Pending Approval" size="small"
                              sx={{ height: 18, fontSize: 10, bgcolor: C.amberLight, color: C.amber, fontWeight: 700, border: `1px solid ${C.amberBorder}` }} />
                            {isMe && (
                              <Chip icon={<Warning sx={{ fontSize: 11 }} />} label="Conflict of Interest (AR1)" size="small"
                                sx={{ height: 18, fontSize: 10, bgcolor: "#fff3e0", color: C.warning, fontWeight: 700 }} />
                            )}
                            {appr.agent_decision && (
                              <Chip icon={<SmartToy sx={{ fontSize: 11 }} />}
                                label={appr.agent_decision === "auto_approve" ? "Agent: Approve" : "Agent: Escalated"}
                                size="small"
                                sx={{ height: 18, fontSize: 10, fontWeight: 700,
                                  bgcolor: appr.agent_decision === "auto_approve" ? C.successLight : C.purpleLight,
                                  color: appr.agent_decision === "auto_approve" ? C.success : C.purple,
                                  border: `1px solid ${appr.agent_decision === "auto_approve" ? C.successBorder : C.purpleBorder}`,
                                }} />
                            )}
                          </Box>
                          <Typography sx={{ fontSize: 13, fontWeight: 600, color: C.text }}>
                            {appr.reason || "Approval Required"}
                          </Typography>
                          <Typography sx={{ fontSize: 11, color: C.textMuted, mt: 0.3 }}>
                            Requested by <strong style={{ color: C.textSub }}>{appr.requester_id}</strong>
                            {appr.created_at && ` · ${ago(appr.created_at)}`}
                          </Typography>
                        </Box>
                      </Box>
                    </Box>

                    {/* Agent recommendation (expanded by default if present) */}
                    {appr.agent_recommendation && (
                      <>
                        <Box sx={{ display: "flex", alignItems: "center", gap: 1, px: 2, py: 1,
                                   bgcolor: C.surface, cursor: "pointer", borderTop: `1px solid ${C.border}`,
                                   "&:hover": { bgcolor: C.surfaceHover } }}
                          onClick={() => setExpandedApproval(p => ({ ...p, [appr.id]: !p[appr.id] }))}>
                          <SmartToy sx={{ fontSize: 15, color: C.gemini }} />
                          <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.gemini, flex: 1 }}>
                            Agent Analysis & Recommendation
                          </Typography>
                          {isExpanded
                            ? <ExpandLess sx={{ fontSize: 16, color: C.textMuted }} />
                            : <ExpandMore sx={{ fontSize: 16, color: C.textMuted }} />}
                        </Box>
                        <Collapse in={isExpanded !== false}>
                          <Box sx={{ px: 2, py: 1.5, bgcolor: C.geminiLight, borderTop: `1px solid ${C.border}` }}>
                            <Typography sx={{ fontSize: 12, color: C.textSub, lineHeight: 1.7 }}>
                              {appr.agent_recommendation}
                            </Typography>
                          </Box>
                        </Collapse>
                      </>
                    )}

                    {/* Actions */}
                    <Box sx={{ p: 1.5, bgcolor: C.surface, borderTop: `1px solid ${C.border}`, display: "flex", gap: 1, flexWrap: "wrap", alignItems: "center" }}>
                      <TextField size="small" placeholder="Optional comment…"
                        value={approvalComments[appr.id] || ""}
                        onChange={e => setApprovalComments(p => ({ ...p, [appr.id]: e.target.value }))}
                        sx={{ flex: 1, minWidth: 150 }}
                        inputProps={{ "aria-label": "Approval comment", style: { fontSize: 12 } }} />
                      {isMe ? (
                        <Alert severity="warning" sx={{ py: 0, px: 1.5, fontSize: 11, flex: "0 0 auto" }}>
                          Cannot approve your own request (AR1)
                        </Alert>
                      ) : (
                        <>
                          <Button size="small" variant="contained" startIcon={busy ? <CircularProgress size={12} sx={{ color: "white" }} /> : <CheckCircle sx={{ fontSize: 14 }} />}
                            disabled={busy} onClick={() => approveTicket(appr.id, approvalComments[appr.id] || "Approved")}
                            sx={{ bgcolor: C.success, "&:hover": { bgcolor: "#15803d" }, textTransform: "none", fontSize: 12, fontWeight: 700 }}>
                            Approve
                          </Button>
                          <Button size="small" variant="outlined" startIcon={<Cancel sx={{ fontSize: 14 }} />}
                            disabled={busy} onClick={() => rejectApproval(appr.id, approvalComments[appr.id] || "Rejected")}
                            sx={{ borderColor: C.danger, color: C.danger, textTransform: "none", fontSize: 12 }}>
                            Reject
                          </Button>
                          <Button size="small" variant="outlined" startIcon={<ArrowForward sx={{ fontSize: 14 }} />}
                            disabled={busy} onClick={() => { setDetailTicket({ id: appr.ticket_id }); setShowReassign(true) }}
                            sx={{ borderColor: C.warning, color: C.warning, textTransform: "none", fontSize: 12 }}>
                            Send Back
                          </Button>
                        </>
                      )}
                    </Box>
                  </Paper>
                )
              })}
            </Stack>
            <Divider sx={{ my: 3 }} />
          </Box>
        )}

        {/* Filter + ticket table */}
        <FilterBar count={tickets.length}
          onClear={() => { setF4({ category: "", priority: "", status: "", onlyOverdue: false }); loadTickets() }}
          onExport={() => exportCSV(tickets, "sla-report.csv")}
          onApply={apply}>
          <FormControl size="small" sx={{ minWidth: 150 }}>
            <InputLabel>Category</InputLabel>
            <Select label="Category" value={f4.category} onChange={e => setF4(p => ({ ...p, category: e.target.value }))}>
              <MenuItem value="">All</MenuItem>
              {["leave","salary","policy","access","benefits","onboarding","compliance","grievance"].map(c => (
                <MenuItem key={c} value={c} sx={{ textTransform: "capitalize" }}>{c}</MenuItem>
              ))}
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 140 }}>
            <InputLabel>Priority</InputLabel>
            <Select label="Priority" value={f4.priority} onChange={e => setF4(p => ({ ...p, priority: e.target.value }))}>
              <MenuItem value="">All</MenuItem>
              {["low","medium","high","urgent"].map(p => (
                <MenuItem key={p} value={p} sx={{ textTransform: "capitalize" }}>{p}</MenuItem>
              ))}
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 160 }}>
            <InputLabel>Status</InputLabel>
            <Select label="Status" value={f4.status} onChange={e => setF4(p => ({ ...p, status: e.target.value }))}>
              <MenuItem value="">All</MenuItem>
              {Object.keys(STATUS).map(s => <MenuItem key={s} value={s}>{STATUS[s].label}</MenuItem>)}
            </Select>
          </FormControl>
          <FormControlLabel
            control={<Switch size="small" checked={f4.onlyOverdue} onChange={e => setF4(p => ({ ...p, onlyOverdue: e.target.checked }))} />}
            label={<Typography sx={{ fontSize: 12, color: C.textSub }}>Overdue only</Typography>} />
        </FilterBar>
        {loading ? <Box sx={{ py: 3, textAlign: "center" }}><CircularProgress size={24} sx={{ color: C.accent }} /></Box> : <TicketTable data={tickets} />}
      </Box>
    )
  }

  // ── Tab 5: Agent Activity ─────────────────────────────────────────────
  function Tab5() {
    const [expandedRun, setExpandedRun] = useState<Record<string, boolean>>({})

    const statusColor: Record<string, string> = {
      RUNNING: C.accent, COMPLETED: C.success, PAUSED: C.amber, HALTED: C.danger, FAILED: C.danger,
    }

    const apply = () => loadRuns({
      ...(f5.agentName  && { agent:     f5.agentName }),
      ...(f5.runStatus  && { status:    f5.runStatus }),
      ...(f5.ticketId   && { ticket_id: f5.ticketId }),
    })

    return (
      <Box>
        {/* Gemini status banner */}
        <Paper variant="outlined" sx={{
          p: 2, mb: 2.5, borderRadius: "12px",
          bgcolor: geminiStatus?.configured ? C.geminiLight : "#f8fafc",
          borderColor: geminiStatus?.configured ? "#a8c7fa" : C.border,
        }}>
          <Box sx={{ display: "flex", alignItems: "center", gap: 2, flexWrap: "wrap" }}>
            <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
              <Box sx={{ width: 36, height: 36, borderRadius: "10px",
                bgcolor: geminiStatus?.configured ? C.gemini : C.border,
                display: "flex", alignItems: "center", justifyContent: "center" }}>
                <SmartToy sx={{ fontSize: 20, color: "white" }} />
              </Box>
              <Box>
                <Typography sx={{ fontSize: 13, fontWeight: 700, color: geminiStatus?.configured ? C.geminiDark : C.textSub }}>
                  {geminiStatus?.configured ? "Gemini AI Active" : "AI Running in Rule-Based Mode"}
                </Typography>
                <Typography sx={{ fontSize: 11, color: geminiStatus?.configured ? C.gemini : C.textMuted }}>
                  {geminiStatus?.message || "Checking Gemini status…"}
                </Typography>
              </Box>
            </Box>
            {!geminiStatus?.configured && (
              <Box sx={{ flex: 1, minWidth: 200, pl: 1, borderLeft: `1px solid ${C.border}` }}>
                <Typography sx={{ fontSize: 11, color: C.textSub, fontWeight: 600, mb: 0.3 }}>Enable Gemini AI:</Typography>
                <Box component="code" sx={{ fontSize: 10, bgcolor: "#f1f5f9", px: 1, py: 0.5, borderRadius: "4px", display: "block", fontFamily: "monospace", color: C.textSub }}>
                  Edit backend/.env → GEMINI_API_KEY=your_key_here → restart uvicorn
                </Box>
              </Box>
            )}
            {aiDecisions && (
              <Box sx={{ display: "flex", gap: 2.5 }}>
                {[
                  { label: "Total decisions", value: aiDecisions.total_decisions, color: C.textSub },
                  { label: "Auto-approved", value: aiDecisions.auto_approved, color: C.success },
                  { label: "Escalated", value: aiDecisions.escalated, color: C.warning },
                  { label: "Gemini used", value: aiDecisions.gemini_used, color: C.gemini },
                ].map(d => (
                  <Box key={d.label} sx={{ textAlign: "center" }}>
                    <Typography sx={{ fontSize: 18, fontWeight: 800, color: d.color, lineHeight: 1 }}>{d.value}</Typography>
                    <Typography sx={{ fontSize: 10, color: C.textMuted }}>{d.label}</Typography>
                  </Box>
                ))}
              </Box>
            )}
          </Box>
        </Paper>

        {/* Filter bar */}
        <FilterBar count={runs.length}
          onClear={() => { setF5({ agentName: "", runStatus: "", ticketId: "", mode: "" }); loadRuns() }}
          onApply={apply}>
          <TextField size="small" label="Agent name" value={f5.agentName}
            onChange={e => setF5(p => ({ ...p, agentName: e.target.value }))}
            sx={{ minWidth: 160 }} inputProps={{ "aria-label": "Agent name filter" }} />
          <FormControl size="small" sx={{ minWidth: 150 }}>
            <InputLabel>Run Status</InputLabel>
            <Select label="Run Status" value={f5.runStatus} onChange={e => setF5(p => ({ ...p, runStatus: e.target.value }))}>
              <MenuItem value="">All</MenuItem>
              {["RUNNING","PAUSED","COMPLETED","HALTED","FAILED"].map(s => <MenuItem key={s} value={s}>{s}</MenuItem>)}
            </Select>
          </FormControl>
          <FormControl size="small" sx={{ minWidth: 160 }}>
            <InputLabel>Mode</InputLabel>
            <Select label="Mode" value={f5.mode} onChange={e => setF5(p => ({ ...p, mode: e.target.value }))}>
              <MenuItem value="">All modes</MenuItem>
              <MenuItem value="auto">Auto (agent-driven)</MenuItem>
              <MenuItem value="assisted">Assisted (agent + human)</MenuItem>
              <MenuItem value="manual">Manual takeover</MenuItem>
            </Select>
          </FormControl>
          <TextField size="small" label="Ticket ID" value={f5.ticketId}
            onChange={e => setF5(p => ({ ...p, ticketId: e.target.value }))}
            sx={{ minWidth: 130 }} inputProps={{ "aria-label": "Ticket ID filter" }} />
        </FilterBar>

        {/* Run list */}
        {runs.length === 0
          ? (
            <Box sx={{ py: 6, textAlign: "center" }}>
              <SmartToy sx={{ fontSize: 40, color: C.border, mb: 1 }} />
              <Typography sx={{ fontSize: 13, color: C.textMuted }}>No agent runs found. Submit a ticket to see the pipeline in action.</Typography>
            </Box>
          ) : (
            <Stack spacing={1.5}>
              {runs.map((run: any) => (
                <Paper key={run.run_id || run.id} variant="outlined" sx={{ borderRadius: "12px", overflow: "hidden", borderColor: C.border }}>
                  <Box sx={{ p: 1.5, display: "flex", alignItems: "center", gap: 1.5, bgcolor: C.surfaceAlt }}>
                    <Box sx={{ width: 32, height: 32, borderRadius: "8px", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0,
                               bgcolor: `${statusColor[run.status] || C.textMuted}18`, border: `1px solid ${statusColor[run.status] || C.border}44` }}>
                      <SmartToy sx={{ fontSize: 16, color: statusColor[run.status] || C.textMuted }} />
                    </Box>
                    <Box sx={{ flex: 1, minWidth: 0 }}>
                      <Box sx={{ display: "flex", alignItems: "center", gap: 1, flexWrap: "wrap" }}>
                        <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.text, fontFamily: "monospace" }}>
                          {(run.run_id || run.id || "").slice(0, 8)}…
                        </Typography>
                        <Chip label={run.status} size="small" sx={{
                          height: 18, fontSize: 10, fontWeight: 700,
                          bgcolor: `${statusColor[run.status] || C.textMuted}18`,
                          color: statusColor[run.status] || C.textMuted,
                          border: `1px solid ${statusColor[run.status] || C.border}44`,
                        }} />
                        {run.ticket_id && (
                          <Typography sx={{ fontSize: 11, color: C.accent, fontWeight: 600 }}>{run.ticket_id}</Typography>
                        )}
                        {(run.agents_used || []).slice(0, 3).map((a: string) => (
                          <Chip key={a} label={a} size="small" sx={{ height: 16, fontSize: 9, bgcolor: C.accentLight, color: C.accent }} />
                        ))}
                      </Box>
                      <Typography sx={{ fontSize: 11, color: C.textMuted }}>
                        {run.stop_reason || run.status?.toLowerCase()} · {run.started_at ? ago(run.started_at) : ""}
                        {run.total_tokens ? ` · ${run.total_tokens} tokens` : ""}
                        {run.step_count ? ` · ${run.step_count} steps` : ""}
                      </Typography>
                    </Box>
                    <Box sx={{ display: "flex", gap: 1, flexShrink: 0 }}>
                      {run.status === "RUNNING" && (
                        <Tooltip title="Halt this run">
                          <Button size="small" variant="outlined" startIcon={<Stop sx={{ fontSize: 13 }} />}
                            onClick={() => setHaltRunId(run.run_id || run.id)}
                            sx={{ color: C.danger, borderColor: C.dangerBorder, fontSize: 11, textTransform: "none" }}>
                            Halt
                          </Button>
                        </Tooltip>
                      )}
                      {run.ticket_id && (
                        <Tooltip title="Take over this ticket">
                          <Button size="small" variant="outlined" startIcon={<Lock sx={{ fontSize: 13 }} />}
                            onClick={() => { setDetailTicket({ id: run.ticket_id }); setShowTakeover(true) }}
                            sx={{ color: C.warning, borderColor: C.warningBorder, fontSize: 11, textTransform: "none" }}>
                            Takeover
                          </Button>
                        </Tooltip>
                      )}
                      <IconButton size="small" onClick={() => setExpandedRun(p => ({ ...p, [run.run_id || run.id]: !p[run.run_id || run.id] }))}>
                        {expandedRun[run.run_id || run.id] ? <ExpandLess sx={{ fontSize: 16 }} /> : <ExpandMore sx={{ fontSize: 16 }} />}
                      </IconButton>
                    </Box>
                  </Box>
                  <Collapse in={expandedRun[run.run_id || run.id]}>
                    <Box sx={{ p: 2 }}>
                      {(run.steps || []).length === 0
                        ? <Typography sx={{ fontSize: 12, color: C.textMuted }}>No step details available.</Typography>
                        : (
                          <Stack spacing={1}>
                            {(run.steps || []).map((step: any, i: number) => (
                              <Box key={i} sx={{ display: "flex", gap: 1.5, alignItems: "flex-start" }}>
                                <Box sx={{ width: 22, height: 22, borderRadius: "50%", bgcolor: C.accentLight,
                                           display: "flex", alignItems: "center", justifyContent: "center", mt: 0.2, flexShrink: 0,
                                           border: `1px solid ${C.accentBorder}` }}>
                                  <Typography sx={{ fontSize: 9, fontWeight: 700, color: C.accent }}>{i + 1}</Typography>
                                </Box>
                                <Box sx={{ flex: 1, minWidth: 0 }}>
                                  <Box sx={{ display: "flex", gap: 1, alignItems: "center", flexWrap: "wrap" }}>
                                    <Typography sx={{ fontSize: 12, fontWeight: 700, color: C.text }}>{step.step_name}</Typography>
                                    <Chip label={step.agent} size="small" sx={{ height: 15, fontSize: 9, bgcolor: C.accentLight, color: C.accent }} />
                                    {step.tokens > 0 && <Typography sx={{ fontSize: 10, color: C.textMuted }}>{step.tokens} tokens</Typography>}
                                    {step.latency_ms > 0 && <Typography sx={{ fontSize: 10, color: C.textMuted }}>{step.latency_ms}ms</Typography>}
                                  </Box>
                                  {step.output && (
                                    <Box sx={{ mt: 0.5, px: 1.5, py: 0.8, bgcolor: C.surfaceAlt, borderRadius: "6px", border: `1px solid ${C.border}` }}>
                                      <Typography sx={{ fontSize: 11, color: C.textSub, fontFamily: "monospace" }}>
                                        {typeof step.output === "object"
                                          ? JSON.stringify(step.output).slice(0, 240)
                                          : String(step.output).slice(0, 240)}
                                      </Typography>
                                    </Box>
                                  )}
                                  {step.output_data?.recommendation && (
                                    <Typography sx={{ fontSize: 11, color: C.success, mt: 0.3, fontWeight: 600 }}>
                                      → {step.output_data.recommendation}
                                    </Typography>
                                  )}
                                </Box>
                              </Box>
                            ))}
                          </Stack>
                        )}
                    </Box>
                  </Collapse>
                </Paper>
              ))}
            </Stack>
          )}
      </Box>
    )
  }

  // ── Tab 6: Search ─────────────────────────────────────────────────────
  function Tab6() {
    const inputRef = useRef<HTMLInputElement>(null)
    const apply = () => {
      if (f6.q.trim() || f6.category || f6.status) {
        loadTickets({
          ...(f6.q       && { search_q: f6.q }),
          ...(f6.category && { category: f6.category }),
          ...(f6.status   && { status: f6.status }),
        })
      }
    }

    const sorted = useMemo(() => {
      let list = [...tickets]
      if (f6.sort === "priority") {
        const pOrd: Record<string, number> = { urgent: 0, high: 1, medium: 2, low: 3 }
        list.sort((a, b) => (pOrd[a.priority] ?? 2) - (pOrd[b.priority] ?? 2))
      } else if (f6.sort === "status") {
        list.sort((a, b) => a.status.localeCompare(b.status))
      }
      return list
    }, [tickets, f6.sort])

    return (
      <Box>
        <Box sx={{ mb: 2.5 }}>
          <Box sx={{ display: "flex", gap: 1.5, alignItems: "center", mb: 1.5 }}>
            <TextField
              inputRef={inputRef} fullWidth size="small"
              placeholder="Search by ticket ID, title, description, employee…"
              value={f6.q} onChange={e => setF6(p => ({ ...p, q: e.target.value }))}
              onKeyDown={e => e.key === "Enter" && apply()}
              InputProps={{ startAdornment: <Search sx={{ fontSize: 18, mr: 1, color: C.textMuted }} /> }}
              inputProps={{ "aria-label": "Full-text search" }}
              sx={{ "& .MuiOutlinedInput-root": { borderRadius: "10px", fontSize: 14 } }}
            />
            <Button variant="contained" size="medium" onClick={apply} disabled={!f6.q.trim() && !f6.category && !f6.status}
              sx={{ bgcolor: C.accent, "&:hover": { bgcolor: C.accentHover }, borderRadius: "10px", textTransform: "none", px: 3, flexShrink: 0 }}>
              Search
            </Button>
          </Box>
          <Box sx={{ display: "flex", gap: 1.5, flexWrap: "wrap", alignItems: "center" }}>
            <FormControl size="small" sx={{ minWidth: 150 }}>
              <InputLabel>Category</InputLabel>
              <Select label="Category" value={f6.category} onChange={e => setF6(p => ({ ...p, category: e.target.value }))}>
                <MenuItem value="">All categories</MenuItem>
                {["leave","salary","policy","access","benefits","onboarding","compliance","grievance"].map(c => (
                  <MenuItem key={c} value={c} sx={{ textTransform: "capitalize" }}>{c}</MenuItem>
                ))}
              </Select>
            </FormControl>
            <FormControl size="small" sx={{ minWidth: 160 }}>
              <InputLabel>Status</InputLabel>
              <Select label="Status" value={f6.status} onChange={e => setF6(p => ({ ...p, status: e.target.value }))}>
                <MenuItem value="">All statuses</MenuItem>
                {Object.keys(STATUS).map(s => <MenuItem key={s} value={s}>{STATUS[s].label}</MenuItem>)}
              </Select>
            </FormControl>
            <FormControl size="small" sx={{ minWidth: 150 }}>
              <InputLabel>Sort by</InputLabel>
              <Select label="Sort by" value={f6.sort} onChange={e => setF6(p => ({ ...p, sort: e.target.value }))}>
                <MenuItem value="date">Most recent</MenuItem>
                <MenuItem value="priority">Priority (urgent first)</MenuItem>
                <MenuItem value="status">Status (A–Z)</MenuItem>
              </Select>
            </FormControl>
            {(f6.q || f6.category || f6.status) && (
              <Button size="small" onClick={() => { setF6({ q: "", sort: "date", category: "", status: "" }); setTickets([]) }}
                sx={{ color: C.textMuted, textTransform: "none", fontSize: 11 }}>
                Clear all
              </Button>
            )}
            {tickets.length > 0 && (
              <Typography sx={{ fontSize: 11, color: C.textMuted, ml: 1 }}>
                {sorted.length} result{sorted.length !== 1 ? "s" : ""}
              </Typography>
            )}
            {tickets.length > 0 && (
              <Button size="small" startIcon={<Download sx={{ fontSize: 13 }} />}
                onClick={() => exportCSV(sorted, "search-results.csv")}
                sx={{ color: C.textMuted, textTransform: "none", fontSize: 11, border: `1px solid ${C.border}`, borderRadius: "6px", px: 1 }}>
                CSV
              </Button>
            )}
          </Box>
        </Box>
        {loading ? (
          <Box sx={{ py: 4, textAlign: "center" }}><CircularProgress size={28} sx={{ color: C.accent }} /></Box>
        ) : f6.q || f6.category || f6.status ? (
          <TicketTable data={sorted} />
        ) : (
          <Box sx={{ py: 8, textAlign: "center" }}>
            <Search sx={{ fontSize: 48, color: C.border, mb: 2 }} />
            <Typography sx={{ fontSize: 15, color: C.textMuted, mb: 1 }}>Search across all tickets</Typography>
            <Typography sx={{ fontSize: 12, color: C.textDisabled }}>Enter a keyword, ticket ID, or employee name and press Enter</Typography>
          </Box>
        )}
      </Box>
    )
  }

  // ── Ticket detail modal ───────────────────────────────────────────────
  function TicketDetailModal() {
    const t = detailTicket
    if (!t) return null
    const [reassignTo, setReassignTo] = useState("")
    const [takeoverNote, setTakeoverNote] = useState("")
    const [verifyChecks, setVerifyChecks] = useState([false, false, false, false])
    const allChecked = verifyChecks.every(Boolean)

    return (
      <Dialog open={!!detailTicket} onClose={() => setDetailTicket(null)} maxWidth="sm" fullWidth
        PaperProps={{ sx: { borderRadius: "16px" } }}>
        <DialogTitle sx={{ pb: 1, display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
          <Box sx={{ flex: 1, minWidth: 0 }}>
            <Typography sx={{ fontSize: 11, color: C.textMuted, fontFamily: "monospace", mb: 0.3 }}>{t.id}</Typography>
            <Typography sx={{ fontWeight: 700, fontSize: 16, color: C.text, lineHeight: 1.3 }}>{t.title || "Ticket Detail"}</Typography>
            <Box sx={{ display: "flex", gap: 1, mt: 0.8, flexWrap: "wrap" }}>
              {t.status && <StatusChip status={t.status} />}
              {t.priority && <PriorityDot priority={t.priority} />}
              {t.category && <Chip label={t.category} size="small" sx={{ height: 18, fontSize: 10, bgcolor: C.surfaceAlt, color: C.textMuted, textTransform: "capitalize" }} />}
            </Box>
          </Box>
          <IconButton size="small" onClick={() => setDetailTicket(null)} sx={{ ml: 1, mt: -0.5 }}>
            <Close sx={{ fontSize: 16, color: C.textMuted }} />
          </IconButton>
        </DialogTitle>
        <DialogContent dividers>
          {t.description && (
            <Box sx={{ mb: 2 }}>
              <Typography sx={{ fontSize: 11, fontWeight: 700, color: C.textMuted, textTransform: "uppercase", letterSpacing: "0.07em", mb: 0.8 }}>Description</Typography>
              <Typography sx={{ fontSize: 13, color: C.textSub, lineHeight: 1.6 }}>{t.description}</Typography>
            </Box>
          )}
          <Box sx={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 1.5, mb: 2 }}>
            {[["Submitted by", t.owner || "—"], ["Assigned to", t.assigned_to || "Unassigned"],
              ["Created", t.created_at ? new Date(t.created_at).toLocaleDateString() : "—"],
              ["Due date", t.due_date ? new Date(t.due_date).toLocaleDateString() : "—"]].map(([lbl, val]) => (
              <Box key={lbl} sx={{ px: 1.5, py: 1, bgcolor: C.surfaceAlt, borderRadius: "8px" }}>
                <Typography sx={{ fontSize: 10, color: C.textMuted, fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.06em" }}>{lbl}</Typography>
                <Typography sx={{ fontSize: 12, fontWeight: 600, color: C.text, mt: 0.2 }}>{val}</Typography>
              </Box>
            ))}
          </Box>
          {/* Conflict of interest warning */}
          {t.owner === user.id && (
            <Alert severity="warning" icon={<Warning sx={{ fontSize: 16 }} />} sx={{ mb: 2, fontSize: 12, borderRadius: "8px" }}>
              <strong>Conflict of Interest (AR1)</strong> — you own this ticket and cannot approve it.
            </Alert>
          )}
          {/* Verify before close checklist */}
          {t.status === "IN_PROGRESS" && (
            <Box sx={{ mb: 2 }}>
              <Typography sx={{ fontSize: 12, fontWeight: 700, color: C.text, mb: 1 }}>Verify before closing (TR7)</Typography>
              {["Answer / action is accurate",
                "Based on current approved policy",
                "Employee has been notified",
                "If automated, agent decision is correct"].map((label, i) => (
                <Box key={i} sx={{ display: "flex", alignItems: "center", gap: 1, mb: 0.5, cursor: "pointer" }}
                  onClick={() => setVerifyChecks(c => c.map((v, j) => j === i ? !v : v))}>
                  {verifyChecks[i]
                    ? <CheckBox sx={{ fontSize: 16, color: C.success }} />
                    : <CheckBoxOutlineBlank sx={{ fontSize: 16, color: C.textMuted }} />}
                  <Typography sx={{ fontSize: 12, color: verifyChecks[i] ? C.text : C.textMuted }}>{label}</Typography>
                </Box>
              ))}
            </Box>
          )}
        </DialogContent>
        <DialogActions sx={{ p: 2, flexWrap: "wrap", gap: 1 }}>
          <Button size="small" variant="outlined" startIcon={<SwapHoriz sx={{ fontSize: 14 }} />}
            onClick={() => setShowReassign(true)}
            sx={{ borderColor: C.accentBorder, color: C.accent, textTransform: "none", fontSize: 12 }}>
            Reassign
          </Button>
          <Button size="small" variant="outlined" startIcon={<Flag sx={{ fontSize: 14 }} />}
            onClick={() => escalateTicket(t.id).then(() => setDetailTicket(null))}
            sx={{ borderColor: C.warningBorder, color: C.warning, textTransform: "none", fontSize: 12 }}>
            Escalate
          </Button>
          <Button size="small" variant="outlined" startIcon={<Lock sx={{ fontSize: 14 }} />}
            onClick={() => setShowTakeover(true)}
            sx={{ borderColor: C.dangerBorder, color: C.danger, textTransform: "none", fontSize: 12 }}>
            Take Over
          </Button>
          {["RESOLVED","CLOSED"].includes(t.status) && (
            <Button size="small" variant="outlined" startIcon={<Replay sx={{ fontSize: 14 }} />}
              onClick={() => doAction(`${API}/tickets/${t.id}/reopen?user_id=${user.id}`).then(() => { setMsg("Ticket reopened"); setDetailTicket(null); loadTickets() })}
              sx={{ borderColor: C.accentBorder, color: C.accent, textTransform: "none", fontSize: 12 }}>
              Reopen
            </Button>
          )}
          {t.status === "IN_PROGRESS" && (
            <Button size="small" variant="contained" disabled={!allChecked}
              onClick={() => doAction(`${API}/tickets/${t.id}/close`).then(() => { setMsg("Ticket verified and closed"); setDetailTicket(null); setShowVerify(false); loadTickets() })}
              sx={{ bgcolor: C.success, "&:hover": { bgcolor: "#15803d" }, textTransform: "none", fontSize: 12, ml: "auto" }}>
              Verify & Close
            </Button>
          )}
        </DialogActions>
      </Dialog>
    )
  }

  // ── Reassign dialog ───────────────────────────────────────────────────
  function ReassignDialog() {
    const [to, setTo] = useState("")
    return (
      <Dialog open={showReassign} onClose={() => setShowReassign(false)} maxWidth="xs" fullWidth
        PaperProps={{ sx: { borderRadius: "14px" } }}>
        <DialogTitle>Reassign Ticket</DialogTitle>
        <DialogContent>
          <FormControl fullWidth sx={{ mt: 1 }}>
            <InputLabel>Assign to</InputLabel>
            <Select label="Assign to" value={to} onChange={e => setTo(e.target.value)}>
              {hrUsers.map(u => <MenuItem key={u.username} value={u.username}>{u.full_name || u.username} ({u.role})</MenuItem>)}
            </Select>
          </FormControl>
        </DialogContent>
        <DialogActions sx={{ p: 2, gap: 1 }}>
          <Button onClick={() => setShowReassign(false)} sx={{ textTransform: "none", color: C.textMuted }}>Cancel</Button>
          <Button variant="contained" disabled={!to || actionLoading === detailTicket?.id}
            onClick={() => reassignTicket(detailTicket?.id, to)}
            sx={{ bgcolor: C.accent, textTransform: "none" }}>
            {actionLoading === detailTicket?.id ? <CircularProgress size={16} sx={{ color: "white" }} /> : "Reassign"}
          </Button>
        </DialogActions>
      </Dialog>
    )
  }

  // ── Takeover dialog ───────────────────────────────────────────────────
  function TakeoverDialog() {
    const [note, setNote] = useState("")
    return (
      <Dialog open={showTakeover} onClose={() => setShowTakeover(false)} maxWidth="xs" fullWidth
        PaperProps={{ sx: { borderRadius: "14px" } }}>
        <DialogTitle sx={{ color: C.danger }}>Halt Automation & Take Over</DialogTitle>
        <DialogContent>
          <Alert severity="warning" sx={{ mb: 2, borderRadius: "8px", fontSize: 12 }}>
            This will stop the agent pipeline and assign the ticket to you for manual handling.
          </Alert>
          <TextField fullWidth multiline rows={2} label="Reason for takeover"
            value={note} onChange={e => setNote(e.target.value)}
            placeholder="e.g. Complex case requiring human judgement…"
            inputProps={{ maxLength: 300 }} />
        </DialogContent>
        <DialogActions sx={{ p: 2, gap: 1 }}>
          <Button onClick={() => setShowTakeover(false)} sx={{ textTransform: "none", color: C.textMuted }}>Cancel</Button>
          <Button variant="contained" disabled={!note.trim() || actionLoading === detailTicket?.id}
            onClick={() => takeoverTicket(detailTicket?.id, note)}
            sx={{ bgcolor: C.danger, "&:hover": { bgcolor: "#b91c1c" }, textTransform: "none" }}>
            {actionLoading === detailTicket?.id ? <CircularProgress size={16} sx={{ color: "white" }} /> : "Take Over"}
          </Button>
        </DialogActions>
      </Dialog>
    )
  }

  // ── Halt run confirm dialog ───────────────────────────────────────────
  function HaltRunDialog() {
    if (!haltRunId) return null
    const busy = actionLoading === haltRunId
    return (
      <Dialog open={!!haltRunId} onClose={() => setHaltRunId("")} maxWidth="xs" fullWidth
        PaperProps={{ sx: { borderRadius: "14px" } }}>
        <DialogTitle>Halt Agent Run</DialogTitle>
        <DialogContent>
          <Typography sx={{ fontSize: 13, color: C.textSub }}>
            Halt run <code style={{ fontFamily: "monospace", color: C.accent }}>{haltRunId.slice(0, 8)}…</code>?
            The pipeline will stop at the current step and the ticket will be marked for human review.
          </Typography>
        </DialogContent>
        <DialogActions sx={{ p: 2, gap: 1 }}>
          <Button onClick={() => setHaltRunId("")} sx={{ textTransform: "none", color: C.textMuted }}>Cancel</Button>
          <Button variant="contained" disabled={busy} onClick={() => haltRun(haltRunId)}
            sx={{ bgcolor: C.danger, "&:hover": { bgcolor: "#b91c1c" }, textTransform: "none" }}>
            {busy ? <CircularProgress size={16} sx={{ color: "white" }} /> : "Halt Run"}
          </Button>
        </DialogActions>
      </Dialog>
    )
  }

  // ── Create project dialog ─────────────────────────────────────────────
  function CreateProjectDialog() {
    const [form, setForm] = useState({ name: "", description: "", owner: user.id })
    const [loading, setLoading] = useState(false)
    const submit = async () => {
      if (!form.name.trim()) return
      setLoading(true)
      try {
        const r = await fetch(`${API}/projects/`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(form) })
        if (!r.ok) throw new Error(await r.text())
        setMsg("Project created"); setShowProject(false); await loadProjects()
      } catch (e: any) { setMsg(`Error: ${e.message}`) }
      finally { setLoading(false) }
    }
    return (
      <Dialog open={showProject} onClose={() => setShowProject(false)} maxWidth="sm" fullWidth
        PaperProps={{ sx: { borderRadius: "14px" } }}>
        <DialogTitle>Create New Project</DialogTitle>
        <DialogContent sx={{ display: "flex", flexDirection: "column", gap: 2, mt: 1 }}>
          <TextField fullWidth label="Project name" value={form.name} onChange={e => setForm(p => ({ ...p, name: e.target.value }))}
            inputProps={{ maxLength: 100 }} />
          <TextField fullWidth multiline rows={2} label="Description (optional)" value={form.description}
            onChange={e => setForm(p => ({ ...p, description: e.target.value }))} inputProps={{ maxLength: 300 }} />
          <FormControl fullWidth>
            <InputLabel>Owner</InputLabel>
            <Select label="Owner" value={form.owner} onChange={e => setForm(p => ({ ...p, owner: e.target.value }))}>
              {hrUsers.map(u => <MenuItem key={u.username} value={u.username}>{u.full_name || u.username}</MenuItem>)}
            </Select>
          </FormControl>
        </DialogContent>
        <DialogActions sx={{ p: 2, gap: 1 }}>
          <Button onClick={() => setShowProject(false)} sx={{ textTransform: "none", color: C.textMuted }}>Cancel</Button>
          <Button variant="contained" disabled={!form.name.trim() || loading} onClick={submit}
            sx={{ bgcolor: C.success, "&:hover": { bgcolor: "#15803d" }, textTransform: "none" }}>
            {loading ? <CircularProgress size={16} sx={{ color: "white" }} /> : "Create Project"}
          </Button>
        </DialogActions>
      </Dialog>
    )
  }

  // ── Tab labels ────────────────────────────────────────────────────────
  const tabLabels = [
    { label: "Employee View",    icon: <Person sx={{ fontSize: 15 }} /> },
    { label: "Workload",         icon: <People sx={{ fontSize: 15 }} /> },
    { label: "Projects & Tasks", icon: <AccountTree sx={{ fontSize: 15 }} /> },
    { label: "Date Range",       icon: <CalendarMonth sx={{ fontSize: 15 }} /> },
    { label: "Status & SLA",     icon: <BarChart sx={{ fontSize: 15 }} />,  badge: pendingApprovals.length },
    { label: "Agent Activity",   icon: <SmartToy sx={{ fontSize: 15 }} />,  gemini: geminiStatus?.configured },
    { label: "Search",           icon: <Search sx={{ fontSize: 15 }} /> },
  ]

  // ── Render ────────────────────────────────────────────────────────────
  return (
    <Box sx={{ bgcolor: C.bg, minHeight: "100vh", fontFamily: "'Inter', sans-serif" }}>
      <Box sx={{ p: 3, maxWidth: 1400, mx: "auto" }}>
        <OverviewStrip />

        {/* Tab bar */}
        <Box sx={{ bgcolor: C.surface, borderRadius: "12px", border: `1px solid ${C.border}`, mb: 2.5, overflow: "hidden" }}>
          <Tabs
            value={tab}
            onChange={(_, v) => setTab(v)}
            variant="scrollable"
            scrollButtons="auto"
            sx={{
              "& .MuiTab-root": { textTransform: "none", fontSize: 12, fontWeight: 600, minHeight: 48, py: 1, color: C.textMuted },
              "& .Mui-selected": { color: C.accent },
              "& .MuiTabs-indicator": { bgcolor: C.accent, height: 3, borderRadius: "2px 2px 0 0" },
            }}>
            {tabLabels.map((tl, i) => (
              <Tab key={i} label={
                <Box sx={{ display: "flex", alignItems: "center", gap: 0.6 }}>
                  {tl.icon}
                  {tl.label}
                  {(tl as any).badge > 0 && (
                    <Chip label={(tl as any).badge} size="small" sx={{ height: 16, minWidth: 16, fontSize: 9, bgcolor: C.danger, color: "white", fontWeight: 700, borderRadius: "8px" }} />
                  )}
                  {(tl as any).gemini && (
                    <Box sx={{ width: 6, height: 6, borderRadius: "50%", bgcolor: C.gemini }} />
                  )}
                </Box>
              } />
            ))}
          </Tabs>
        </Box>

        {/* Tab content */}
        <Box sx={{ bgcolor: C.surface, borderRadius: "12px", border: `1px solid ${C.border}`, p: 3 }}>
          {tab === 0 && <Tab0 />}
          {tab === 1 && <Tab1 />}
          {tab === 2 && <Tab2 />}
          {tab === 3 && <Tab3 />}
          {tab === 4 && <Tab4 />}
          {tab === 5 && <Tab5 />}
          {tab === 6 && <Tab6 />}
        </Box>
      </Box>

      {/* Modals */}
      <TicketDetailModal />
      <ReassignDialog />
      <TakeoverDialog />
      <HaltRunDialog />
      <CreateProjectDialog />
    </Box>
  )
}
