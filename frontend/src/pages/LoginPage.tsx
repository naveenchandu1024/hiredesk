import React, { useState } from "react"
import {
  Box, Button, Card, CardContent, TextField, Alert,
  CircularProgress, Grid, Typography, Paper, Chip, Divider,
  IconButton, useMediaQuery,
} from "@mui/material"
import {
  LoginOutlined, Person, Security, SmartToy, Home, Info, MenuBook,
  Psychology, AccountTree, Speed, Shield, CheckCircle, ArrowForward,
  Visibility, VisibilityOff, PersonAdd, LockReset, ArrowBack, Email,
} from "@mui/icons-material"

interface LoginPageProps {
  onLoginSuccess: (user: any) => void
}

type NavTab = "home" | "about" | "manual" | "agents"
type AuthMode = "signin" | "register" | "forgot"

const M = "var(--mono)"
const S = "var(--sans)"
const BG = "#efece6"
const TXT = "#141414"
const DIM = "rgba(20,20,20,.5)"
const FAINT = "rgba(20,20,20,.16)"
const LINE = "rgba(20,20,20,.09)"
const LINE2 = "rgba(20,20,20,.18)"
const RAINBOW = "linear-gradient(135deg, #ffb347, #ff8a3d 30%, #ff5a5f 60%, #ff3d8b)"

