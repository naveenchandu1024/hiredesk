import React, { useState, useEffect } from "react"
import {
  Box, Typography, Tabs, Tab, TextField, Select, MenuItem,
  FormControl, InputLabel, Button, Chip, Table, TableBody,
  TableCell, TableContainer, TableHead, TableRow, Paper,
  CircularProgress, Alert, Switch, FormControlLabel, IconButton,
} from "@mui/material"
import {
  Person, AccountTree, AssignmentInd, Task, CalendarMonth,
  PriorityHigh, SmartToy, Search, Clear, FilterList,
  Download, Save, Refresh,
} from "@mui/icons-material"

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000"

interface ViewTabsProps {
  userRole: string
  userId: string
}

interface TicketSummary {
  id: string
  title: string
  category: string
  priority: string
  status: string
  owner: string
  assigned_to?: string
  created_at?: string
  updated_at?: string
  due_date?: string
}

const M = "'IBM Plex Mono', monospace"
const S = "'Schibsted Grotesk', sans-serif"
const BG = "#efece6"
const TXT = "#141414"
const DIM = "rgba(20,20,20,.5)"
const LINE = "rgba(20,20,20,.09)"
const LINE2 = "rgba(20,20,20,.18)"

const statusColors: Record<string, string> = {
  NEW: "#4a90d9", TRIAGED: "#141414", IN_PROGRESS: "#ffb347",
  WAITING_APPROVAL: "#ff8a3d", RESOLVED: "#3d9970", CLOSED: "rgba(20,20,20,.3)",
  ESCALATED: "#ff5a5f", REOPENED: "#4a90d9",
}
const priorityColors: Record<string, string> = {
  low: "rgba(20,20,20,.3)", medium: "#4a90d9", high: "#ff8a3d", urgent: "#ff5a5f",
}

async function viewFetch(tab: string, filters: any, role: string, userId: string) {
  try {
    const params = new URLSearchParams({ user_role: role, user_id: userId })
    const res = await fetch(`${API_URL}/views/${tab}?${params}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(filters),
    })
    if (res.ok) return await res.json()
  } catch {}
  return null
}

function TicketTable({ tickets }: { tickets: TicketSummary[] }) {
  if (!tickets.length) return <Alert severity="info" sx={{ mt: 1 }}>No results found</Alert>
  return (
    <TableContainer component={Paper} sx={{ boxShadow: "none !important", border: "none !important", bgcolor: "transparent !important" }}>
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>ID</TableCell>
            <TableCell>Title</TableCell>
            <TableCell>Category</TableCell>
            <TableCell>Priority</TableCell>
            <TableCell>Status</TableCell>
            <TableCell>Owner</TableCell>
            <TableCell>Assigned</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {tickets.map(t => (
            <TableRow key={t.id} sx={{ "&:hover": { bgcolor: "rgba(20,20,20,.02) !important" } }}>
              <TableCell><Typography sx={{ fontFamily: M, fontSize: 10, letterSpacing: ".04em" }}>{t.id}</Typography></TableCell>
              <TableCell><Typography sx={{ fontSize: 13, fontWeight: 600, fontFamily: S }}>{t.title}</Typography></TableCell>
              <TableCell><Chip label={t.category} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${LINE2}`, borderRadius: "3px", fontSize: 9 }} /></TableCell>
              <TableCell><Chip label={t.priority} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${priorityColors[t.priority] || LINE2}`, color: priorityColors[t.priority] || DIM, borderRadius: "3px", fontSize: 9 }} /></TableCell>
              <TableCell><Chip label={t.status} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${statusColors[t.status] || LINE2}`, color: statusColors[t.status] || DIM, borderRadius: "3px", fontSize: 9 }} /></TableCell>
              <TableCell><Typography sx={{ fontSize: 11, color: DIM }}>{t.owner}</Typography></TableCell>
              <TableCell><Typography sx={{ fontSize: 11, color: DIM }}>{t.assigned_to || "—"}</Typography></TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  )
}

