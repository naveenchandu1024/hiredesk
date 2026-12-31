import React, { useState, useRef, useEffect } from "react"
import {
  Box, Typography, TextField, IconButton, Fab, Chip, CircularProgress,
  Dialog, DialogTitle, DialogContent, Button,
} from "@mui/material"
import { Send, Close, SmartToy, Person, MenuBook } from "@mui/icons-material"
import { handleChatMessage } from "../agents/agentEngine"
import type { TraceStep } from "../agents/agentEngine"

interface Message {
  id: string
  sender: "user" | "bot"
  text: string
  agentUsed?: string
  trace?: TraceStep[]
  timestamp: Date
}

const QUICK_REPLIES = [
  { label: "Salary", message: "I have a salary question" },
  { label: "Leave", message: "I want to request 2 days annual leave" },
  { label: "Access", message: "I have a system access issue" },
  { label: "Policy", message: "I have a policy question" },
  { label: "Benefits", message: "Tell me about my benefits" },
  { label: "Relocation", message: "I want to apply for relocation assistance" },
  { label: "Grievance", message: "I need to file a complaint" },
  { label: "Track", message: "Track my ticket status" },
]

const USER_MANUAL = [
  { title: "Getting Started", content: "Welcome to HireDesk AI! You can interact with our AI-powered HR system in two ways:\n\n1. Create tickets via the dashboard\n2. Chat with our AI assistant right here" },
  { title: "Quick Actions", content: "Use the quick action buttons below the chat to instantly ask about:\n- Salary & Payroll\n- Leave Balance\n- System Access\n- Company Policies\n- Benefits\n- Grievances\n- Ticket Tracking" },
  { title: "Track Tickets", content: "To track a ticket, simply paste the ticket ID (e.g., TK-M1XXXXX) into the chat.\n\nYou can also type \"track my tickets\" to see all your recent tickets." },
  { title: "How It Works", content: "Your query goes through our AI pipeline:\n\n1. Triage Orchestrator classifies your request\n2. Case Orchestrator assigns the right agent\n3. MCP Server verifies permissions\n4. Specialized Agent processes your request\n5. Decision Engine determines the outcome\n\nAll powered by Claude AI via Portkey Gateway for intelligent responses." },
  { title: "Tips", content: "- Be specific in your questions for better results\n- Include dates for leave requests\n- Mention system names for access issues\n- Reference policy sections if you know them\n- Use ticket IDs for instant status lookup" },
]

interface ChatBotProps {
  onTicketCreated?: () => void
}

const WELCOME_MSG: Message = {
  id: "welcome",
  sender: "bot",
  text: "Hello! I'm HireDesk AI, powered by Claude.\n\nHow can I help you today? Use the quick actions below or type your question.\n\nTip: Paste a ticket ID to track its status!",
  agentUsed: "system",
  timestamp: new Date(),
}

