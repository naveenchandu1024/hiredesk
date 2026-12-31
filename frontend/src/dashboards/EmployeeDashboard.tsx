import React, { useState, useEffect } from "react"
import { Box, Button, Card, CardContent, Container, Grid, Typography, AppBar, Toolbar, Alert, CircularProgress, Chip } from "@mui/material"
import { Logout, Add, SmartToy } from "@mui/icons-material"
import TicketForm from "../components/TicketForm"
import TicketList from "../components/TicketList"
import ChatBot from "../components/ChatBot"
import { fetchTickets, closeTicket, reopenTicket } from "../agents/agentEngine"

interface EmployeeDashboardProps {
  user: any
  employeeId?: string
  onLogout: () => void
}

const EmployeeDashboard: React.FC<EmployeeDashboardProps> = ({ user, employeeId: propEmployeeId, onLogout }) => {
  const employeeId = propEmployeeId || user?.id || user?.username || "emp001"
  const [tickets, setTickets] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)

  useEffect(() => { loadTickets() }, [employeeId])

  const loadTickets = async () => {
    setLoading(true)
    try {
      const data = await fetchTickets({ user_role: "employee", user_id: employeeId })
      setTickets(data)
    } catch {
      try {
        const all = JSON.parse(localStorage.getItem("tickets") || "[]")
        setTickets(Array.isArray(all) ? all.filter((t: any) => t?.employee_id === employeeId || t?.owner === employeeId) : [])
      } catch { setTickets([]) }
    } finally { setLoading(false) }
  }

  const handleTicketCreated = (ticket: any) => {
    setTickets(prev => [ticket, ...prev])
    setShowForm(false)
    loadTickets()
  }

  const handleTicketAction = async (action: string, ticketId: string) => {
    try {
      if (action === "close") await closeTicket(ticketId)
      else if (action === "reopen") await reopenTicket(ticketId)
    } catch {
      const all = JSON.parse(localStorage.getItem("tickets") || "[]")
      const idx = all.findIndex((t: any) => t.id === ticketId)
      if (idx !== -1) {
        if (action === "close") all[idx].status = "CLOSED"
        if (action === "reopen") all[idx].status = "REOPENED"
        all[idx].updated_at = new Date().toISOString()
        localStorage.setItem("tickets", JSON.stringify(all))
      }
    }
    loadTickets()
  }

  const openTickets = tickets.filter(t => !["CLOSED", "RESOLVED"].includes(t.status)).length
  const closedTickets = tickets.filter(t => ["CLOSED", "RESOLVED"].includes(t.status)).length
  const escalated = tickets.filter(t => t.status === "ESCALATED").length

  return (
    <Box sx={{ minHeight: "100vh", bgcolor: "#efece6" }}>
      <AppBar position="static" elevation={0} sx={{ bgcolor: "rgba(239,236,230,.92) !important", backdropFilter: "blur(8px)", borderBottom: "1px solid rgba(20,20,20,.09)" }}>
        <Toolbar sx={{ gap: 1.5 }}>
          <Typography sx={{ fontWeight: 800, fontSize: 18, color: "#141414", letterSpacing: "-.01em", fontFamily: "'Schibsted Grotesk', sans-serif" }}>HIREDESK</Typography>
          <Chip label="EMPLOYEE" size="small" sx={{ bgcolor: "transparent", border: "1px solid rgba(20,20,20,.18)", color: "#141414", borderRadius: "3px", fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, letterSpacing: ".05em" }} />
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
            { label: "Open", value: openTickets },
            { label: "Resolved", value: closedTickets },
            { label: "Escalated", value: escalated },
          ].map((stat) => (
            <Grid item xs={6} sm={3} key={stat.label}>
              <Card sx={{ bgcolor: "#f5f3ef !important", border: "1px solid rgba(20,20,20,.18) !important", borderRadius: "3px !important" }}>
                <CardContent sx={{ py: 2, px: 2.5, "&:last-child": { pb: 2 } }}>
                  <Typography sx={{ fontSize: 10, color: "rgba(20,20,20,.5)", fontFamily: "'IBM Plex Mono', monospace", textTransform: "uppercase", letterSpacing: ".05em" }}>{stat.label}</Typography>
                  <Typography sx={{ fontSize: 32, fontWeight: 800, color: "#141414", fontFamily: "'Schibsted Grotesk', sans-serif", letterSpacing: "-.02em" }}>{stat.value}</Typography>
                </CardContent>
              </Card>
            </Grid>
          ))}
        </Grid>

        {!showForm ? (
          <Card sx={{ mb: 3, bgcolor: "#f5f3ef !important", border: "1px solid rgba(20,20,20,.18) !important", borderRadius: "3px !important" }}>
            <CardContent sx={{ py: 2 }}>
              <Button variant="contained" startIcon={<Add />} onClick={() => setShowForm(true)}>
                Create New Ticket
              </Button>
            </CardContent>
          </Card>
        ) : (
          <Box sx={{ mb: 3 }}>
            <Box sx={{ display: "flex", justifyContent: "flex-end", mb: 1 }}>
              <Button size="small" onClick={() => setShowForm(false)} sx={{ color: "rgba(20,20,20,.5)", fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, textTransform: "uppercase" }}>Cancel</Button>
            </Box>
            <TicketForm onTicketCreated={handleTicketCreated} employeeId={employeeId} />
          </Box>
        )}

        <Card sx={{ bgcolor: "#f5f3ef !important", border: "1px solid rgba(20,20,20,.18) !important", borderRadius: "3px !important" }}>
          <CardContent>
            <Typography sx={{ mb: 2, fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, letterSpacing: ".05em", textTransform: "uppercase", color: "rgba(20,20,20,.5)" }}>
              My Tickets ({tickets.length})
            </Typography>
            {loading ? (
              <Box sx={{ display: "flex", justifyContent: "center", py: 3 }}><CircularProgress size={20} /></Box>
            ) : tickets.length > 0 ? (
              <TicketList tickets={tickets} onTicketAction={handleTicketAction} />
            ) : (
              <Alert severity="info">No tickets yet. Create one to see the AI agents in action!</Alert>
            )}
          </CardContent>
        </Card>
      </Container>

      <ChatBot onTicketCreated={loadTickets} />
    </Box>
  )
}

export default EmployeeDashboard