function FilterBar({ children, total, onClear, onRefresh }: { children: React.ReactNode; total: number; onClear: () => void; onRefresh: () => void }) {
  return (
    <Box>
      <Box sx={{ display: "flex", gap: 1.5, flexWrap: "wrap", alignItems: "flex-end", mb: 2 }}>
        {children}
        <Button size="small" startIcon={<FilterList sx={{ fontSize: 12 }} />} onClick={onRefresh}
          sx={{ fontFamily: M, fontSize: 10, textTransform: "uppercase", letterSpacing: ".05em", color: TXT }}>Apply</Button>
        <Button size="small" startIcon={<Clear sx={{ fontSize: 12 }} />} onClick={onClear}
          sx={{ fontFamily: M, fontSize: 10, textTransform: "uppercase", letterSpacing: ".05em", color: DIM }}>Clear</Button>
      </Box>
      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 1, px: 0.5 }}>
        <Typography sx={{ fontFamily: M, fontSize: 10, color: DIM, textTransform: "uppercase", letterSpacing: ".05em" }}>
          {total} result{total !== 1 ? "s" : ""}
        </Typography>
      </Box>
    </Box>
  )
}

function SmallField({ label, value, onChange, width = 160 }: { label: string; value: string; onChange: (v: string) => void; width?: number }) {
  return (
    <TextField label={label} size="small" value={value} onChange={e => onChange(e.target.value)}
      sx={{ width, "& .MuiInputBase-input": { fontSize: 12 }, "& .MuiInputLabel-root": { fontSize: 12 } }} />
  )
}

function SmallSelect({ label, value, onChange, options, width = 140 }: { label: string; value: string; onChange: (v: string) => void; options: { value: string; label: string }[]; width?: number }) {
  return (
    <FormControl size="small" sx={{ width }}>
      <InputLabel sx={{ fontSize: 12 }}>{label}</InputLabel>
      <Select label={label} value={value} onChange={e => onChange(e.target.value as string)} sx={{ fontSize: 12 }}>
        <MenuItem value=""><em>All</em></MenuItem>
        {options.map(o => <MenuItem key={o.value} value={o.value}>{o.label}</MenuItem>)}
      </Select>
    </FormControl>
  )
}

const CATEGORIES = [
  { value: "salary", label: "Salary" }, { value: "leave", label: "Leave" },
  { value: "policy", label: "Policy" }, { value: "access", label: "Access" },
  { value: "benefits", label: "Benefits" }, { value: "onboarding", label: "Onboarding" },
  { value: "compliance", label: "Compliance" }, { value: "grievance", label: "Grievance" },
]
const PRIORITIES = [
  { value: "low", label: "Low" }, { value: "medium", label: "Medium" },
  { value: "high", label: "High" }, { value: "urgent", label: "Urgent" },
]
const STATUSES = [
  { value: "NEW", label: "New" }, { value: "TRIAGED", label: "Triaged" },
  { value: "IN_PROGRESS", label: "In Progress" }, { value: "WAITING_APPROVAL", label: "Waiting Approval" },
  { value: "RESOLVED", label: "Resolved" }, { value: "CLOSED", label: "Closed" },
  { value: "ESCALATED", label: "Escalated" }, { value: "REOPENED", label: "Reopened" },
]