const ChatBot: React.FC<ChatBotProps> = ({ onTicketCreated }) => {
  const [open, setOpen] = useState(false)
  const [showManual, setShowManual] = useState(false)
  const [messages, setMessages] = useState<Message[]>([WELCOME_MSG])
  const [input, setInput] = useState("")
  const [loading, setLoading] = useState(false)
  const listRef = useRef<HTMLDivElement>(null)

  const getUserId = (): string => {
    try {
      const u = localStorage.getItem("user")
      return u ? JSON.parse(u).id || "emp001" : "emp001"
    } catch {
      return "emp001"
    }
  }

  const getChatKey = () => `hiredesk_chat_${getUserId()}`

  // Load persisted chat history on mount
  useEffect(() => {
    try {
      const saved = localStorage.getItem(getChatKey())
      if (saved) {
        const parsed: Message[] = JSON.parse(saved)
        if (Array.isArray(parsed) && parsed.length > 0) {
          setMessages(parsed.map(m => ({ ...m, timestamp: new Date(m.timestamp) })))
          return
        }
      }
    } catch { /* ignore parse errors */ }
    setMessages([WELCOME_MSG])
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Persist chat history whenever messages change (keep last 100)
  useEffect(() => {
    try {
      localStorage.setItem(getChatKey(), JSON.stringify(messages.slice(-100)))
    } catch { /* storage full or unavailable */ }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [messages])

  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight
    }
  }, [messages, loading])

  const sendMessage = async (text: string) => {
    if (!text.trim() || loading) return
    const userMsg: Message = {
      id: `u_${Date.now()}`,
      sender: "user",
      text: text.trim(),
      timestamp: new Date(),
    }
    setMessages((prev) => [...prev, userMsg])
    setInput("")
    setLoading(true)

    try {
      // Build history from existing messages (last 10 turns)
      const history = messages.slice(-10).map((m) => ({
        role: m.sender === "user" ? "user" as const : "assistant" as const,
        content: m.text,
      }))
      const result = await handleChatMessage(text.trim(), getUserId(), history)
      const botMsg: Message = {
        id: `b_${Date.now()}`,
        sender: "bot",
        text: result.reply,
        agentUsed: result.agentUsed,
        trace: result.trace,
        timestamp: new Date(),
      }
      setMessages((prev) => [...prev, botMsg])
      // Always refresh My Tickets after any bot reply — a ticket may have been created
      if (onTicketCreated) {
        onTicketCreated()
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: `e_${Date.now()}`,
          sender: "bot",
          text: "Sorry, something went wrong. Please try again.",
          agentUsed: "error",
          timestamp: new Date(),
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  if (!open) {
    return (
      <Fab
        onClick={() => setOpen(true)}
        aria-label="Open chat assistant"
        sx={{
          position: "fixed",
          bottom: 24,
          right: 24,
          width: 56,
          height: 56,
          bgcolor: "#141414",
          color: "#efece6",
          borderRadius: "3px",
          boxShadow: "none",
          border: "1px solid rgba(20,20,20,.55)",
          zIndex: 9999,
          "&::before": {
            content: "''",
            position: "absolute",
            inset: "-2px",
            padding: "2px",
            background: "linear-gradient(135deg, #ffb347, #ff8a3d 30%, #ff5a5f 60%, #ff3d8b)",
            WebkitMask: "linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0)",
            WebkitMaskComposite: "xor",
            maskComposite: "exclude",
            borderRadius: "3px",
            pointerEvents: "none",
          },
          "&:hover": { bgcolor: "rgba(20,20,20,.85)" },
        }}
      >
        <SmartToy sx={{ fontSize: 24 }} />
      </Fab>
    )
  }

  return (
    <>
      <Box
        sx={{
          position: "fixed",
          bottom: 24,
          right: 24,
          width: 400,
          height: 560,
          display: "flex",
          flexDirection: "column",
          borderRadius: "3px",
          overflow: "hidden",
          zIndex: 9999,
          bgcolor: "#efece6",
          border: "1px solid rgba(20,20,20,.18)",
          boxShadow: "0 8px 30px rgba(20,20,20,.12)",
          animation: "fadeIn 0.3s ease-out",
        }}
      >
        {/* Header */}
        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            px: 2,
            py: 1.5,
            bgcolor: "#141414",
          }}
        >
          <SmartToy sx={{ color: "#efece6", mr: 1, fontSize: 20 }} />
          <Box sx={{ flex: 1 }}>
            <Typography sx={{ fontWeight: 700, fontSize: 13, color: "#efece6", fontFamily: "'Schibsted Grotesk', sans-serif" }}>
              HireDesk AI
            </Typography>
            <Typography sx={{ fontSize: 9, color: "rgba(239,236,230,.5)", fontFamily: "'IBM Plex Mono', monospace", textTransform: "uppercase", letterSpacing: ".05em" }}>
              8 agents online · claude-powered
            </Typography>
          </Box>
          <IconButton size="small" onClick={() => setShowManual(true)} sx={{ color: "rgba(239,236,230,.6)", mr: 0.5 }} aria-label="User manual">
            <MenuBook sx={{ fontSize: 16 }} />
          </IconButton>
          <IconButton size="small" onClick={() => setOpen(false)} sx={{ color: "rgba(239,236,230,.6)" }} aria-label="Close chat">
            <Close sx={{ fontSize: 16 }} />
          </IconButton>
        </Box>

        {/* Messages */}
        <Box
          ref={listRef}
          sx={{
            flex: 1,
            overflowY: "auto",
            px: 1.5,
            py: 1,
            display: "flex",
            flexDirection: "column",
            gap: 1,
            bgcolor: "#efece6",
          }}
        >
          {messages.map((msg) => (
            <Box
              key={msg.id}
              sx={{
                display: "flex",
                flexDirection: "column",
                alignItems: msg.sender === "user" ? "flex-end" : "flex-start",
                animation: "fadeIn 0.25s ease-out",
              }}
            >
              <Box
                sx={{
                  display: "flex",
                  alignItems: "flex-end",
                  gap: 0.5,
                  flexDirection: msg.sender === "user" ? "row-reverse" : "row",
                }}
              >
                <Box
                  sx={{
                    width: 24,
                    height: 24,
                    borderRadius: "3px",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    flexShrink: 0,
                    bgcolor: msg.sender === "user" ? "#141414" : "#e8e5de",
                  }}
                >
                  {msg.sender === "user" ? (
                    <Person sx={{ fontSize: 14, color: "#efece6" }} />
                  ) : (
                    <SmartToy sx={{ fontSize: 14, color: "#141414" }} />
                  )}
                </Box>
                <Box
                  sx={{
                    maxWidth: "80%",
                    px: 1.5,
                    py: 1,
                    borderRadius: "3px",
                    bgcolor: msg.sender === "user" ? "#141414" : "#f5f3ef",
                    border: msg.sender === "user" ? "none" : "1px solid rgba(20,20,20,.09)",
                    whiteSpace: "pre-line",
                  }}
                >
                  <Typography sx={{
                    fontSize: 12.5,
                    lineHeight: 1.55,
                    color: msg.sender === "user" ? "#efece6" : "#141414",
                    fontFamily: "'Schibsted Grotesk', sans-serif",
                  }}>
                    {msg.text}
                  </Typography>
                </Box>
              </Box>
              {msg.sender === "bot" && msg.agentUsed && msg.agentUsed !== "system" && msg.agentUsed !== "greeting" && msg.agentUsed !== "error" && (
                <Typography
                  sx={{
                    fontSize: 9,
                    color: "rgba(20,20,20,.4)",
                    mt: 0.3,
                    ml: 3.5,
                    fontFamily: "'IBM Plex Mono', monospace",
                    textTransform: "uppercase",
                    letterSpacing: ".05em",
                  }}
                >
                  Handled by {msg.agentUsed} agent
                </Typography>
              )}
            </Box>
          ))}

          {loading && (
            <Box sx={{ display: "flex", alignItems: "center", gap: 1, ml: 1 }}>
              <CircularProgress size={12} sx={{ color: "#141414" }} />
              <Typography
                sx={{
                  fontSize: 10,
                  color: "rgba(20,20,20,.4)",
                  fontFamily: "'IBM Plex Mono', monospace",
                  textTransform: "uppercase",
                  letterSpacing: ".05em",
                  animation: "typing 1.2s infinite",
                }}
              >
                agents processing...
              </Typography>
            </Box>
          )}
        </Box>

        {/* Quick replies */}
        <Box
          sx={{
            display: "flex",
            flexWrap: "wrap",
            gap: 0.5,
            px: 1.5,
            py: 0.75,
            borderTop: "1px solid rgba(20,20,20,.09)",
            bgcolor: "#efece6",
          }}
        >
          {QUICK_REPLIES.map((qr) => (
            <Chip
              key={qr.label}
              label={qr.label}
              size="small"
              onClick={() => sendMessage(qr.message)}
              sx={{
                fontSize: 9,
                height: 24,
                bgcolor: "transparent",
                color: "rgba(20,20,20,.5)",
                border: "1px solid rgba(20,20,20,.18)",
                borderRadius: "3px",
                cursor: "pointer",
                fontFamily: "'IBM Plex Mono', monospace",
                textTransform: "uppercase",
                letterSpacing: ".04em",
                "&:hover": {
                  bgcolor: "rgba(20,20,20,.04)",
                  color: "#141414",
                  borderColor: "rgba(20,20,20,.35)",
                },
              }}
            />
          ))}
        </Box>

        {/* Input */}
        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            gap: 1,
            px: 1.5,
            py: 1,
            borderTop: "1px solid rgba(20,20,20,.09)",
            bgcolor: "#efece6",
          }}
        >
          <TextField
            fullWidth
            size="small"
            placeholder="Type your question or paste a ticket ID..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(input) } }}
            disabled={loading}
            inputProps={{ style: { color: "#141414", fontSize: 12, fontFamily: "'Schibsted Grotesk', sans-serif" } }}
            sx={{
              "& .MuiOutlinedInput-root": {
                bgcolor: "rgba(239,236,230,.6) !important",
                fontSize: 12,
                borderRadius: "3px !important",
                "& fieldset": { borderColor: "rgba(20,20,20,.18) !important" },
                "&:hover fieldset": { borderColor: "rgba(20,20,20,.35) !important" },
                "&.Mui-focused fieldset": { borderColor: "#141414 !important" },
              },
              "& .MuiInputBase-input::placeholder": { color: "rgba(20,20,20,.35)", opacity: 1 },
            }}
          />
          <IconButton
            onClick={() => sendMessage(input)}
            disabled={loading || !input.trim()}
            aria-label="Send message"
            sx={{
              bgcolor: "#141414",
              color: "#efece6",
              width: 34,
              height: 34,
              borderRadius: "3px",
              "&:hover": { bgcolor: "rgba(20,20,20,.85)" },
              "&.Mui-disabled": { bgcolor: "rgba(20,20,20,.08)", color: "rgba(20,20,20,.2)" },
            }}
          >
            <Send sx={{ fontSize: 16 }} />
          </IconButton>
        </Box>
      </Box>

      {/* User Manual Dialog */}
      <Dialog
        open={showManual}
        onClose={() => setShowManual(false)}
        maxWidth="sm"
        fullWidth
        PaperProps={{ sx: { borderRadius: "3px", border: "1px solid rgba(20,20,20,.18)", bgcolor: "#efece6" } }}
      >
        <DialogTitle sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", borderBottom: "1px solid rgba(20,20,20,.09)", pb: 1.5 }}>
          <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
            <MenuBook sx={{ color: "#141414", fontSize: 18 }} />
            <Typography sx={{ fontWeight: 700, fontSize: 14, fontFamily: "'Schibsted Grotesk', sans-serif" }}>User Guide</Typography>
          </Box>
          <IconButton onClick={() => setShowManual(false)} size="small"><Close sx={{ fontSize: 16 }} /></IconButton>
        </DialogTitle>
        <DialogContent sx={{ p: 3, bgcolor: "#efece6" }}>
          {USER_MANUAL.map((section, i) => (
            <Box key={i} sx={{ mb: 3 }}>
              <Typography sx={{ fontFamily: "'IBM Plex Mono', monospace", fontSize: 10, letterSpacing: ".05em", textTransform: "uppercase", color: "rgba(20,20,20,.5)", mb: 0.5 }}>
                {String(i + 1).padStart(2, '0')} · {section.title}
              </Typography>
              <Typography sx={{ fontSize: 13, color: "#141414", whiteSpace: "pre-line", lineHeight: 1.7, fontFamily: "'Schibsted Grotesk', sans-serif" }}>
                {section.content}
              </Typography>
            </Box>
          ))}
          <Button variant="contained" fullWidth onClick={() => setShowManual(false)} sx={{ mt: 1 }}>
            Close Guide
          </Button>
        </DialogContent>
      </Dialog>
    </>
  )
}

export default ChatBot
