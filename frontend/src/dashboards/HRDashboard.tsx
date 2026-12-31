import React, { useState, useEffect } from "react"
import { Box, Button, Card, CardContent, Container, Grid, Typography, AppBar, Toolbar, Alert, CircularProgress, Chip, Tab, Tabs } from "@mui/material"
import { Logout, Warning } from "@mui/icons-material"
import TicketList from "../components/TicketList"
import ChatBot from "../components/ChatBot"
import { fetchTickets, closeTicket, reopenTicket, fetchApprovals, decideApproval } from "../agents/agentEngine"

interface HRDashboardProps {
  user: any
  onLogout: () => void
}

const HRDashboard: React.FC<HRDashboardProps> = ({ user, onLogout }) => {
  const [tickets, setTickets] = useState<any[]>([])
  const [approvals, setApprovals] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [tabValue, setTabValue] = useState(0)

  const userId = user.id || user.username

  useEffect(() => { loadAll() }, [])

  const loadAll = async () => {
    setLoading(true)
    await Promise.all([loadTickets(), loadApprovals()])
    setLoading(false)
  }

  const loadTickets = async () => {
    try {
      const data = await fetchTickets({ user_role: "hr", user_id: userId })
      setTickets(data)
    } catch {
      setTickets([])
    }
  }

  const loadApprovals = async () => {
    try {
      const data = await fetchApprovals({ approver_id: userId, status: "PENDING" })
      setApprovals(Array.isArray(data) ? data : [])
    } catch {
      setApprovals([])
    }
  }

  const handleTicketAction = async (action: string, ticketId: string) => {
    try {
      if (action === "close") await closeTicket(ticketId)
      else if (action === "reopen") await reopenTicket(ticketId)
    } catch { /* ignore */ }
    loadTickets()
  }

  const handleDecide = async (approvalId: number, action: "APPROVE" | "REJECT") => {
    try {
      await decideApproval(approvalId, action, userId)
      await loadAll()
    } catch { /* ignore */ }
  }

  const openTickets = tickets.filter(t => !["CLOSED", "RESOLVED"].includes(t.status))
  const escalated = tickets.filter(t => ["ESCALATED", "HUMAN_TAKEOVER"].includes(t.status))
  const waitingApproval = tickets.filter(t => t.status === "WAITING_APPROVAL")
  const resolved = tickets.filter(t => ["CLOSED", "RESOLVED"].includes(t.status))

  const categories = ["salary", "leave", "policy", "access", "benefits", "onboarding", "compliance", "grievance"]
  const catCounts: Record<string, number> = {}
  categories.forEach(c => { catCounts[c] = tickets.filter(t => t.category === c).length })

  return (
    <Box sx={{ minHeight: "100vh", bgcolor: "#efece6" }}>
      <AppBar position="static" elevation={0} sx={{ bgcolor: "rgba(239,236,230,.92) !important", backdropFilter: "blur(8px)", borderBottom: "1px solid rgba(20,20,20,.09)" }}>
        <Toolbar sx={{ gap: 1.5 }}>
          <Typography sx={{ fontWeight: 800, fontSize: 18, color: "#141414", letterSpacing: "-.01em", fontFamily: "'Schibsted Grotesk', sans-serif" }}>HIREDESK</Typography>
          <Chip label="HR OFFICER" size="small" sx={{ bgcolor: "transparent", border: "1px solid rgba(20,20,20,.18)", color: "#141414", borderRadius: "3px", fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, letterSpacing: ".05em" }} />
          <Box sx={{ flex: 1 }} />
          <Box sx={{ textAlign: "right", mr: 1 }}>
            <Typography sx={{ fontSize: 13, fontWeight: 600, color: "#141414" }}>{user.name}</Typography>
            <Typography sx={{ fontSize: 10, color: "rgba(20,20,20,.5)", fontFamily: "'IBM Plex Mono', monospace", textTransform: "uppercase", letterSpacing: ".05em" }}>{user.department}</Typography>
          </Box>
          <Button onClick={onLogout} endIcon={<Logout sx={{ fontSize: 14 }} />} sx={{ color: "#141414", fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, textTransform: "uppercase", letterSpacing: ".05em" }}>Logout</Button>
        </Toolbar>
      </AppBar>

      <Container maxWidth="lg" sx={{ py: 3 }}>
        <Grid container spacing={2} sx={{ mb: 3 }}>
          {[
            { label: "Total Tickets", value: tickets.length },
            { label: "Open", value: openTickets.length },
            { label: "Escalated", value: escalated.length },
            { label: "Approvals", value: waitingApproval.length },
            { label: "Resolved", value: resolved.length },
          ].map((stat) => (
            <Grid size={{ xs: 6, sm: 4, md: "auto" }} key={stat.label}>
              <Card sx={{ bgcolor: "#f5f3ef !important", border: "1px solid rgba(20,20,20,.18) !important", borderRadius: "3px !important" }}>
                <CardContent sx={{ py: 2, px: 2.5, "&:last-child": { pb: 2 } }}>
                  <Typography sx={{ fontSize: 10, color: "rgba(20,20,20,.5)", fontFamily: "'IBM Plex Mono', monospace", textTransform: "uppercase", letterSpacing: ".05em" }}>{stat.label}</Typography>
                  <Typography sx={{ fontSize: 32, fontWeight: 800, color: "#141414", fontFamily: "'Schibsted Grotesk', sans-serif", letterSpacing: "-.02em" }}>{stat.value}</Typography>
                </CardContent>
              </Card>
            </Grid>
          ))}
        </Grid>

        <Card sx={{ mb: 3, bgcolor: "#f5f3ef !important", border: "1px solid rgba(20,20,20,.18) !important", borderRadius: "3px !important" }}>
          <CardContent>
            <Typography sx={{ mb: 2, fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, letterSpacing: ".05em", textTransform: "uppercase", color: "rgba(20,20,20,.5)" }}>Category Breakdown</Typography>
            <Box sx={{ display: "flex", gap: 1, flexWrap: "wrap" }}>
              {categories.map(c => (
                <Chip key={c} label={`${c} (${catCounts[c]})`} size="small"
                  sx={{ bgcolor: "transparent", color: catCounts[c] > 0 ? "#141414" : "rgba(20,20,20,.3)", border: "1px solid rgba(20,20,20,.18)", borderRadius: "3px", fontSize: 10 }} />
              ))}
            </Box>
          </CardContent>
        </Card>

        {escalated.length > 0 && (
          <Card sx={{ mb: 3, bgcolor: "#f5f3ef !important", border: "1px solid rgba(20,20,20,.18) !important", borderRadius: "3px !important", borderLeft: "3px solid #ff5a5f !important" }}>
            <CardContent>
              <Typography sx={{ mb: 2, fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, letterSpacing: ".05em", textTransform: "uppercase", color: "#ff5a5f", display: "flex", alignItems: "center", gap: 1 }}>
                <Warning sx={{ fontSize: 14 }} /> Escalated Cases — Requires Attention ({escalated.length})
              </Typography>
              <TicketList tickets={escalated} onTicketAction={handleTicketAction} />
            </CardContent>
          </Card>
        )}

        {approvals.length > 0 && (
          <Card sx={{ mb: 3, bgcolor: "#f5f3ef !important", border: "1px solid rgba(20,20,20,.18) !important", borderRadius: "3px !important", borderLeft: "3px solid #ffb347 !important" }}>
            <CardContent>
              <Typography sx={{ mb: 2, fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, letterSpacing: ".05em", textTransform: "uppercase", color: "rgba(20,20,20,.5)" }}>
                Your Approval Queue ({approvals.length})
              </Typography>
              {approvals.map((a: any) => (
                <Box key={a.id} sx={{ display: "flex", alignItems: "center", gap: 2, py: 1, borderBottom: "1px solid rgba(20,20,20,.06)" }}>
                  <Typography sx={{ fontFamily: "'IBM Plex Mono', monospace", fontSize: 11, minWidth: 60 }}>#{a.id}</Typography>
                  <Typography sx={{ fontSize: 12, flex: 1 }}>{a.reason}</Typography>
                  <Typography sx={{ fontFamily: "'IBM Plex Mono', monospace", fontSize: 11, color: "rgba(20,20,20,.5)" }}>{a.ticket_id}</Typography>
                  <Button size="small" variant="contained" onClick={() => handleDecide(a.id, "APPROVE")}
                    sx={{ bgcolor: "#3d9970 !important", color: "#efece6 !important", fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, textTransform: "uppercase" }}>
                    Approve
                  </Button>
                  <Button size="small" variant="outlined" onClick={() => handleDecide(a.id, "REJECT")}
                    sx={{ borderColor: "rgba(20,20,20,.18) !important", color: "#ff5a5f !important", fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, textTransform: "uppercase" }}>
                    Reject
                  </Button>
                </Box>
              ))}
            </CardContent>
          </Card>
        )}

        <Card sx={{ bgcolor: "#f5f3ef !important", border: "1px solid rgba(20,20,20,.18) !important", borderRadius: "3px !important" }}>
          <Box sx={{ borderBottom: "1px solid rgba(20,20,20,.09)" }}>
            <Tabs value={tabValue} onChange={(_e, v) => setTabValue(v)}>
              <Tab label={`All (${tickets.length})`} />
              <Tab label={`Open (${openTickets.length})`} />
              <Tab label={`Approvals (${waitingApproval.length})`} />
              <Tab label={`Escalated (${escalated.length})`} />
            </Tabs>
          </Box>
          <CardContent>
            {loading ? (
              <Box sx={{ display: "flex", justifyContent: "center", py: 3 }}><CircularProgress size={20} /></Box>
            ) : (
              <>
                {tabValue === 0 && <TicketList tickets={tickets} onTicketAction={handleTicketAction} />}
                {tabValue === 1 && <TicketList tickets={openTickets} onTicketAction={handleTicketAction} />}
                {tabValue === 2 && <TicketList tickets={waitingApproval} onTicketAction={handleTicketAction} />}
                {tabValue === 3 && <TicketList tickets={escalated} onTicketAction={handleTicketAction} />}
              </>
            )}
          </CardContent>
        </Card>
      </Container>

      <ChatBot />
    </Box>
  )
}

export default HRDashboard
