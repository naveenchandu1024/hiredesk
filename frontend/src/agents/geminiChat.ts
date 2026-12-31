// HR Chat agent — routes through the backend /chat endpoint (Portkey → Claude)

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000"

export interface ChatMessage {
  role: "user" | "model"
  text: string
  timestamp: Date
  ticketSuggestion?: { title: string; category: string; priority: string }
}

function extractTicketSuggestion(text: string): ChatMessage["ticketSuggestion"] | undefined {
  const lower = text.toLowerCase()
  if (!lower.includes("submit") && !lower.includes("ticket") && !lower.includes("raise")) return undefined
  let category = "policy"
  if (lower.match(/leave|vacation|sick/)) category = "leave"
  else if (lower.match(/salary|pay|bank/)) category = "salary"
  else if (lower.match(/password|access|vpn/)) category = "access"
  else if (lower.match(/benefit|insurance|gym/)) category = "benefits"
  else if (lower.match(/onboard|new joiner/)) category = "onboarding"
  else if (lower.match(/grievance|complaint|harassment/)) category = "grievance"
  const priority = lower.includes("urgent") || lower.includes("emergency") ? "urgent"
    : lower.includes("important") ? "high" : "medium"
  return { title: "", category, priority }
}

export async function sendGeminiMessage(
  history: ChatMessage[],
  newMessage: string,
  userName: string,
): Promise<ChatMessage> {
  try {
    const res = await fetch(`${API_URL}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: newMessage, user_id: userName }),
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    const data = await res.json()
    const text = data.reply || data.response || "I've noted your request. An HR representative will follow up."
    return {
      role: "model",
      text,
      timestamp: new Date(),
      ticketSuggestion: extractTicketSuggestion(text),
    }
  } catch (err) {
    console.error("Chat API error:", err)
    return fallbackResponse(newMessage, userName)
  }
}

function fallbackResponse(message: string, userName: string): ChatMessage {
  const lower = message.toLowerCase()
  let text = ""

  if (lower.match(/hi|hello|hey|good morning/)) {
    text = `Hello ${userName}! I'm HireDesk AI, your HR assistant.\n\nI can help you with:\n• Leave requests & balance\n• Salary & payroll questions\n• IT access & password resets\n• Policy questions (with citations)\n• Benefits information\n• Onboarding help\n\nWhat do you need help with today?`
  } else if (lower.match(/leave|vacation|day off|sick|time off/)) {
    const days = lower.match(/(\d+)\s*day/) ? parseInt(lower.match(/(\d+)\s*day/)![1]) : null
    if (days && days <= 3) {
      text = `**Leave request for ${days} day(s)**\n\nPer **Leave Policy v2.1**: Requests of ≤3 days are auto-approved by the agent if your balance is sufficient.\n\nTo submit, click **New Request → Category: Leave**.`
    } else if (days) {
      text = `**Leave request for ${days} day(s)**\n\nPer **Leave Policy v2.1**: Requests over 3 days go to your manager for approval.\n\nTo submit, click **New Request → Category: Leave**.`
    } else {
      text = `**Leave Policy Summary (v2.1)**\n\n• Annual leave: **20 days/year**\n• Sick leave: **10 days/year**\n• Casual leave: **5 days/year**\n\n≤3 days → auto-approved\n>3 days → manager approval\n\nCheck your balance in **Leave & Benefits**.`
    }
  } else if (lower.match(/salary|pay|payslip|compensation/)) {
    text = `**Compensation Policy v3.0**:\n• Pay cycle: monthly, 25th\n• Adjustments: manager + HR co-approval\n• Bank detail changes: identity verification required\n\nSubmit under **New Request → Category: Salary**.`
  } else if (lower.match(/password|locked out|access|vpn/)) {
    text = lower.match(/vpn/)
      ? `**VPN Access** requires manager approval per **IT Access Policy v1.5**.\n\nSubmit under **New Request → Category: Access**.`
      : `**Password Reset**: Submit under **New Request → Category: Access** — the system sends a reset link automatically.`
  } else if (lower.match(/benefit|insurance|gym|dental/)) {
    text = `**Benefits Policy v2.0**:\n• Health: 80% covered\n• Gym: $50/month\n• Training: $2,000/year\n\nSpouse enrollment: within 30 days of qualifying event or Jan 1–15.`
  } else if (lower.match(/grievance|complaint|harassment/)) {
    text = `All complaints are **confidential** per **Grievance Procedure v1.2**.\n\nSubmit under **New Request → Category: Grievance** — routed directly to HR.`
  } else {
    text = `I'll help with that. Submit a ticket under **New Request** for a formal response with policy citation, or check the **Policy Hub**.`
  }

  return { role: "model", text, timestamp: new Date(), ticketSuggestion: extractTicketSuggestion(text) }
}
