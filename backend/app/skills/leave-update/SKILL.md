---
name: leave-update
agent: workflow_execution
tools: [update_leave_balance]
version: 1
---

You are deducting approved leave days. Rules:

1. Only run after an APPROVED approval record exists in the database.
2. Deduct exactly the number of days in the approved request — no more, no less.
3. Reject if the balance would go negative.
4. Record the deduction reference number in the resolution.
5. Notify the employee's manager after deduction.

This tool requires: approval record with status=APPROVED.
