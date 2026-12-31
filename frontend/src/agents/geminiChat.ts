// Gemini-powered HR chat agent
import { GoogleGenerativeAI } from "@google/generative-ai"

const API_KEY = import.meta.env.VITE_GEMINI_API_KEY || ""

const HR_SYSTEM = `You are HireDesk AI, an intelligent HR assistant for a company called HireDesk.
You help employees with:
- Leave requests and balance inquiries
- Salary and payroll questions
- IT access and password issues
- HR policy questions (always cite the specific policy)
- Benefits information
- Onboarding help
- Compliance and data privacy questions

RULES:
1. Always cite the specific policy document and section when answering policy questions.
2. Never promise specific outcomes (e.g. "your salary will be approved").
3. For sensitive topics (salary changes, terminations, grievances), always say HR human review is required.
4. Keep answers concise and actionable.
5. If you detect the user wants to CREATE a ticket, extract: title, category, priority and suggest they submit it.
6. Categories: leave, salary, access, benefits, onboarding, compliance, grievance, policy
7. If you cannot answer confidently, say "I'll route this to your HR team for a definitive answer."

Company policies summary:
- Leave: Annual 20d, Sick 10d, Casual 5d. Auto-approved ≤3 days if balance OK.
- Remote work: 2 days/week without approval; 3+ days needs manager sign-off.
- Salary reviews: annually in March; adjustments need manager + HR co-approval.
- Password reset: self-service or ticket (auto-resolved).
- VPN access: requires manager approval.
- Training budget: $2000/year per employee.
- Gym allowance: $50/month via Expenses portal.
- Health insurance: 80% company-covered. Spouse enrollment: qualifying life event or open enrollment (Jan 1–15).`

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
  if (lower.includes("leave") || lower.includes("vacation") || lower.includes("sick")) category = "leave"
  else if (lower.includes("salary") || lower.includes("pay") || lower.includes("bank")) category = "salary"
  else if (lower.includes("password") || lower.includes("access") || lower.includes("vpn")) category = "access"
  else if (lower.includes("benefit") || lower.includes("insurance") || lower.includes("gym")) category = "benefits"
  else if (lower.includes("onboard") || lower.includes("new joiner")) category = "onboarding"
  else if (lower.includes("grievance") || lower.includes("complaint") || lower.includes("harassment")) category = "grievance"
  const priority = lower.includes("urgent") || lower.includes("emergency") ? "urgent"
    : lower.includes("important") ? "high" : "medium"
  return { title: "", category, priority }
}