const ViewTabs: React.FC<ViewTabsProps> = ({ userRole, userId }) => {
  const [activeTab, setActiveTab] = useState(0)
  const [loading, setLoading] = useState(false)
  const [tickets, setTickets] = useState<TicketSummary[]>([])
  const [total, setTotal] = useState(0)
  const [extraData, setExtraData] = useState<any>(null)

  const [empName, setEmpName] = useState("")
  const [empDept, setEmpDept] = useState("")
  const [empCountry, setEmpCountry] = useState("")

  const [projName, setProjName] = useState("")
  const [projOwner, setProjOwner] = useState("")
  const [projStatus, setProjStatus] = useState("")

  const [assignedUser, setAssignedUser] = useState("")
  const [assignedTeam, setAssignedTeam] = useState("")
  const [showUnassigned, setShowUnassigned] = useState(false)

  const [taskStatus, setTaskStatus] = useState("")
  const [taskOwner, setTaskOwner] = useState("")
  const [taskPriority, setTaskPriority] = useState("")
  const [taskBlocked, setTaskBlocked] = useState(false)

  const [dateField, setDateField] = useState("created_at")
  const [quickRange, setQuickRange] = useState("")
  const [startDate, setStartDate] = useState("")
  const [endDate, setEndDate] = useState("")

  const [spCategory, setSpCategory] = useState("")
  const [spPriority, setSpPriority] = useState("")
  const [spStatus, setSpStatus] = useState("")
  const [spOverdue, setSpOverdue] = useState(false)
  const [spApproval, setSpApproval] = useState(false)

  const [agentName, setAgentName] = useState("")
  const [agentFailed, setAgentFailed] = useState(false)

  const [searchQuery, setSearchQuery] = useState("")
  const [searchSort, setSearchSort] = useState("created_at")

  const fetchData = async () => {
    setLoading(true)
    setTickets([])
    setExtraData(null)
    let result: any = null

    switch (activeTab) {
      case 0:
        result = await viewFetch("employee", { employee_name: empName || undefined, department: empDept || undefined, country: empCountry || undefined }, userRole, userId)
        if (result) { setTickets(result.tickets || []); setTotal(result.total || 0) }
        break
      case 1:
        result = await viewFetch("project", { project_name: projName || undefined, owner_id: projOwner || undefined, status: projStatus || undefined }, userRole, userId)
        if (result) { setExtraData(result.projects || []); setTotal(result.total || 0) }
        break
      case 2:
        result = await viewFetch("assigned-user", { hr_user_id: assignedUser || undefined, team: assignedTeam || undefined, show_unassigned: showUnassigned }, userRole, userId)
        if (result) { setTickets(result.tickets || []); setTotal(result.total || 0); setExtraData({ workload: result.workload, overdue: result.overdue, waiting: result.waiting_approval }) }
        break
      case 3:
        result = await viewFetch("task", { status: taskStatus || undefined, owner_id: taskOwner || undefined, priority: taskPriority || undefined, blocked_only: taskBlocked }, userRole, userId)
        if (result) { setExtraData(result.tasks || []); setTotal(result.total || 0) }
        break
      case 4:
        result = await viewFetch("date", { date_field: dateField, quick_range: quickRange || undefined, start_date: startDate || undefined, end_date: endDate || undefined }, userRole, userId)
        if (result) { setTickets(result.tickets || []); setTotal(result.total || 0) }
        break
      case 5:
        result = await viewFetch("status-priority", { category: spCategory || undefined, priority: spPriority || undefined, status: spStatus || undefined, overdue_only: spOverdue, approval_queue_only: spApproval }, userRole, userId)
        if (result) { setTickets(result.tickets || []); setTotal(result.total || 0) }
        break
      case 6:
        result = await viewFetch("agent-activity", { agent_name: agentName || undefined, failed_only: agentFailed }, userRole, userId)
        if (result) { setExtraData(result.runs || []); setTotal(result.total || 0) }
        break
      case 7:
        result = await viewFetch("search", { query: searchQuery, sort_by: searchSort, sort_order: "desc" }, userRole, userId)
        if (result) { setTickets(result.tickets || []); setTotal(result.total || 0) }
        break
    }
    if (!result) setTotal(0)
    setLoading(false)
  }

  useEffect(() => { fetchData() }, [activeTab])

  const clearFilters = () => {
    setEmpName(""); setEmpDept(""); setEmpCountry("")
    setProjName(""); setProjOwner(""); setProjStatus("")
    setAssignedUser(""); setAssignedTeam(""); setShowUnassigned(false)
    setTaskStatus(""); setTaskOwner(""); setTaskPriority(""); setTaskBlocked(false)
    setDateField("created_at"); setQuickRange(""); setStartDate(""); setEndDate("")
    setSpCategory(""); setSpPriority(""); setSpStatus(""); setSpOverdue(false); setSpApproval(false)
    setAgentName(""); setAgentFailed(false)
    setSearchQuery(""); setSearchSort("created_at")
  }

  const tabLabels = [
    { label: "Employee", icon: <Person sx={{ fontSize: 14 }} /> },
    { label: "Project", icon: <AccountTree sx={{ fontSize: 14 }} /> },
    { label: "Assigned", icon: <AssignmentInd sx={{ fontSize: 14 }} /> },
    { label: "Task", icon: <Task sx={{ fontSize: 14 }} /> },
    { label: "Date", icon: <CalendarMonth sx={{ fontSize: 14 }} /> },
    { label: "Status", icon: <PriorityHigh sx={{ fontSize: 14 }} /> },
    { label: "Agents", icon: <SmartToy sx={{ fontSize: 14 }} /> },
    { label: "Search", icon: <Search sx={{ fontSize: 14 }} /> },
  ]

  const renderTabContent = () => {
    switch (activeTab) {
      case 0:
        return (
          <>
            <FilterBar total={total} onClear={clearFilters} onRefresh={fetchData}>
              <SmallField label="Employee Name" value={empName} onChange={setEmpName} />
              <SmallField label="Department" value={empDept} onChange={setEmpDept} />
              <SmallField label="Country" value={empCountry} onChange={setEmpCountry} />
            </FilterBar>
            <TicketTable tickets={tickets} />
          </>
        )
      case 1:
        return (
          <>
            <FilterBar total={total} onClear={clearFilters} onRefresh={fetchData}>
              <SmallField label="Project Name" value={projName} onChange={setProjName} />
              <SmallField label="Owner ID" value={projOwner} onChange={setProjOwner} />
              <SmallSelect label="Status" value={projStatus} onChange={setProjStatus} options={[{ value: "ACTIVE", label: "Active" }, { value: "COMPLETED", label: "Completed" }, { value: "ON_HOLD", label: "On Hold" }]} />
            </FilterBar>
            {extraData && Array.isArray(extraData) ? (
              <Box sx={{ display: "flex", flexDirection: "column", gap: 1 }}>
                {extraData.length === 0 && <Alert severity="info">No projects found</Alert>}
                {extraData.map((p: any) => (
                  <Box key={p.id} sx={{ p: 2, bgcolor: "#e8e5de", borderRadius: "3px", border: `1px solid ${LINE}` }}>
                    <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 0.5 }}>
                      <Typography sx={{ fontWeight: 600, fontSize: 14, fontFamily: S }}>{p.name}</Typography>
                      <Chip label={p.status} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${LINE2}`, borderRadius: "3px", fontSize: 9 }} />
                    </Box>
                    <Typography sx={{ fontSize: 12, color: DIM, mb: 1 }}>{p.description}</Typography>
                    <Box sx={{ display: "flex", gap: 2 }}>
                      <Typography sx={{ fontFamily: M, fontSize: 9, color: DIM }}>Tasks: {p.task_count}</Typography>
                      <Typography sx={{ fontFamily: M, fontSize: 9, color: DIM }}>Milestones: {p.milestone_count}</Typography>
                      <Typography sx={{ fontFamily: M, fontSize: 9, color: DIM }}>Linked tickets: {p.linked_ticket_count}</Typography>
                      {p.late_items > 0 && <Typography sx={{ fontFamily: M, fontSize: 9, color: "#ff5a5f" }}>Late: {p.late_items}</Typography>}
                    </Box>
                  </Box>
                ))}
              </Box>
            ) : null}
          </>
        )
      case 2:
        return (
          <>
            <FilterBar total={total} onClear={clearFilters} onRefresh={fetchData}>
              <SmallField label="HR User ID" value={assignedUser} onChange={setAssignedUser} />
              <SmallField label="Team" value={assignedTeam} onChange={setAssignedTeam} />
              <FormControlLabel control={<Switch size="small" checked={showUnassigned} onChange={e => setShowUnassigned(e.target.checked)} />} label={<Typography sx={{ fontSize: 11, fontFamily: M }}>Unassigned only</Typography>} />
            </FilterBar>
            {extraData && (
              <Box sx={{ display: "flex", gap: 2, mb: 2 }}>
                <Chip label={`Overdue: ${extraData.overdue || 0}`} size="small" sx={{ bgcolor: "transparent", border: "1px solid #ff5a5f", color: "#ff5a5f", borderRadius: "3px", fontSize: 9 }} />
                <Chip label={`Waiting: ${extraData.waiting || 0}`} size="small" sx={{ bgcolor: "transparent", border: "1px solid #ff8a3d", color: "#ff8a3d", borderRadius: "3px", fontSize: 9 }} />
                {extraData.workload && Object.entries(extraData.workload).map(([k, v]: any) => (
                  <Chip key={k} label={`${k}: ${v}`} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${LINE2}`, borderRadius: "3px", fontSize: 9 }} />
                ))}
              </Box>
            )}
            <TicketTable tickets={tickets} />
          </>
        )
      case 3:
        return (
          <>
            <FilterBar total={total} onClear={clearFilters} onRefresh={fetchData}>
              <SmallSelect label="Status" value={taskStatus} onChange={setTaskStatus} options={[{ value: "TODO", label: "To Do" }, { value: "IN_PROGRESS", label: "In Progress" }, { value: "DONE", label: "Done" }, { value: "BLOCKED", label: "Blocked" }]} />
              <SmallField label="Owner ID" value={taskOwner} onChange={setTaskOwner} />
              <SmallSelect label="Priority" value={taskPriority} onChange={setTaskPriority} options={PRIORITIES} />
              <FormControlLabel control={<Switch size="small" checked={taskBlocked} onChange={e => setTaskBlocked(e.target.checked)} />} label={<Typography sx={{ fontSize: 11, fontFamily: M }}>Blocked only</Typography>} />
            </FilterBar>
            {extraData && Array.isArray(extraData) ? (
              <TableContainer component={Paper} sx={{ boxShadow: "none !important", border: "none !important", bgcolor: "transparent !important" }}>
                <Table size="small">
                  <TableHead><TableRow>
                    <TableCell>ID</TableCell><TableCell>Title</TableCell><TableCell>Status</TableCell>
                    <TableCell>Priority</TableCell><TableCell>Assignee</TableCell><TableCell>Project</TableCell>
                    <TableCell>Parent Ticket</TableCell>
                  </TableRow></TableHead>
                  <TableBody>
                    {extraData.length === 0 && <TableRow><TableCell colSpan={7}><Alert severity="info">No tasks found</Alert></TableCell></TableRow>}
                    {extraData.map((t: any) => (
                      <TableRow key={t.id}>
                        <TableCell><Typography sx={{ fontFamily: M, fontSize: 10 }}>{t.id}</Typography></TableCell>
                        <TableCell><Typography sx={{ fontSize: 13, fontWeight: 600, fontFamily: S }}>{t.title}</Typography></TableCell>
                        <TableCell><Chip label={t.status} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${LINE2}`, borderRadius: "3px", fontSize: 9 }} /></TableCell>
                        <TableCell><Chip label={t.priority} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${priorityColors[t.priority] || LINE2}`, color: priorityColors[t.priority] || DIM, borderRadius: "3px", fontSize: 9 }} /></TableCell>
                        <TableCell><Typography sx={{ fontSize: 11, color: DIM }}>{t.assignee_id || "—"}</Typography></TableCell>
                        <TableCell><Typography sx={{ fontSize: 11, color: DIM }}>{t.project_name || "—"}</Typography></TableCell>
                        <TableCell>{t.parent_ticket ? <Chip label={t.parent_ticket.id} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${LINE2}`, borderRadius: "3px", fontSize: 9 }} /> : "—"}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            ) : null}
          </>
        )
      case 4:
        return (
          <>
            <FilterBar total={total} onClear={clearFilters} onRefresh={fetchData}>
              <SmallSelect label="Date Field" value={dateField} onChange={setDateField} options={[{ value: "created_at", label: "Created" }, { value: "due_date", label: "Due Date" }, { value: "updated_at", label: "Updated" }]} />
              <SmallSelect label="Quick Range" value={quickRange} onChange={setQuickRange} options={[{ value: "today", label: "Today" }, { value: "week", label: "Past Week" }, { value: "month", label: "Past Month" }, { value: "quarter", label: "Past Quarter" }]} />
              <TextField label="Start Date" type="date" size="small" value={startDate} onChange={e => setStartDate(e.target.value)} sx={{ width: 160 }} InputLabelProps={{ shrink: true }} inputProps={{ style: { fontSize: 12 } }} />
              <TextField label="End Date" type="date" size="small" value={endDate} onChange={e => setEndDate(e.target.value)} sx={{ width: 160 }} InputLabelProps={{ shrink: true }} inputProps={{ style: { fontSize: 12 } }} />
            </FilterBar>
            <TicketTable tickets={tickets} />
          </>
        )
      case 5:
        return (
          <>
            <FilterBar total={total} onClear={clearFilters} onRefresh={fetchData}>
              <SmallSelect label="Category" value={spCategory} onChange={setSpCategory} options={CATEGORIES} />
              <SmallSelect label="Priority" value={spPriority} onChange={setSpPriority} options={PRIORITIES} />
              <SmallSelect label="Status" value={spStatus} onChange={setSpStatus} options={STATUSES} />
              <FormControlLabel control={<Switch size="small" checked={spOverdue} onChange={e => setSpOverdue(e.target.checked)} />} label={<Typography sx={{ fontSize: 11, fontFamily: M }}>Overdue</Typography>} />
              <FormControlLabel control={<Switch size="small" checked={spApproval} onChange={e => setSpApproval(e.target.checked)} />} label={<Typography sx={{ fontSize: 11, fontFamily: M }}>Approval Queue</Typography>} />
            </FilterBar>
            <TicketTable tickets={tickets} />
          </>
        )
      case 6:
        return (
          <>
            <FilterBar total={total} onClear={clearFilters} onRefresh={fetchData}>
              <SmallField label="Agent Name" value={agentName} onChange={setAgentName} />
              <FormControlLabel control={<Switch size="small" checked={agentFailed} onChange={e => setAgentFailed(e.target.checked)} />} label={<Typography sx={{ fontSize: 11, fontFamily: M }}>Failed only</Typography>} />
            </FilterBar>
            {extraData && Array.isArray(extraData) ? (
              <Box sx={{ display: "flex", flexDirection: "column", gap: 1 }}>
                {extraData.length === 0 && <Alert severity="info">No agent runs found</Alert>}
                {extraData.map((r: any) => (
                  <Box key={r.run_id} sx={{ p: 2, bgcolor: "#e8e5de", borderRadius: "3px", border: `1px solid ${LINE}`, borderLeft: r.stop_reason === "failed" ? "3px solid #ff5a5f" : `1px solid ${LINE}` }}>
                    <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 0.5 }}>
                      <Typography sx={{ fontFamily: M, fontSize: 10, letterSpacing: ".04em" }}>{r.run_id}</Typography>
                      <Box sx={{ display: "flex", gap: 0.5 }}>
                        <Chip label={r.status} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${LINE2}`, borderRadius: "3px", fontSize: 9 }} />
                        {r.stop_reason && <Chip label={r.stop_reason} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${r.stop_reason === "failed" ? "#ff5a5f" : LINE2}`, color: r.stop_reason === "failed" ? "#ff5a5f" : DIM, borderRadius: "3px", fontSize: 9 }} />}
                      </Box>
                    </Box>
                    <Box sx={{ display: "flex", gap: 2, mt: 0.5 }}>
                      <Typography sx={{ fontFamily: M, fontSize: 9, color: DIM }}>Ticket: {r.ticket_id || "—"}</Typography>
                      <Typography sx={{ fontFamily: M, fontSize: 9, color: DIM }}>Tokens: {r.total_tokens}</Typography>
                      <Typography sx={{ fontFamily: M, fontSize: 9, color: DIM }}>Cost: ${(r.estimated_cost || 0).toFixed(4)}</Typography>
                      <Typography sx={{ fontFamily: M, fontSize: 9, color: DIM }}>Steps: {r.step_count}</Typography>
                    </Box>
                    {r.agents_used?.length > 0 && (
                      <Box sx={{ display: "flex", gap: 0.5, mt: 0.5 }}>
                        {r.agents_used.map((a: string) => <Chip key={a} label={a} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${LINE}`, borderRadius: "3px", fontSize: 8, height: 18 }} />)}
                      </Box>
                    )}
                    {r.errors?.length > 0 && r.errors.map((e: string, i: number) => (
                      <Typography key={i} sx={{ fontSize: 10, color: "#ff5a5f", mt: 0.5 }}>{e}</Typography>
                    ))}
                  </Box>
                ))}
              </Box>
            ) : null}
          </>
        )
      case 7:
        return (
          <>
            <FilterBar total={total} onClear={clearFilters} onRefresh={fetchData}>
              <SmallField label="Search (ticket ID, name, keyword)" value={searchQuery} onChange={setSearchQuery} width={300} />
              <SmallSelect label="Sort By" value={searchSort} onChange={setSearchSort} options={[{ value: "created_at", label: "Created" }, { value: "updated_at", label: "Updated" }, { value: "priority", label: "Priority" }]} />
            </FilterBar>
            <TicketTable tickets={tickets} />
          </>
        )
      default:
        return null
    }
  }

  return (
    <Box sx={{ bgcolor: "#f5f3ef", border: `1px solid ${LINE2}`, borderRadius: "3px" }}>
      <Box sx={{ borderBottom: `1px solid ${LINE}` }}>
        <Tabs
          value={activeTab}
          onChange={(_e, v) => setActiveTab(v)}
          variant="scrollable"
          scrollButtons="auto"
          sx={{ minHeight: 40, "& .MuiTab-root": { minHeight: 40, py: 0.5 } }}
        >
          {tabLabels.map((t, i) => (
            <Tab key={i} label={t.label} icon={t.icon} iconPosition="start" sx={{ gap: 0.5 }} />
          ))}
        </Tabs>
      </Box>
      <Box sx={{ p: 2.5 }}>
        {loading ? (
          <Box sx={{ display: "flex", justifyContent: "center", py: 4 }}><CircularProgress size={20} /></Box>
        ) : (
          renderTabContent()
        )}
      </Box>
    </Box>
  )
}

export default ViewTabs