const LoginPage: React.FC<LoginPageProps> = ({ onLoginSuccess }) => {
  const [activeTab, setActiveTab] = useState<NavTab>("home")
  const [selectedRole, setSelectedRole] = useState<string>("")
  const [authMode, setAuthMode] = useState<AuthMode>("signin")

  // Sign In
  const [username, setUsername] = useState("")
  const [password, setPassword] = useState("")
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")
  const [success, setSuccess] = useState("")

  // Register
  const [regFullName, setRegFullName] = useState("")
  const [regUsername, setRegUsername] = useState("")
  const [regEmail, setRegEmail] = useState("")
  const [regPassword, setRegPassword] = useState("")
  const [regConfirm, setRegConfirm] = useState("")

  // Forgot
  const [forgotInput, setForgotInput] = useState("")
  const [tempPassword, setTempPassword] = useState("")
  const isMobile = useMediaQuery("(max-width:768px)")

  const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000"

  const roles = [
    { id: "employee", name: "Employee", icon: "👤", description: "Create & track tickets", user: "emp001" },
    { id: "manager", name: "Manager", icon: "👨‍💼", description: "Team approvals", user: "mgr001" },
    { id: "hr", name: "HR Officer", icon: "👔", description: "Full management", user: "hr001" },
    { id: "payroll", name: "Payroll", icon: "💰", description: "Salary requests", user: "payroll001" },
    { id: "admin", name: "Admin", icon: "🔑", description: "System control", user: "admin001" },
  ]

  const handleSelectRole = (roleId: string) => {
    const role = roles.find(r => r.id === roleId)
    if (!role) return
    setSelectedRole(roleId)
    setUsername(role.user)
    setPassword("demo123")
    setError("")
    setSuccess("")
    setAuthMode("signin")
  }

  const handleLogin = async () => {
    if (!username.trim() || !password.trim()) { setError("Username and password required"); return }
    setLoading(true); setError(""); setSuccess("")
    try {
      const res = await fetch(`${API_URL}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: username.trim().toLowerCase(), password: password.trim() }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || "Login failed")
      localStorage.setItem("user", JSON.stringify(data.user))
      localStorage.setItem("token", data.token)
      localStorage.setItem("permissions", JSON.stringify(data.permissions || {}))
      onLoginSuccess(data.user)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed")
    } finally {
      setLoading(false)
    }
  }

  const handleRegister = async () => {
    if (!regFullName.trim() || !regUsername.trim() || !regEmail.trim() || !regPassword) {
      setError("All fields are required"); return
    }
    if (regPassword.length < 6) { setError("Password must be at least 6 characters"); return }
    if (regPassword !== regConfirm) { setError("Passwords do not match"); return }
    setLoading(true); setError(""); setSuccess("")
    try {
      const res = await fetch(`${API_URL}/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: regUsername.trim().toLowerCase(),
          email: regEmail.trim().toLowerCase(),
          password: regPassword,
          full_name: regFullName.trim(),
        }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || "Registration failed")
      localStorage.setItem("user", JSON.stringify(data.user))
      localStorage.setItem("token", data.token)
      localStorage.setItem("permissions", JSON.stringify(data.permissions || {}))
      onLoginSuccess(data.user)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed")
    } finally {
      setLoading(false)
    }
  }

  const handleForgotPassword = async () => {
    if (!forgotInput.trim()) { setError("Enter your username or email"); return }
    setLoading(true); setError(""); setSuccess(""); setTempPassword("")
    try {
      const res = await fetch(`${API_URL}/auth/forgot-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username_or_email: forgotInput.trim().toLowerCase() }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || "Request failed")
      setTempPassword(data.temp_password)
      setSuccess(`Temporary password generated for ${data.username}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed")
    } finally {
      setLoading(false)
    }
  }

  const switchMode = (mode: AuthMode) => {
    setAuthMode(mode)
    setError("")
    setSuccess("")
    setTempPassword("")
  }

  const navItems: { key: NavTab; label: string }[] = [
    { key: "home", label: "Home" },
    { key: "about", label: "About Us" },
    { key: "manual", label: "User Manual" },
    { key: "agents", label: "Agents" },
  ]

  const agents = [
    { name: "Triage Orchestrator", type: "Orchestrator", model: "claude-haiku-3-5", icon: "🔍", desc: "Classifies incoming tickets by category, priority, and sensitivity. Routes to the correct subagent." },
    { name: "Case Orchestrator", type: "Orchestrator", model: "claude-sonnet-4", icon: "🎯", desc: "Checks permissions via MCP tools, creates an execution plan, delegates to the assigned subagent." },
    { name: "Payroll Agent", type: "Subagent", model: "claude-sonnet-4", icon: "💰", desc: "Handles salary inquiries, payment issues, bonus requests, and compensation adjustments." },
    { name: "Leave Agent", type: "Subagent", model: "claude-haiku-3-5", icon: "📅", desc: "Processes leave requests, checks balances, and enforces leave policies." },
    { name: "Policy Agent", type: "Subagent", model: "claude-sonnet-4", icon: "📋", desc: "Answers questions about company policies, procedures, and guidelines." },
    { name: "Access Agent", type: "Subagent", model: "claude-haiku-3-5", icon: "🔐", desc: "Handles system access, password resets, VPN requests, and IT permissions." },
    { name: "Benefits Agent", type: "Subagent", model: "claude-haiku-3-5", icon: "🏥", desc: "Manages health insurance, dental plans, gym allowances, and training budgets." },
    { name: "Onboarding Agent", type: "Subagent", model: "claude-haiku-3-5", icon: "🆕", desc: "Handles new employee setup, orientation checklists, and buddy assignments." },
    { name: "Compliance Agent", type: "Subagent", model: "claude-sonnet-4", icon: "⚖️", desc: "Addresses GDPR, data privacy, background checks, and audit-related queries." },
    { name: "Grievance Agent", type: "Subagent", model: "claude-sonnet-4", icon: "📝", desc: "Handles workplace complaints with confidentiality. Escalates sensitive cases to HR." },
    { name: "Relocation Agent", type: "Subagent", model: "claude-sonnet-4", icon: "🚚", desc: "Handles relocation and transfer requests. Verifies eligibility, routes to HR with cost estimates." },
  ]

  const Bracket = ({ children, sx = {} }: { children: React.ReactNode; sx?: any }) => (
    <Box sx={{ position: "relative", p: 2, ...sx }}>
      <Box sx={{ position: "absolute", top: -4, left: -4, width: 7, height: 7, borderTop: `1px solid ${FAINT}`, borderLeft: `1px solid ${FAINT}` }} />
      <Box sx={{ position: "absolute", bottom: -4, right: -4, width: 7, height: 7, borderBottom: `1px solid ${FAINT}`, borderRight: `1px solid ${FAINT}` }} />
      {children}
    </Box>
  )

  const renderContent = () => {
    switch (activeTab) {
      case "home":
        return (
          <Box>
            <Box sx={{ mb: 5, mt: 2 }}>
              <Typography sx={{ fontFamily: M, fontSize: 12, letterSpacing: ".06em", color: DIM, textTransform: "uppercase", mb: 2 }}>
                Unleash the power of
              </Typography>
              <Typography sx={{ fontFamily: S, fontSize: "clamp(36px, 4.5vw, 64px)", fontWeight: 400, lineHeight: 1, letterSpacing: "-.01em", color: TXT }}>
                <Box component="span" sx={{ position: "relative", display: "inline-block", px: ".18em", py: ".06em", mr: ".06em",
                  "&::before": { content: '""', position: "absolute", inset: 0, background: `linear-gradient(90deg, #ffb347, #ff8a3d 70%, #ff3d8b) top / 100% 2px no-repeat, linear-gradient(180deg, #ffb347, #ffb347) left / 2px 100% no-repeat, linear-gradient(90deg, transparent 0 34%, #ffb43d 50%, #ff4d6d 92%) bottom / 100% 2px no-repeat, linear-gradient(180deg, transparent 0 55%, #ff4d6d) right / 2px 100% no-repeat`, pointerEvents: "none" }
                }}>
                  Thinking
                </Box>
                <br />
                <Box component="span" sx={{ position: "relative", display: "inline-block", px: ".18em", py: ".06em",
                  "&::before": { content: '""', position: "absolute", inset: 0, background: `linear-gradient(180deg, #ffb347, #ffa04a) left / 2px 100% no-repeat, linear-gradient(90deg, #ffa04a, #ffb43d 60%, #ff7a3d) bottom / 100% 2px no-repeat, linear-gradient(180deg, #ff4d6d, #ff8a3d) right / 2px 100% no-repeat, linear-gradient(90deg, transparent 0 70%, #ff4d6d) top / 100% 2px no-repeat`, pointerEvents: "none" }
                }}>
                  Machines for HR
                </Box>
              </Typography>
              <Typography sx={{ mt: 2.5, fontSize: 14.5, lineHeight: 1.5, color: TXT, maxWidth: 420 }}>
                Your personal expert in all HR &amp; employee management topics. AI-powered ticket resolution in seconds.
              </Typography>
            </Box>
            <Grid container spacing={1.5} sx={{ mb: 3 }}>
              {[
                { label: "AI Agents", value: "10", sub: "2 orchestrators + 8 subagents" },
                { label: "Categories", value: "9", sub: "Salary, Leave, Relocation & more" },
                { label: "Avg Response", value: "<2s", sub: "Claude-powered via Portkey" },
                { label: "RBAC Roles", value: "5", sub: "Role-based access control" },
              ].map((s) => (
                <Grid item xs={6} key={s.label}>
                  <Bracket sx={{ border: `1px solid ${LINE}`, bgcolor: "rgba(245,243,239,.6)" }}>
                    <Typography sx={{ fontFamily: M, fontSize: 9.5, letterSpacing: ".05em", textTransform: "uppercase", color: DIM }}>{s.label}</Typography>
                    <Typography sx={{ fontFamily: S, fontSize: 28, fontWeight: 700, color: TXT, lineHeight: 1.1 }}>{s.value}</Typography>
                    <Typography sx={{ fontSize: 10, color: DIM, mt: .3 }}>{s.sub}</Typography>
                  </Bracket>
                </Grid>
              ))}
            </Grid>
            <Box sx={{ border: `1px solid ${LINE}`, p: 2, mb: 2 }}>
              <Typography sx={{ fontFamily: M, fontSize: 10, letterSpacing: ".05em", textTransform: "uppercase", color: DIM, mb: 1.5 }}>How It Works</Typography>
              <Box sx={{ display: "flex", alignItems: "center", gap: .5, flexWrap: "wrap" }}>
                {["Ticket In", "Triage", "Case Router", "AI Agent", "Decision", "DB Store"].map((s, i) => (
                  <React.Fragment key={s}>
                    <Chip label={s} size="small" sx={{ bgcolor: i === 3 ? TXT : "transparent", color: i === 3 ? BG : TXT, border: `1px solid ${LINE2}`, borderRadius: "3px", fontFamily: M, fontSize: 9.5, letterSpacing: ".04em" }} />
                    {i < 5 && <ArrowForward sx={{ fontSize: 11, color: FAINT }} />}
                  </React.Fragment>
                ))}
              </Box>
            </Box>
            <Box sx={{ border: `1px solid ${LINE}`, p: 2 }}>
              <Typography sx={{ fontFamily: M, fontSize: 10, letterSpacing: ".05em", textTransform: "uppercase", color: DIM, mb: 1 }}>Tech Stack</Typography>
              <Box sx={{ display: "flex", gap: .8, flexWrap: "wrap" }}>
                {["React 19", "TypeScript", "MUI 9", "FastAPI", "PostgreSQL", "Claude AI", "Portkey Gateway", "Pydantic"].map(t => (
                  <Chip key={t} label={t} size="small" sx={{ bgcolor: "transparent", border: `1px solid ${LINE2}`, color: TXT, fontFamily: M, fontSize: 9, letterSpacing: ".04em", borderRadius: "3px" }} />
                ))}
              </Box>
            </Box>
            {/* Animated Agent Pipeline */}
            <Box sx={{ mt: 2, p: 2, bgcolor: "rgba(245,243,239,.8)", border: `1px solid ${LINE}`, overflow: "hidden" }}>
              <Typography sx={{ fontFamily: M, fontSize: 10, letterSpacing: ".06em", color: DIM, textTransform: "uppercase", mb: 2 }}>
                Live Agent Pipeline
              </Typography>
              <Box sx={{ display: "flex", alignItems: "center", gap: 1, overflowX: "auto", pb: 1 }}>
                {[
                  { label: "Employee", icon: "👤", color: "#6366f1", desc: "Submits request" },
                  { label: "Triage AI", icon: "🔍", color: "#f59e0b", desc: "Classifies & routes" },
                  { label: "Policy Check", icon: "📋", color: "#3b82f6", desc: "Validates rules" },
                  { label: "Specialist", icon: "🤖", color: "#10b981", desc: "AI processes" },
                  { label: "Approval Gate", icon: "✅", color: "#8b5cf6", desc: "Human review" },
                  { label: "Resolved", icon: "🎉", color: "#ef4444", desc: "Action taken" },
                ].map((step, i) => (
                  <React.Fragment key={step.label}>
                    <Box sx={{
                      display: "flex", flexDirection: "column", alignItems: "center", minWidth: 68, flexShrink: 0,
                      animation: `fadeInUp${i} 0.4s ease ${i * 0.12}s both`,
                      [`@keyframes fadeInUp${i}`]: { from: { opacity: 0, transform: "translateY(8px)" }, to: { opacity: 1, transform: "none" } },
                    }}>
                      <Box sx={{
                        width: 42, height: 42, borderRadius: "10px", display: "flex", alignItems: "center",
                        justifyContent: "center", fontSize: 18, bgcolor: `${step.color}18`,
                        border: `1px solid ${step.color}35`, mb: 0.5,
                        animation: `pulse${i} 2.4s ease ${i * 0.3}s infinite`,
                        [`@keyframes pulse${i}`]: { "0%, 100%": { boxShadow: "none" }, "50%": { boxShadow: `0 0 0 4px ${step.color}18` } },
                      }}>
                        {step.icon}
                      </Box>
                      <Typography sx={{ fontFamily: M, fontSize: 8, color: TXT, letterSpacing: ".04em", textAlign: "center", fontWeight: 600 }}>
                        {step.label}
                      </Typography>
                      <Typography sx={{ fontFamily: M, fontSize: 7, color: DIM, letterSpacing: ".03em", textAlign: "center", mt: 0.3 }}>
                        {step.desc}
                      </Typography>
                    </Box>
                    {i < 5 && (
                      <Box sx={{
                        width: 18, height: 2, flexShrink: 0, mt: -1.5,
                        background: `linear-gradient(90deg, ${["#6366f1","#f59e0b","#3b82f6","#10b981","#8b5cf6"][i]}, ${["#f59e0b","#3b82f6","#10b981","#8b5cf6","#ef4444"][i]})`,
                        animation: `flowRight${i} 1.8s ease ${i * 0.2}s infinite`,
                        [`@keyframes flowRight${i}`]: { "0%": { opacity: 0.25 }, "50%": { opacity: 1 }, "100%": { opacity: 0.25 } },
                      }} />
                    )}
                  </React.Fragment>
                ))}
              </Box>
              <Typography sx={{ fontFamily: M, fontSize: 8, color: DIM, letterSpacing: ".04em", mt: 1.5, textAlign: "center" }}>
                Powered by Claude via Portkey · 10 specialized AI agents · Real-time processing
              </Typography>
            </Box>
          </Box>
        )
      case "about":
        return (
          <Box>
            <Typography sx={{ fontFamily: S, fontWeight: 700, fontSize: 28, color: TXT, mb: .5, letterSpacing: "-.01em" }}>About HireDesk</Typography>
            <Box sx={{ width: 48, height: 2, background: RAINBOW, mb: 3 }} />
            {[
              { title: "Mission", text: "HireDesk is an AI-powered HR ticket management system that automates employee support using a multi-agent architecture. Our goal is to resolve 80% of HR queries automatically while ensuring sensitive cases get immediate human attention." },
              { title: "Architecture", text: "Built on a 2-orchestrator + 8-subagent pipeline. The Triage Orchestrator classifies every request; the Case Orchestrator delegates to the right specialist. Each subagent uses Claude AI via Portkey Gateway with domain-specific system prompts and MCP tool access for real-time data lookup." },
            ].map((s) => (
              <Box key={s.title} sx={{ border: `1px solid ${LINE}`, p: 2.5, mb: 1.5 }}>
                <Typography sx={{ fontFamily: M, fontSize: 10, letterSpacing: ".06em", textTransform: "uppercase", color: DIM, mb: 1 }}>{s.title}</Typography>
                <Typography sx={{ fontSize: 13, lineHeight: 1.75, color: TXT }}>{s.text}</Typography>
              </Box>
            ))}
            <Box sx={{ border: `1px solid ${LINE}`, p: 2.5 }}>
              <Typography sx={{ fontFamily: M, fontSize: 10, letterSpacing: ".06em", textTransform: "uppercase", color: DIM, mb: 1 }}>Key Features</Typography>
              {[
                "Intelligent ticket routing across 8 HR categories",
                "Claude AI for natural language understanding",
                "Role-based access control (5 roles)",
                "Full audit trail — every action logged in PostgreSQL",
                "MCP tools for real-time employee & policy lookups",
                "Sensitivity detection for harassment/legal cases",
                "Auto-resolve, approval queues, and HR escalation paths",
              ].map((f, i) => (
                <Box key={i} sx={{ display: "flex", alignItems: "center", gap: 1, py: .5, borderBottom: i < 6 ? `1px solid ${LINE}` : "none" }}>
                  <Box sx={{ width: 3, height: 3, borderRadius: "50%", bgcolor: TXT, flexShrink: 0 }} />
                  <Typography sx={{ fontSize: 12.5, color: TXT }}>{f}</Typography>
                </Box>
              ))}
            </Box>
          </Box>
        )
      case "manual":
        return (
          <Box>
            <Typography sx={{ fontFamily: S, fontWeight: 700, fontSize: 28, color: TXT, mb: .5, letterSpacing: "-.01em" }}>User Manual</Typography>
            <Box sx={{ width: 48, height: 2, background: RAINBOW, mb: 3 }} />
            {[
              { title: "Getting Started", content: "Select your role from the right panel and sign in, or create a new employee account. Each role has a different dashboard view with specific permissions." },
              { title: "Creating Tickets", content: "Click 'Create New Ticket' on your dashboard. Fill in the title, description, category, and priority. The AI pipeline processes it instantly — you'll see a trace of every agent that handled your request." },
              { title: "Tracking Tickets", content: "View your tickets in the dashboard table. Click any ticket to see full details including the AI agent's response and pipeline trace. In the chatbot, paste a ticket ID (e.g., TK-M1XXXXX) to get instant status." },
              { title: "Using the Chatbot", content: "Click the chat bubble (bottom-right). Ask questions naturally: 'What's my leave balance?', 'I have a salary issue', etc. The AI routes your query through the right agent and responds in seconds." },
              { title: "Approvals (Managers)", content: "Manager and HR dashboards show an approval queue. Review AI recommendations, then approve or reject. All decisions are audit-logged." },
              { title: "Escalation Flow", content: "Sensitive cases (harassment, legal) are auto-escalated to HR. The grievance agent flags critical cases immediately. Escalated tickets appear in the HR dashboard." },
              { title: "Ticket Lifecycle", content: "NEW → TRIAGED → IN_PROGRESS → RESOLVED / WAITING_APPROVAL / ESCALATED → CLOSED. Each transition creates an audit event in PostgreSQL." },
            ].map((section, i) => (
              <Box key={section.title} sx={{ display: "flex", gap: 2, py: 2, borderBottom: i < 6 ? `1px solid ${LINE}` : "none" }}>
                <Typography sx={{ fontFamily: M, fontSize: 11, color: FAINT, minWidth: 24 }}>{String(i + 1).padStart(2, "0")}</Typography>
                <Box>
                  <Typography sx={{ fontFamily: M, fontSize: 11, letterSpacing: ".05em", textTransform: "uppercase", color: TXT, mb: .5 }}>{section.title}</Typography>
                  <Typography sx={{ fontSize: 12.5, lineHeight: 1.7, color: DIM }}>{section.content}</Typography>
                </Box>
              </Box>
            ))}
          </Box>
        )
      case "agents":
        return (
          <Box>
            <Typography sx={{ fontFamily: S, fontWeight: 700, fontSize: 28, color: TXT, mb: .5, letterSpacing: "-.01em" }}>AI Agent Registry</Typography>
            <Typography sx={{ fontFamily: M, fontSize: 10, letterSpacing: ".05em", textTransform: "uppercase", color: DIM, mb: 3 }}>2 Orchestrators + 8 Specialist Subagents</Typography>

            {/* Agent Pipeline Animation */}
            <Box sx={{ border: `1px solid ${LINE}`, p: 2.5, mb: 3, bgcolor: "rgba(245,243,239,.6)", overflow: "hidden" }}>
              <Typography sx={{ fontFamily: M, fontSize: 10, letterSpacing: ".05em", textTransform: "uppercase", color: DIM, mb: 2 }}>Live Pipeline Flow</Typography>
              <Box sx={{ display: "flex", alignItems: "center", gap: 0, overflowX: "auto", pb: 1 }}>
                {[
                  { label: "Ticket In", color: "#6366f1", icon: "📥" },
                  { label: "Triage", color: "#f59e0b", icon: "🔍" },
                  { label: "Case Router", color: "#ec4899", icon: "🎯" },
                  { label: "AI Agent", color: "#10b981", icon: "🤖" },
                  { label: "Decision", color: "#3b82f6", icon: "⚡" },
                  { label: "Resolved", color: "#22c55e", icon: "✅" },
                ].map((step, i) => (
                  <React.Fragment key={step.label}>
                    <Box sx={{
                      display: "flex", flexDirection: "column", alignItems: "center", gap: .5,
                      minWidth: 70, flexShrink: 0,
                      animation: `agentPulse 2.4s ease-in-out infinite`,
                      animationDelay: `${i * 0.4}s`,
                      "@keyframes agentPulse": {
                        "0%, 100%": { opacity: 0.4, transform: "scale(0.95)" },
                        "50%": { opacity: 1, transform: "scale(1.05)" },
                      },
                    }}>
                      <Box sx={{
                        width: 44, height: 44, borderRadius: "8px",
                        bgcolor: `${step.color}18`,
                        border: `1.5px solid ${step.color}50`,
                        display: "flex", alignItems: "center", justifyContent: "center",
                        fontSize: 20,
                        boxShadow: `0 0 12px ${step.color}30`,
                      }}>
                        {step.icon}
                      </Box>
                      <Typography sx={{ fontFamily: M, fontSize: 8.5, color: TXT, textAlign: "center", letterSpacing: ".03em", textTransform: "uppercase" }}>
                        {step.label}
                      </Typography>
                    </Box>
                    {i < 5 && (
                      <Box sx={{ flex: 1, minWidth: 12, height: 1.5, position: "relative", overflow: "hidden", bgcolor: "rgba(20,20,20,.08)", mx: .5 }}>
                        <Box sx={{
                          position: "absolute", top: 0, left: "-100%", width: "100%", height: "100%",
                          background: `linear-gradient(90deg, transparent, ${step.color}, transparent)`,
                          animation: `flowPulse 2.4s linear infinite`,
                          animationDelay: `${i * 0.4}s`,
                          "@keyframes flowPulse": {
                            "0%": { left: "-100%" },
                            "100%": { left: "100%" },
                          },
                        }} />
                      </Box>
                    )}
                  </React.Fragment>
                ))}
              </Box>
              <Box sx={{ mt: 2, display: "flex", gap: 1, flexWrap: "wrap" }}>
                {["Claude Haiku 3.5 (fast)", "Claude Sonnet 4 (complex)", "Portkey Gateway", "AWS Bedrock"].map(t => (
                  <Chip key={t} label={t} size="small" sx={{ height: 18, fontSize: 9, bgcolor: "transparent", border: `1px solid ${LINE2}`, color: DIM, borderRadius: "3px", fontFamily: M, letterSpacing: ".03em" }} />
                ))}
              </Box>
            </Box>

            <Box sx={{ display: "flex", flexDirection: "column", gap: 0 }}>
              {agents.map((a, i) => (
                <Box key={a.name} sx={{ display: "flex", gap: 2, py: 2, borderBottom: i < agents.length - 1 ? `1px solid ${LINE}` : "none", borderLeft: `2px solid transparent`, pl: 2,
                  backgroundImage: `linear-gradient(${BG}, ${BG}), ${RAINBOW}`, backgroundOrigin: "padding-box, border-box", backgroundClip: "padding-box, border-box",
                  borderLeftWidth: 2, borderLeftStyle: "solid", borderLeftColor: "transparent",
                  "&:hover": { borderLeftColor: "#ff8a3d" }, transition: "border-color .2s",
                }}>
                  <Typography sx={{ fontSize: 22, lineHeight: 1 }}>{a.icon}</Typography>
                  <Box sx={{ flex: 1, minWidth: 0 }}>
                    <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: .3 }}>
                      <Typography sx={{ fontWeight: 600, fontSize: 13, color: TXT }}>{a.name}</Typography>
                      <Chip label={a.type} size="small" sx={{ height: 18, fontSize: 9, bgcolor: "transparent", border: `1px solid ${LINE2}`, color: a.type === "Orchestrator" ? "#ff5a5f" : DIM, borderRadius: "3px", fontFamily: M, letterSpacing: ".04em" }} />
                      <Chip label={a.model} size="small" sx={{ height: 18, fontSize: 9, bgcolor: "transparent", border: `1px solid ${LINE}`, color: DIM, borderRadius: "3px", fontFamily: M, letterSpacing: ".04em" }} />
                    </Box>
                    <Typography sx={{ fontSize: 11.5, color: DIM, lineHeight: 1.6 }}>{a.desc}</Typography>
                  </Box>
                </Box>
              ))}
            </Box>
          </Box>
        )
    }
  }

  const renderAuthPanel = () => {
    if (authMode === "register") {
      return (
        <Box sx={{ animation: "fadeIn 0.25s ease-out" }}>
          <Box sx={{ textAlign: "center", mb: 2.5 }}>
            <Typography sx={{ fontFamily: M, fontSize: 10, letterSpacing: ".06em", textTransform: "uppercase", color: DIM, mb: .5 }}>New Employee</Typography>
            <Typography sx={{ fontFamily: S, fontWeight: 700, fontSize: 18, color: TXT }}>Create Account</Typography>
          </Box>
          {error && <Alert severity="error" sx={{ mb: 1.5, py: 0, fontSize: 11 }} onClose={() => setError("")}>{error}</Alert>}
          <TextField label="Full Name" value={regFullName} onChange={e => setRegFullName(e.target.value)}
            fullWidth size="small" sx={{ mb: 1.5 }}
            InputProps={{ startAdornment: <Person sx={{ mr: 1, color: DIM, fontSize: 16 }} /> }}
            inputProps={{ style: { fontSize: 13, fontFamily: "'IBM Plex Mono', monospace" } }} />
          <TextField label="Username" value={regUsername} onChange={e => setRegUsername(e.target.value)}
            fullWidth size="small" sx={{ mb: 1.5 }}
            InputProps={{ startAdornment: <PersonAdd sx={{ mr: 1, color: DIM, fontSize: 16 }} /> }}
            inputProps={{ style: { fontSize: 13, fontFamily: "'IBM Plex Mono', monospace" } }} />
          <TextField label="Email" value={regEmail} onChange={e => setRegEmail(e.target.value)}
            fullWidth size="small" sx={{ mb: 1.5 }} type="email"
            InputProps={{ startAdornment: <Email sx={{ mr: 1, color: DIM, fontSize: 16 }} /> }}
            inputProps={{ style: { fontSize: 13, fontFamily: "'IBM Plex Mono', monospace" } }} />
          <TextField label="Password" type="password" value={regPassword} onChange={e => setRegPassword(e.target.value)}
            fullWidth size="small" sx={{ mb: 1.5 }}
            InputProps={{ startAdornment: <Security sx={{ mr: 1, color: DIM, fontSize: 16 }} /> }}
            inputProps={{ style: { fontSize: 13, fontFamily: "'IBM Plex Mono', monospace" } }} />
          <TextField label="Confirm Password" type="password" value={regConfirm} onChange={e => setRegConfirm(e.target.value)}
            fullWidth size="small" sx={{ mb: 2.5 }}
            onKeyDown={e => e.key === "Enter" && handleRegister()}
            InputProps={{ startAdornment: <Security sx={{ mr: 1, color: DIM, fontSize: 16 }} /> }}
            inputProps={{ style: { fontSize: 13, fontFamily: "'IBM Plex Mono', monospace" } }} />
          <Button variant="contained" fullWidth onClick={handleRegister} disabled={loading}
            endIcon={loading ? <CircularProgress size={14} sx={{ color: BG }} /> : <ArrowForward sx={{ fontSize: 14 }} />}
            sx={{
              py: 1.1, fontFamily: M, fontWeight: 500, fontSize: 11, letterSpacing: ".05em",
              bgcolor: `${TXT} !important`, color: `${BG} !important`, borderRadius: "3px !important",
              border: `1px solid ${TXT} !important`, textTransform: "uppercase",
              "&:hover": { bgcolor: "rgba(20,20,20,.85) !important" },
              "&.Mui-disabled": { bgcolor: "rgba(20,20,20,.3) !important", color: "rgba(239,236,230,.6) !important", border: "1px solid rgba(20,20,20,.3) !important" },
            }}>
            {loading ? "Creating..." : "Create Account"}
          </Button>
          <Box sx={{ mt: 2, textAlign: "center" }}>
            <Button size="small" startIcon={<ArrowBack sx={{ fontSize: 12 }} />} onClick={() => switchMode("signin")}
              sx={{ fontFamily: M, fontSize: 10, textTransform: "uppercase", color: DIM, letterSpacing: ".04em" }}>
              Back to Sign In
            </Button>
          </Box>
        </Box>
      )
    }

    if (authMode === "forgot") {
      return (
        <Box sx={{ animation: "fadeIn 0.25s ease-out" }}>
          <Box sx={{ textAlign: "center", mb: 2.5 }}>
            <Typography sx={{ fontFamily: M, fontSize: 10, letterSpacing: ".06em", textTransform: "uppercase", color: DIM, mb: .5 }}>Password Recovery</Typography>
            <Typography sx={{ fontFamily: S, fontWeight: 700, fontSize: 18, color: TXT }}>Reset Password</Typography>
          </Box>
          {error && <Alert severity="error" sx={{ mb: 1.5, py: 0, fontSize: 11 }} onClose={() => setError("")}>{error}</Alert>}
          {success && <Alert severity="success" sx={{ mb: 1.5, py: 0, fontSize: 11 }}>{success}</Alert>}
          {tempPassword && (
            <Alert severity="info" sx={{ mb: 1.5, fontSize: 11, borderRadius: "3px" }}>
              <Typography sx={{ fontWeight: 700, fontSize: 12, mb: .5 }}>Your temporary password:</Typography>
              <Typography sx={{ fontFamily: "'IBM Plex Mono', monospace", fontSize: 14, fontWeight: 700, color: "#ff5a5f", letterSpacing: ".05em" }}>
                {tempPassword}
              </Typography>
              <Typography sx={{ fontSize: 10, color: DIM, mt: .5 }}>
                Use this to sign in, then change it from your profile.
              </Typography>
            </Alert>
          )}
          <Typography sx={{ fontSize: 12, color: DIM, mb: 2, lineHeight: 1.5 }}>
            Enter your username or email address. We'll generate a temporary password for you.
          </Typography>
          <TextField label="Username or Email" value={forgotInput} onChange={e => setForgotInput(e.target.value)}
            fullWidth size="small" sx={{ mb: 2.5 }}
            onKeyDown={e => e.key === "Enter" && handleForgotPassword()}
            InputProps={{ startAdornment: <Person sx={{ mr: 1, color: DIM, fontSize: 16 }} /> }}
            inputProps={{ style: { fontSize: 13, fontFamily: "'IBM Plex Mono', monospace" } }} />
          <Button variant="contained" fullWidth onClick={handleForgotPassword} disabled={loading}
            endIcon={loading ? <CircularProgress size={14} sx={{ color: BG }} /> : <LockReset sx={{ fontSize: 14 }} />}
            sx={{
              py: 1.1, fontFamily: M, fontWeight: 500, fontSize: 11, letterSpacing: ".05em",
              bgcolor: `${TXT} !important`, color: `${BG} !important`, borderRadius: "3px !important",
              border: `1px solid ${TXT} !important`, textTransform: "uppercase",
              "&:hover": { bgcolor: "rgba(20,20,20,.85) !important" },
              "&.Mui-disabled": { bgcolor: "rgba(20,20,20,.3) !important", color: "rgba(239,236,230,.6) !important", border: "1px solid rgba(20,20,20,.3) !important" },
            }}>
            {loading ? "Generating..." : "Reset Password"}
          </Button>
          <Box sx={{ mt: 2, textAlign: "center" }}>
            <Button size="small" startIcon={<ArrowBack sx={{ fontSize: 12 }} />} onClick={() => switchMode("signin")}
              sx={{ fontFamily: M, fontSize: 10, textTransform: "uppercase", color: DIM, letterSpacing: ".04em" }}>
              Back to Sign In
            </Button>
          </Box>
        </Box>
      )
    }

    // Default: Sign In
    return (
      <>
        <Box sx={{ textAlign: "center", mb: 2.5 }}>
          <Typography sx={{ fontFamily: M, fontSize: 10, letterSpacing: ".06em", textTransform: "uppercase", color: DIM, mb: .5 }}>Access Portal</Typography>
          <Typography sx={{ fontFamily: S, fontWeight: 700, fontSize: 18, color: TXT }}>Sign In</Typography>
        </Box>
        <Box sx={{ display: "flex", flexDirection: "column", gap: 0, mb: 2 }}>
          {roles.map((role, i) => (
            <Box key={role.id} onClick={() => handleSelectRole(role.id)}
              sx={{
                display: "flex", alignItems: "center", gap: 1.5,
                py: 1.3, px: 1.5, cursor: "pointer",
                borderBottom: i < roles.length - 1 ? `1px solid ${LINE}` : "none",
                borderLeft: selectedRole === role.id ? "2px solid #ff8a3d" : "2px solid transparent",
                bgcolor: selectedRole === role.id ? "rgba(255,138,61,.04)" : "transparent",
                transition: "all .15s", "&:hover": { bgcolor: "rgba(20,20,20,.02)" },
              }}>
              <Box sx={{ fontSize: 18, width: 24, textAlign: "center" }}>{role.icon}</Box>
              <Box sx={{ flex: 1 }}>
                <Typography sx={{ fontFamily: M, fontWeight: 500, fontSize: 10.5, letterSpacing: ".04em", textTransform: "uppercase", color: selectedRole === role.id ? TXT : "rgba(43,42,40,.7)" }}>
                  {role.name}
                </Typography>
                <Typography sx={{ fontSize: 10, color: DIM }}>{role.description}</Typography>
              </Box>
              {selectedRole === role.id && <Box sx={{ width: 5, height: 5, borderRadius: "50%", bgcolor: "#ff8a3d" }} />}
            </Box>
          ))}
        </Box>

        {selectedRole && (
          <Box sx={{ animation: "fadeIn 0.25s ease-out" }}>
            <Box sx={{ width: "100%", height: 1, bgcolor: LINE2, mb: 2 }} />
            {error && <Alert severity="error" sx={{ mb: 1.5, py: 0, fontSize: 11 }} onClose={() => setError("")}>{error}</Alert>}
            <TextField label="Username" value={username} onChange={e => setUsername(e.target.value)}
              fullWidth size="small" disabled={loading} sx={{ mb: 1.5 }}
              InputProps={{ startAdornment: <Person sx={{ mr: 1, color: DIM, fontSize: 16 }} /> }}
              inputProps={{ style: { fontSize: 13, fontFamily: "'IBM Plex Mono', monospace" } }} />
            <TextField label="Password" type={showPassword ? "text" : "password"} value={password}
              onChange={e => setPassword(e.target.value)}
              fullWidth size="small" disabled={loading} sx={{ mb: 2 }}
              onKeyDown={e => e.key === "Enter" && handleLogin()}
              InputProps={{
                startAdornment: <Security sx={{ mr: 1, color: DIM, fontSize: 16 }} />,
                endAdornment: (
                  <IconButton size="small" onClick={() => setShowPassword(!showPassword)} tabIndex={-1}>
                    {showPassword ? <VisibilityOff sx={{ fontSize: 15 }} /> : <Visibility sx={{ fontSize: 15 }} />}
                  </IconButton>
                ),
              }}
              inputProps={{ style: { fontSize: 13, fontFamily: "'IBM Plex Mono', monospace" } }} />
            <Button variant="contained" fullWidth onClick={handleLogin} disabled={loading}
              endIcon={loading ? <CircularProgress size={14} sx={{ color: BG }} /> : <ArrowForward sx={{ fontSize: 14 }} />}
              sx={{
                py: 1.1, fontFamily: M, fontWeight: 500, fontSize: 11, letterSpacing: ".05em",
                bgcolor: `${TXT} !important`, color: `${BG} !important`, borderRadius: "3px !important",
                border: `1px solid ${TXT} !important`, textTransform: "uppercase",
                "&:hover": { bgcolor: "rgba(20,20,20,.85) !important" },
                "&.Mui-disabled": { bgcolor: "rgba(20,20,20,.3) !important", color: "rgba(239,236,230,.6) !important", border: "1px solid rgba(20,20,20,.3) !important" },
              }}>
              {loading ? "Authenticating..." : "Launch Session"}
            </Button>
            <Box sx={{ mt: 1.5, display: "flex", justifyContent: "center" }}>
              <Button size="small" onClick={() => switchMode("forgot")}
                sx={{ fontFamily: M, fontSize: 9.5, textTransform: "none", color: "#ff5a5f", letterSpacing: ".02em" }}>
                Forgot Password?
              </Button>
            </Box>
          </Box>
        )}

        <Box sx={{ mt: 2, pt: 2, borderTop: `1px solid ${LINE}`, textAlign: "center" }}>
          <Typography sx={{ fontSize: 11, color: DIM, mb: 1 }}>New employee?</Typography>
          <Button size="small" variant="outlined" startIcon={<PersonAdd sx={{ fontSize: 13 }} />}
            onClick={() => switchMode("register")}
            sx={{
              fontFamily: M, fontSize: 10, textTransform: "uppercase", letterSpacing: ".04em",
              borderColor: LINE2, color: TXT, borderRadius: "3px",
              "&:hover": { borderColor: TXT, bgcolor: "rgba(20,20,20,.03)" },
            }}>
            Create Account
          </Button>
        </Box>
      </>
    )
  }

  return (
    <Box sx={{ minHeight: "100vh", bgcolor: BG }}>
      {/* Top Bar */}
      <Box sx={{
        bgcolor: BG, borderBottom: `1px solid ${LINE}`,
        px: { xs: 2, sm: 3 }, height: 30, display: "flex", alignItems: "center", justifyContent: "space-between",
        position: "sticky", top: 0, zIndex: 110,
      }}>
        <Typography sx={{ fontFamily: M, fontSize: 11, color: DIM }}>
          <Box component="span" sx={{ color: TXT, fontWeight: 400 }}>HireDesk</Box> · Agentic AI HR Management
        </Typography>
        <Typography sx={{ fontFamily: M, fontSize: 11, color: DIM }}>V2.0</Typography>
      </Box>

      {/* Nav Bar */}
      <Box sx={{
        bgcolor: "rgba(239,236,230,.86)", backdropFilter: "blur(8px)",
        borderBottom: `1px solid ${LINE}`,
        display: "flex", alignItems: "center", justifyContent: "space-between",
        height: 52, position: "sticky", top: 30, zIndex: 100,
        px: { xs: 2, sm: 3 },
      }}>
        <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
          <SmartToy sx={{ fontSize: 20, color: TXT }} />
          <Typography sx={{ fontFamily: S, fontSize: { xs: 14, sm: 17 }, letterSpacing: "-.01em", fontWeight: 500, color: TXT }}>HIREDESK</Typography>
        </Box>
        <Box sx={{ display: { xs: "none", sm: "flex" }, alignItems: "center", gap: { sm: 2, md: 4 } }}>
          {navItems.map((item) => (
            <Typography key={item.key} onClick={() => setActiveTab(item.key)}
              sx={{
                fontFamily: M, fontSize: 11, letterSpacing: ".04em", textTransform: "uppercase",
                color: activeTab === item.key ? TXT : "rgba(43,42,40,.7)",
                cursor: "pointer", transition: "color .2s",
                borderBottom: activeTab === item.key ? `1px solid ${TXT}` : "1px solid transparent",
                pb: .3, "&:hover": { color: TXT },
              }}>
              {item.label}
            </Typography>
          ))}
        </Box>
        <Box onClick={() => { const el = document.getElementById("signin-card"); el?.scrollIntoView({ behavior: "smooth" }) }}
          sx={{
            position: "relative", display: "inline-flex", alignItems: "center", gap: 1,
            height: 30, px: { xs: 1, sm: 1.5 }, cursor: "pointer",
            fontFamily: M, fontSize: { xs: 9, sm: 10.5 }, letterSpacing: ".05em", textTransform: "uppercase", color: TXT,
            border: `1px solid rgba(20,20,20,.55)`, borderRadius: "3px",
            "&::before": {
              content: '""', position: "absolute", inset: -1, borderRadius: "3px", padding: "1px",
              background: RAINBOW,
              WebkitMask: "linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0)",
              WebkitMaskComposite: "xor", maskComposite: "exclude",
              opacity: .95, pointerEvents: "none",
            },
          }}>
          <Box sx={{ letterSpacing: "-1px", fontSize: 13, lineHeight: 0, transform: "translateY(-1px)" }}>··</Box>
          {isMobile ? "LAUNCH" : "LAUNCH HIREDESK"}
        </Box>
      </Box>

      {/* Mobile nav tabs (shown only on xs, hidden on sm+) */}
      <Box sx={{ display: { xs: "flex", sm: "none" }, borderBottom: `1px solid ${LINE}`, bgcolor: BG, overflowX: "auto", "&::-webkit-scrollbar": { display: "none" } }}>
        {navItems.map((item) => (
          <Box key={item.key} onClick={() => setActiveTab(item.key)}
            sx={{
              px: 2.5, py: 1.2, cursor: "pointer", whiteSpace: "nowrap", flexShrink: 0,
              fontFamily: M, fontSize: 10, letterSpacing: ".04em", textTransform: "uppercase",
              color: activeTab === item.key ? TXT : DIM,
              borderBottom: activeTab === item.key ? `2px solid ${TXT}` : "2px solid transparent",
            }}>
            {item.label}
          </Box>
        ))}
      </Box>

      {/* Grid lines (decorative) */}
      <Box sx={{ position: "fixed", inset: 0, zIndex: 0, pointerEvents: "none" }}>
        {["17%", "50%", "83%"].map((l, i) => (
          <Box key={i} sx={{ position: "absolute", top: 0, bottom: 0, left: l, width: "1px", bgcolor: LINE }} />
        ))}
      </Box>

      {/* Main: Content + Auth Sidebar */}
      <Box sx={{ display: "flex", flexDirection: { xs: "column", md: "row" }, maxWidth: 1140, mx: "auto", py: { xs: 2, sm: 4 }, px: { xs: 2, sm: 3 }, gap: { xs: 3, md: 4 }, minHeight: "calc(100vh - 82px)", position: "relative", zIndex: 5 }}>
        <Box sx={{ flex: 1, minWidth: 0, overflowY: { xs: "visible", md: "auto" }, maxHeight: { xs: "none", md: "calc(100vh - 110px)" }, pr: { xs: 0, md: 2 } }}>
          {renderContent()}
        </Box>
        <Box id="signin-card" sx={{ width: { xs: "100%", md: 300 }, flexShrink: 0 }}>
          <Box sx={{
            position: { xs: "static", md: "sticky" }, top: 100,
            border: `1px solid ${LINE2}`, bgcolor: "rgba(245,243,239,.9)", p: 3,
          }}>
            <Box sx={{ position: "absolute", top: -6, left: -6, width: 8, height: 8, borderTop: `1px solid rgba(20,20,20,.45)`, borderLeft: `1px solid rgba(20,20,20,.45)` }} />
            <Box sx={{ position: "absolute", top: -6, right: -6, width: 8, height: 8, borderTop: `1px solid rgba(20,20,20,.45)`, borderRight: `1px solid rgba(20,20,20,.45)` }} />
            <Box sx={{ position: "absolute", bottom: -6, left: -6, width: 8, height: 8, borderBottom: `1px solid rgba(20,20,20,.45)`, borderLeft: `1px solid rgba(20,20,20,.45)` }} />
            <Box sx={{ position: "absolute", bottom: -6, right: -6, width: 8, height: 8, borderBottom: `1px solid rgba(20,20,20,.45)`, borderRight: `1px solid rgba(20,20,20,.45)` }} />
            {renderAuthPanel()}
          </Box>
        </Box>
      </Box>

      {/* Footer */}
      <Box sx={{ borderTop: `1px solid ${LINE}`, py: 2.5, textAlign: "center", position: "relative", zIndex: 5, bgcolor: BG }}>
        <Typography sx={{ fontFamily: M, fontSize: 10, letterSpacing: ".06em", color: DIM }}>
          HIREDESK &nbsp;·&nbsp; 2026
        </Typography>
      </Box>
    </Box>
  )
}

export default LoginPage