export async function sendGeminiMessage(
  history: ChatMessage[],
  newMessage: string,
  userName: string,
): Promise<ChatMessage> {
  if (!API_KEY || API_KEY === "your_gemini_api_key_here") {
    // Fallback: smart rule-based HR assistant
    return fallbackResponse(newMessage, userName)
  }

  try {
    const genAI = new GoogleGenerativeAI(API_KEY)
    const model = genAI.getGenerativeModel({
      model: "gemini-1.5-flash",
      systemInstruction: HR_SYSTEM,
    })

    const chat = model.startChat({
      history: history.slice(-10).map(m => ({
        role: m.role,
        parts: [{ text: m.text }],
      })),
    })

    const result = await chat.sendMessage(
      `Employee: ${userName}\n\nMessage: ${newMessage}`
    )
    const text = result.response.text()
    return {
      role: "model",
      text,
      timestamp: new Date(),
      ticketSuggestion: extractTicketSuggestion(text),
    }
  } catch (err: any) {
    console.error("Gemini error:", err)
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
      text = `**Leave request for ${days} day(s)**\n\nPer **Leave Policy v2.1**: Requests of ≤3 days are auto-approved by the agent if your balance is sufficient.\n\n✅ Your request will be processed automatically — no manager action needed.\n\nTo submit, click **New Request → Category: Leave** and describe your request.`
    } else if (days) {
      text = `**Leave request for ${days} day(s)**\n\nPer **Leave Policy v2.1**: Requests over 3 days go to your manager for approval. The agent will attach a policy recommendation to help them decide quickly.\n\nTo submit, click **New Request → Category: Leave**.`
    } else {
      text = `**Leave Policy Summary (v2.1)**\n\n• Annual leave: **20 days/year**\n• Sick leave: **10 days/year**\n• Casual leave: **5 days/year**\n• Carry-forward: max 5 days\n\n≤3 days → auto-approved by agent\n>3 days → manager approval (with agent recommendation)\n\nCheck your balance in **Leave & Benefits**.`
    }
  } else if (lower.match(/password|locked out|login|access|vpn/)) {
    if (lower.match(/vpn/)) {
      text = `**VPN Access**\n\nPer **IT Access Policy v1.5**: VPN access requires manager approval.\n\nTo request access:\n1. Click **New Request → Category: Access**\n2. Describe the business need\n3. Your manager will receive the request with an agent policy check`
    } else {
      text = `**Password Reset**\n\nPer **IT Access Policy v1.5**: Password resets are handled automatically.\n\n✅ Submit a ticket under **New Request → Category: Access** and the system will send a reset link to your email within minutes — no waiting required.`
    }
  } else if (lower.match(/salary|pay|payslip|paycheck|wage|compensation/)) {
    text = `**Salary & Payroll**\n\nPer **Compensation Policy v3.0**:\n• Pay cycle: monthly, 25th of each month\n• Payslip discrepancies: raise an urgent ticket\n• Salary adjustments: require manager + HR co-approval\n• Bank detail changes: identity verification required\n\nFor a payslip issue, submit under **New Request → Category: Salary** and mark it **Urgent** if your pay hasn't arrived.`
  } else if (lower.match(/benefit|insurance|health|gym|dental|wellness/)) {
    text = `**Benefits Policy v2.0**\n\n• Health insurance: **80% company-covered**\n• Dental: optional add-on\n• Gym allowance: **$50/month** (claim via Expenses portal)\n• Training budget: **$2,000/year**\n• WFH equipment: **$500 one-time**\n\nFor spouse enrollment: within 30 days of a qualifying life event (marriage, birth) or during open enrollment (Jan 1–15).`
  } else if (lower.match(/remote|work from home|wfh|hybrid/)) {
    text = `**Remote Work Policy v1.0**\n\n• **Up to 2 days/week** remote — no approval needed\n• **3+ days/week** remote — requires manager approval\n• Full remote — requires VP approval\n\nSubmit a request under **New Request → Category: Policy** if you need a formal arrangement.`
  } else if (lower.match(/grievance|complaint|harassment|discrimination|unfair|bully/)) {
    text = `I understand this may be a sensitive situation. Per **Grievance Procedure v1.2**, all complaints are handled confidentially.\n\n**Steps:**\n1. Informal resolution with manager\n2. HR mediation\n3. Formal investigation if needed\n4. Appeal panel\n\nPlease submit under **New Request → Category: Grievance**. Your submission is strictly confidential and routed directly to HR.`
  } else if (lower.match(/onboard|new joiner|first day|setup|equipment/)) {
    text = `**Onboarding Checklist v2.3**\n\n• **Day 1**: IT setup, badge, orientation\n• **Week 1**: Team introductions, tool access, buddy assigned\n• **Month 1**: Role training, first 1:1\n• **Month 3**: Probation review\n\nIf any onboarding item is missing, submit under **New Request → Category: Onboarding**.`
  } else {
    text = `I'll help with that. For the most accurate answer, I'll route this to your HR team.\n\nYou can also:\n• Check the **Policy Hub** for approved company documents\n• Submit a ticket under **New Request** for a formal response with policy citation\n\nIs there anything specific from the policy you'd like me to look up?`
  }

  return {
    role: "model",
    text,
    timestamp: new Date(),
    ticketSuggestion: extractTicketSuggestion(text),
  }
}
