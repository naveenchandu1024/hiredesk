"""MCP server (search_policies, get_ticket_status, add_ticket_comment). External clients: python -m mcp_server.policy_mcp"""
import asyncio, json, re
from concurrent.futures import ThreadPoolExecutor
from mcp.server.fastmcp import FastMCP
from mcp.shared.memory import create_connected_server_and_client_session
from db.database import SessionLocal
from db import Models as m

mcp = FastMCP("hiredesk")

@mcp.tool()
def search_policies(query: str) -> str:
    """Top approved (active) policies matching the query, as JSON."""
    words = set(re.findall(r"[a-z]{4,}", query.lower()))
    with SessionLocal() as db:
        scored = [(sum(w in f"{p.title} {p.content}".lower() for w in words), p)
                  for p in db.query(m.Policy).filter(m.Policy.is_active == True).all()]
        return json.dumps([{"title": p.title, "version": p.version, "content": p.content[:1500]}
                           for s, p in sorted(scored, key=lambda x: -x[0])[:3] if s])

@mcp.tool()
def get_ticket_status(ticket_id: str, user_id: str) -> str:
    """Status of the caller's own ticket."""
    with SessionLocal() as db:
        t = db.get(m.Ticket, ticket_id)
        return f"{t.status} ({t.priority})" if t and t.owner == user_id else "Not found"

@mcp.tool()
def add_ticket_comment(ticket_id: str, user_id: str, comment: str) -> str:
    """Comment on the caller's own ticket."""
    with SessionLocal() as db:
        t = db.get(m.Ticket, ticket_id)
        if not t or t.owner != user_id:
            return "Not found"
        db.add(m.CaseEvent(ticket_id=ticket_id, event_type="COMMENT", description=comment, user_id=user_id))
        db.commit()
        return "Added"

def call_tool(name, args):
    async def go():
        async with create_connected_server_and_client_session(mcp._mcp_server) as s:
            return (await s.call_tool(name, args)).content[0].text
    with ThreadPoolExecutor(1) as pool:  # safe inside FastAPI's running loop
        return pool.submit(asyncio.run, go()).result()

if __name__ == "__main__":
    mcp.run()
