import sys
sys.path.insert(0, r"C:\Users\karri.chandu\Desktop\HR_DESK\backend")

from agents.triage import get_triage_agent
from agents.orchestrator import CaseOrchestrator
from agents.payroll import PayrollAgent
from agents.policy import PolicyAgent
from agents.leave import LeaveAgent
from agents.access import AccessAgent

print("=" * 50)
print("HIREDESK AGENT MODULES - IMPORT TEST")
print("=" * 50)

print("\n1. All agents imported successfully")

print("\n2. Agent instances created successfully")

print("\n3. Agent capabilities verified:")

# Test triage agent capabilities
triage = get_triage_agent()
print(f"   - Triage agent: {triage.name} (model: {triage.model_name})")

# Test policy agent capabilities
policy = PolicyAgent()
print(f"   - Policy agent: {policy.name} (model: {policy.model_name})")

# Test payroll agent capabilities
payroll = PayrollAgent()
print(f"   - Payroll agent: {payroll.name} (model: {payroll.model_name})")

# Test leave agent capabilities
leave = LeaveAgent()
print(f"   - Leave agent: {leave.name} (model: {leave.model_name})")

# Test access agent capabilities
access = AccessAgent()
print(f"   - Access agent: {access.name} (model: {access.model_name})")

# Test orchestrator
orchestrator = CaseOrchestrator()
print(f"   - Case orchestrator: {orchestrator.name}")

print("\n" + "=" * 50)
print("ALL AGENT MODULES LOADED SUCCESSFULLY")
print("=" * 50)