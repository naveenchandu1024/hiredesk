import React, { useState } from "react"
import { Box, Typography, TextField, Button, Select, MenuItem, Card, CardContent, Grid, FormControl, InputLabel, Alert, CircularProgress, Chip } from "@mui/material"
import { SendOutlined, CheckCircle, SmartToy } from "@mui/icons-material"
import { runAgentPipeline, Ticket, AgentPipelineResult } from "../agents/agentEngine"
import AgentTrace from "./AgentTrace"

interface TicketFormProps {
  onTicketCreated: (ticket: any) => void
  employeeId?: string
}

const TicketForm: React.FC<TicketFormProps> = ({ onTicketCreated, employeeId: propEmployeeId }) => {
  const [title, setTitle] = useState("")
  const [description, setDescription] = useState("")
  const [category, setCategory] = useState("salary")
  const [priority, setPriority] = useState("medium")
  const effectiveEmployeeId = propEmployeeId || "emp001"
  const [loading, setLoading] = useState(false)
  const [processing, setProcessing] = useState(false)
  const [error, setError] = useState("")
  const [success, setSuccess] = useState(false)
  const [agentResult, setAgentResult] = useState<AgentPipelineResult | null>(null)

  const categories = [
    { value: "salary", label: "Salary & Compensation" },
    { value: "leave", label: "Leave & Time Off" },
    { value: "policy", label: "Policy & Procedures" },
    { value: "access", label: "System Access" },
    { value: "benefits", label: "Benefits & Insurance" },
    { value: "onboarding", label: "Onboarding" },
    { value: "compliance", label: "Compliance" },
    { value: "grievance", label: "Grievance" },
    { value: "relocation", label: "Relocation & Transfer" },
  ]

  const priorities = [
    { value: "low", label: "Low" },
    { value: "medium", label: "Medium" },
    { value: "high", label: "High" },
    { value: "urgent", label: "Urgent" },
  ]

  const handleCreate = async () => {
    if (!title.trim()) { setError("Title is required"); return }

    setLoading(true)
    setProcessing(true)
    setError("")
    setSuccess(false)
    setAgentResult(null)

    try {
      const newTicket: Ticket = {
        id: `TK-${Date.now().toString(36).toUpperCase()}`,
        title: title.trim(),
        description: description.trim() || "",
        category,
        priority,
        employee_id: effectiveEmployeeId,
        status: "NEW",
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      }

      const result = await runAgentPipeline(newTicket)
      setAgentResult(result)

      const statusMap = { resolved: "RESOLVED", needs_approval: "WAITING_APPROVAL", escalated_to_hr: "ESCALATED", pending: "IN_PROGRESS" }
      newTicket.status = statusMap[result.decision] || "IN_PROGRESS"
      newTicket.category = result.triageResult.category
      newTicket.priority = result.triageResult.priority
      newTicket.agent_result = result

      const existing = JSON.parse(localStorage.getItem("tickets") || "[]")
      existing.push(newTicket)
      localStorage.setItem("tickets", JSON.stringify(existing))

      onTicketCreated(newTicket)
      setTitle("")
      setDescription("")
      setCategory("salary")
      setPriority("medium")
      setSuccess(true)
      setProcessing(false)
      setTimeout(() => setSuccess(false), 5000)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create ticket")
      setProcessing(false)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Box>
      <Card sx={{ mb: 3, bgcolor: "#f5f3ef !important", border: "1px solid rgba(20,20,20,.18) !important", borderTop: "2px solid #141414 !important", borderRadius: "3px !important" }}>
        <CardContent sx={{ p: 3 }}>
          <Typography variant="h6" sx={{ mb: 3, fontWeight: 600, fontSize: 11, display: "flex", alignItems: "center", gap: 1.5, color: "#141414", fontFamily: "'IBM Plex Mono', monospace", textTransform: "uppercase", letterSpacing: ".05em" }}>
            Raise New Ticket
            <Chip label="AI-Powered" size="small" sx={{
              background: "linear-gradient(135deg, #ffb347, #ff8a3d 30%, #ff5a5f 60%, #ff3d8b)",
              color: "#fff", fontWeight: 600, fontSize: 9, borderRadius: "3px",
            }} />
          </Typography>

          {error && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError("")}>{error}</Alert>}
          {success && <Alert severity="success" sx={{ mb: 2 }} icon={<CheckCircle />}>Ticket created and processed by AI agents</Alert>}

          <Grid container spacing={2}>
            <Grid item xs={12}>
              <TextField label="Ticket Title" value={title} onChange={(e) => setTitle(e.target.value)} fullWidth required placeholder="Describe your issue briefly..." />
            </Grid>
            <Grid item xs={12}>
              <TextField label="Description" value={description} onChange={(e) => setDescription(e.target.value)} fullWidth multiline rows={3} placeholder="Provide details about your request..." />
            </Grid>
            <Grid item xs={12} sm={6}>
              <FormControl fullWidth>
                <InputLabel>Category</InputLabel>
                <Select label="Category" value={category} onChange={(e) => setCategory(e.target.value as string)}>
                  {categories.map((c) => <MenuItem key={c.value} value={c.value}>{c.label}</MenuItem>)}
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} sm={6}>
              <FormControl fullWidth>
                <InputLabel>Priority</InputLabel>
                <Select label="Priority" value={priority} onChange={(e) => setPriority(e.target.value as string)}>
                  {priorities.map((p) => <MenuItem key={p.value} value={p.value}>{p.label}</MenuItem>)}
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12}>
              <Button variant="contained" fullWidth onClick={handleCreate} disabled={loading}
                endIcon={loading ? <CircularProgress size={18} color="inherit" /> : <SendOutlined />}
                sx={{ py: 1.5 }}>
                {loading ? "AI Agents Processing..." : "Submit Ticket"}
              </Button>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {(processing || agentResult) && agentResult && (
        <Card sx={{ mb: 3, bgcolor: "#f5f3ef !important", border: "1px solid rgba(20,20,20,.18) !important", borderRadius: "3px !important" }}>
          <CardContent>
            <Box sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", mb: 2 }}>
              <Typography sx={{ fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, letterSpacing: ".05em", textTransform: "uppercase", color: "rgba(20,20,20,.5)" }}>
                Agent Pipeline Trace
              </Typography>
              <Chip label={`Run: ${agentResult.runId}`} size="small" sx={{ bgcolor: "transparent", border: "1px solid rgba(20,20,20,.09)", color: "rgba(20,20,20,.5)", borderRadius: "3px", fontSize: 9 }} />
            </Box>
            <AgentTrace trace={agentResult.trace} />

            <Box sx={{ mt: 2, p: 2, bgcolor: "#e8e5de", borderRadius: "3px", borderLeft: "2px solid #3d9970" }}>
              <Typography sx={{ fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, color: "#3d9970", mb: 1, letterSpacing: ".05em", textTransform: "uppercase" }}>
                Agent Response
              </Typography>
              <Typography variant="body2" sx={{ color: "#141414", whiteSpace: "pre-wrap", fontSize: 13, fontFamily: "'Schibsted Grotesk', sans-serif" }}>
                {agentResult.subagentResult.response}
              </Typography>
              <Box sx={{ mt: 1.5, display: "flex", gap: 1, flexWrap: "wrap" }}>
                <Chip label={`Decision: ${agentResult.decision.replace(/_/g, " ").toUpperCase()}`} size="small"
                  sx={{
                    bgcolor: "transparent", borderRadius: "3px", fontSize: 9,
                    border: `1px solid ${agentResult.decision === "resolved" ? "#3d9970" : "#ff8a3d"}`,
                    color: agentResult.decision === "resolved" ? "#3d9970" : "#ff8a3d",
                  }} />
                <Chip label={`${agentResult.totalTokens} tokens`} size="small" sx={{ bgcolor: "transparent", border: "1px solid rgba(20,20,20,.09)", color: "rgba(20,20,20,.5)", borderRadius: "3px", fontSize: 9 }} />
                <Chip label={`$${agentResult.estimatedCost.toFixed(4)}`} size="small" sx={{ bgcolor: "transparent", border: "1px solid rgba(20,20,20,.09)", color: "rgba(20,20,20,.5)", borderRadius: "3px", fontSize: 9 }} />
                <Chip label={`${agentResult.processingTimeMs}ms`} size="small" sx={{ bgcolor: "transparent", border: "1px solid rgba(20,20,20,.09)", color: "rgba(20,20,20,.5)", borderRadius: "3px", fontSize: 9 }} />
              </Box>
            </Box>
          </CardContent>
        </Card>
      )}
    </Box>
  )
}

export default TicketForm
