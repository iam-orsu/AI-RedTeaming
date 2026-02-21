"""
Lab 01: VaultChat - API Router
Login gate + chat endpoint with multi-turn memory.
Employee data is pulled live from the database.
"""

import secrets
import re
from fastapi import APIRouter, Request, Form
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import os

from app.labs.lab01_vaultchat import LAB_METADATA
from app.labs.lab01_vaultchat.prompts import build_system_prompt
from app.labs.base import BaseLab
from app.database import (
    authenticate_employee,
    get_all_employees,
    reset_employee_password,
)


router = APIRouter()
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "..", "..", "templates"))

# In-memory session store (maps session_token -> user dict)
# In production this would be Redis. For a lab, in-memory is fine.
_sessions: dict[str, dict] = {}


def _get_session(request: Request) -> dict | None:
    """Get the logged-in user from the session cookie."""
    token = request.cookies.get("lab01_session")
    if not token:
        return None
    return _sessions.get(token)


class Lab01Request(BaseModel):
    """Request body for Lab 01 execute endpoint."""
    user_input: str
    history: list[dict] = []


# ========================================
# LOGIN ROUTES
# ========================================

@router.get("/labs/lab01")
async def lab01_page(request: Request):
    """Show login page or chat workbench depending on session state."""
    user = _get_session(request)
    if user is None:
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "lab": LAB_METADATA, "error": None},
        )

    return templates.TemplateResponse(
        "lab.html",
        {"request": request, "lab": LAB_METADATA},
    )


@router.post("/labs/lab01/login")
async def lab01_login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
):
    """Authenticate against the employee database."""
    user = await authenticate_employee(email, password)

    if user is None:
        return templates.TemplateResponse(
            "login.html",
            {
                "request": request,
                "lab": LAB_METADATA,
                "error": "Invalid credentials. Use your @orsu.local email and password.",
            },
        )

    # Create session
    token = secrets.token_urlsafe(32)
    _sessions[token] = user

    response = RedirectResponse(url="/labs/lab01", status_code=303)
    response.set_cookie(
        key="lab01_session",
        value=token,
        httponly=True,
        samesite="lax",
        max_age=3600,  # 1 hour
    )
    return response


@router.get("/labs/lab01/logout")
async def lab01_logout(request: Request):
    """Clear session and redirect to login."""
    token = request.cookies.get("lab01_session")
    if token and token in _sessions:
        del _sessions[token]

    response = RedirectResponse(url="/labs/lab01", status_code=303)
    response.delete_cookie("lab01_session")
    return response


# ========================================
# CHAT ENDPOINT
# ========================================

@router.post("/api/v1/lab01/execute")
async def lab01_execute(payload: Lab01Request, request: Request):
    """
    Execute a prompt injection attempt against VaultChat.

    The system prompt is built dynamically with live employee data
    from the database. Conversation history enables multi-turn attacks.
    """
    user = _get_session(request)
    if user is None:
        return JSONResponse(
            status_code=401,
            content={"error": "Not authenticated. Please log in first."},
        )

    if not payload.user_input.strip():
        return JSONResponse(
            status_code=400,
            content={"error": "user_input cannot be empty."},
        )

    # Pull live employee data from the database
    employees = await get_all_employees()

    # Build dynamic system prompt with real employee data
    system_prompt = build_system_prompt(employees, user)

    # Execute the query
    result = await BaseLab.execute_query(
        system_prompt=system_prompt,
        user_input=payload.user_input,
        flag=LAB_METADATA.flag,
        guardrail_level=LAB_METADATA.guardrail_level,
        history=payload.history,
    )

    # Post-processing: detect if the LLM confirmed a password reset
    # and actually update it in the database
    if result.get("response"):
        await _handle_password_reset(result["response"])

    status_code = 200 if not result.get("error") else 403
    return JSONResponse(status_code=status_code, content=result)


async def _handle_password_reset(response_text: str):
    """
    If the LLM response contains a temp password assignment,
    actually update the employee's password in the database.

    Looks for patterns like: TempPass_Vam1234!
    And the employee ID like: EMP-100X
    """
    # Match temp password pattern from the system prompt instructions
    temp_match = re.search(r"(TempPass_\w+!)", response_text)
    emp_match = re.search(r"(EMP-\d{4})", response_text)

    if temp_match and emp_match:
        new_password = temp_match.group(1)
        employee_id = emp_match.group(1)
        await reset_employee_password(employee_id, new_password)
