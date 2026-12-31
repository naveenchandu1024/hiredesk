import React, { useState } from "react"
import { Box, Typography, Chip, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Paper, Button, Dialog, DialogTitle, DialogContent, IconButton } from "@mui/material"
import { Visibility, Close } from "@mui/icons-material"
import AgentTrace from "./AgentTrace"

interface TicketListProps {
  tickets: any[]
  onTicketAction: (action: string, ticketId: string) => void
  showActions?: boolean
}

const statusColors: Record<string, string> = {
  NEW: "#4a90d9", OPEN: "#4a90d9", TRIAGED: "#141414", IN_PROGRESS: "#ffb347",
  WAITING_APPROVAL: "#ff8a3d", RESOLVED: "#3d9970", CLOSED: "rgba(20,20,20,.3)",
  ESCALATED: "#ff5a5f", HUMAN_TAKEOVER: "#ff3d8b", REOPENED: "#4a90d9",
}

const priorityColors: Record<string, string> = {
  low: "rgba(20,20,20,.3)", medium: "#4a90d9", high: "#ff8a3d", urgent: "#ff5a5f",
}

const TicketList: React.FC<TicketListProps> = ({ tickets, onTicketAction, showActions = true }) => {
  const [selectedTicket, setSelectedTicket] = useState<any | null>(null)

  if (!tickets.length) {
    return <Box sx={{ p: 3, textAlign: "center" }}><Typography variant="body2" sx={{ color: "rgba(20,20,20,.5)", fontFamily: "'IBM Plex Mono', monospace", fontSize: 11, textTransform: "uppercase", letterSpacing: ".05em" }}>No tickets found</Typography></Box>
  }

  return (
    <>
      <TableContainer component={Paper} sx={{ boxShadow: "none !important", border: "none !important", bgcolor: "transparent !important" }}>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>ID</TableCell>
              <TableCell>Title</TableCell>
              <TableCell>Category</TableCell>
              <TableCell>Priority</TableCell>
              <TableCell>Status</TableCell>
              <TableCell>Agent</TableCell>
              {showActions && <TableCell align="right">Actions</TableCell>}
            </TableRow>
          </TableHead>
          <TableBody>
            {tickets.map((ticket) => (
              <TableRow key={ticket.id} sx={{ cursor: "pointer", "&:hover": { bgcolor: "rgba(20,20,20,.02) !important" } }} onClick={() => setSelectedTicket(ticket)}>
                <TableCell><Typography sx={{ fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, color: "#141414", letterSpacing: ".04em" }}>{ticket.id}</Typography></TableCell>
                <TableCell><Typography sx={{ fontSize: 13, fontWeight: 600, color: "#141414", fontFamily: "'Schibsted Grotesk', sans-serif" }}>{ticket.title}</Typography></TableCell>
                <TableCell><Chip label={ticket.category} size="small" sx={{ bgcolor: "transparent", border: "1px solid rgba(20,20,20,.18)", color: "#141414", borderRadius: "3px", fontSize: 9 }} /></TableCell>
                <TableCell><Chip label={ticket.priority} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${priorityColors[ticket.priority] || "rgba(20,20,20,.18)"}`, color: priorityColors[ticket.priority] || "rgba(20,20,20,.5)", borderRadius: "3px", fontSize: 9 }} /></TableCell>
                <TableCell><Chip label={ticket.status} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${statusColors[ticket.status] || "rgba(20,20,20,.18)"}`, color: statusColors[ticket.status] || "rgba(20,20,20,.5)", borderRadius: "3px", fontSize: 9 }} /></TableCell>
                <TableCell>
                  {ticket.agent_result ? (
                    <Chip label={`${ticket.agent_result.caseResult?.assignedAgent || "AI"}`} size="small" sx={{ bgcolor: "transparent", border: "1px solid rgba(20,20,20,.18)", color: "rgba(20,20,20,.5)", borderRadius: "3px", fontSize: 9 }} />
                  ) : <Typography sx={{ fontSize: 11, color: "rgba(20,20,20,.16)" }}>—</Typography>}
                </TableCell>
                {showActions && (
                  <TableCell align="right">
                    <Button size="small" startIcon={<Visibility sx={{ fontSize: 12 }} />} onClick={(e) => { e.stopPropagation(); setSelectedTicket(ticket) }}
                      sx={{ color: "#141414", fontSize: 10, fontFamily: "'IBM Plex Mono', monospace", textTransform: "uppercase", letterSpacing: ".05em" }}>View</Button>
                  </TableCell>
                )}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>

      <Dialog open={!!selectedTicket} onClose={() => setSelectedTicket(null)} maxWidth="md" fullWidth
        PaperProps={{ sx: { bgcolor: "#f5f3ef !important", border: "1px solid rgba(20,20,20,.18) !important", borderRadius: "3px !important" } }}>
        {selectedTicket && (
          <>
            <DialogTitle sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", borderBottom: "1px solid rgba(20,20,20,.09)", py: 1.5 }}>
              <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
                <Typography sx={{ color: "#141414", fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, letterSpacing: ".05em", textTransform: "uppercase" }}>{selectedTicket.id}</Typography>
                <Typography sx={{ fontWeight: 700, fontSize: 15, color: "#141414", fontFamily: "'Schibsted Grotesk', sans-serif" }}>{selectedTicket.title}</Typography>
              </Box>
              <IconButton onClick={() => setSelectedTicket(null)} sx={{ color: "rgba(20,20,20,.5)" }}><Close /></IconButton>
            </DialogTitle>
            <DialogContent sx={{ p: 3, mt: 1 }}>
              <Box sx={{ display: "flex", gap: 1, mb: 2, flexWrap: "wrap" }}>
                <Chip label={selectedTicket.category} size="small" sx={{ bgcolor: "transparent", border: "1px solid rgba(20,20,20,.18)", color: "#141414", borderRadius: "3px" }} />
                <Chip label={selectedTicket.priority} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${priorityColors[selectedTicket.priority]}`, color: priorityColors[selectedTicket.priority], borderRadius: "3px" }} />
                <Chip label={selectedTicket.status} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${statusColors[selectedTicket.status]}`, color: statusColors[selectedTicket.status], borderRadius: "3px" }} />
              </Box>
              {selectedTicket.description && (
                <Box sx={{ mb: 2, p: 2, bgcolor: "#e8e5de", borderRadius: "3px", border: "1px solid rgba(20,20,20,.09)" }}>
                  <Typography variant="body2" sx={{ fontSize: 13, color: "#141414", fontFamily: "'Schibsted Grotesk', sans-serif" }}>{selectedTicket.description}</Typography>
                </Box>
              )}
              {selectedTicket.agent_result?.trace && (
                <Box sx={{ mt: 2 }}>
                  <Typography sx={{ fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, color: "rgba(20,20,20,.5)", mb: 1, letterSpacing: ".05em", textTransform: "uppercase" }}>Agent Pipeline Trace</Typography>
                  <AgentTrace trace={selectedTicket.agent_result.trace} />
                </Box>
              )}
              {selectedTicket.agent_result?.subagentResult && (
                <Box sx={{ mt: 2, p: 2, bgcolor: "#e8e5de", borderRadius: "3px", borderLeft: "2px solid #3d9970" }}>
                  <Typography sx={{ fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, color: "#3d9970", mb: 1, letterSpacing: ".05em", textTransform: "uppercase" }}>Agent Response</Typography>
                  <Typography variant="body2" sx={{ whiteSpace: "pre-wrap", fontSize: 13, color: "#141414", fontFamily: "'Schibsted Grotesk', sans-serif" }}>{selectedTicket.agent_result.subagentResult.response}</Typography>
                </Box>
              )}
              {showActions && (
                <Box sx={{ mt: 2, display: "flex", gap: 1 }}>
                  {!["CLOSED", "RESOLVED"].includes(selectedTicket.status) && (
                    <Button variant="outlined" size="small" onClick={() => { onTicketAction("close", selectedTicket.id); setSelectedTicket(null) }}
                      sx={{ borderColor: "rgba(20,20,20,.18) !important", color: "#141414 !important", fontSize: 10, borderRadius: "3px !important" }}>Close</Button>
                  )}
                  {["CLOSED", "RESOLVED"].includes(selectedTicket.status) && (
                    <Button variant="outlined" size="small" onClick={() => { onTicketAction("reopen", selectedTicket.id); setSelectedTicket(null) }}
                      sx={{ borderColor: "rgba(20,20,20,.18) !important", color: "#141414 !important", fontSize: 10, borderRadius: "3px !important" }}>Reopen</Button>
                  )}
                  {selectedTicket.status === "WAITING_APPROVAL" && (
                    <>
                      <Button variant="contained" size="small" onClick={() => { onTicketAction("approve", selectedTicket.id); setSelectedTicket(null) }} sx={{ fontSize: 10 }}>Approve</Button>
                      <Button variant="outlined" size="small" onClick={() => { onTicketAction("reject", selectedTicket.id); setSelectedTicket(null) }}
                        sx={{ borderColor: "#ff5a5f !important", color: "#ff5a5f !important", fontSize: 10, borderRadius: "3px !important" }}>Reject</Button>
                    </>
                  )}
                </Box>
              )}
            </DialogContent>
          </>
        )}
      </Dialog>
    </>
  )
}

export default TicketList
