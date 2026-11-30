"""Account pages: profile, injuries, body measurements, units and account deletion."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Form, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.dependencies import get_account_service, get_current_user, get_templates
from app.models import User
from app.routes.forms import clear_session_cookie, error_messages, optional_float
from app.schemas.account import (
    BodyArea,
    BodyMeasurementsInput,
    Equipment,
    Injury,
    InjuryStatus,
    ProfileData,
    Side,
    UnitSystem,
    WallType,
)
from app.services.accounts import AccountService
from app.services.units import cm_to_feet_inches, for_display, kg_to_pounds, to_metric

router = APIRouter(prefix="/account")

Templates = Annotated[Jinja2Templates, Depends(get_templates)]
Accounts = Annotated[AccountService, Depends(get_account_service)]
CurrentUser = Annotated[User, Depends(get_current_user)]


def _redirect(url: str = "/account?saved=1") -> RedirectResponse:
    return RedirectResponse(url, status_code=status.HTTP_303_SEE_OTHER)


def _owner(user: User) -> int:
    assert user.id is not None
    return user.id


def _body_form_values(accounts: AccountService, owner_id: int, units: UnitSystem) -> dict[str, Any]:
    body = accounts.get_body(owner_id)
    if body is None:
        return {}
    if units is UnitSystem.METRIC:
        return {k: round(v, 1) for k, v in body.model_dump().items() if v is not None}
    height_ft, height_in = cm_to_feet_inches(body.height_cm)
    values: dict[str, Any] = {"height_ft": height_ft, "height_in": height_in}
    if body.arm_span_cm:
        values["arm_span_ft"], values["arm_span_in"] = cm_to_feet_inches(body.arm_span_cm)
    if body.weight_kg:
        values["weight_lb"] = kg_to_pounds(body.weight_kg)
    return values


def _page(
    request: Request,
    templates: Jinja2Templates,
    accounts: AccountService,
    user: User,
    errors: list[str] | None = None,
) -> Response:
    owner_id = _owner(user)
    units = UnitSystem(user.units)
    body = accounts.get_body(owner_id)
    context = {
        "user": user,
        "profile": accounts.get_profile(owner_id),
        "units": units,
        "body_display": for_display(body, units) if body else None,
        "body_values": _body_form_values(accounts, owner_id, units),
        "errors": errors or [],
        "saved": request.query_params.get("saved") == "1",
        "welcome": request.query_params.get("welcome") == "1",
        "wall_types": list(WallType),
        "equipment_options": list(Equipment),
        "body_areas": list(BodyArea),
        "sides": list(Side),
        "statuses": list(InjuryStatus),
    }
    code = status.HTTP_400_BAD_REQUEST if errors else status.HTTP_200_OK
    return templates.TemplateResponse(request, "account/account.html", context, status_code=code)


@router.get("", response_class=HTMLResponse)
def account_page(
    request: Request, templates: Templates, accounts: Accounts, user: CurrentUser
) -> Response:
    """Show the user's own profile and measurements (REQ-ACC-002, REQ-ACC-003).

    Args:
        request: The current request.
        templates: The template renderer.
        accounts: The account service.
        user: The logged-in user.

    Returns:
        The account page.
    """
    return _page(request, templates, accounts, user)


@router.post("/profile")
def update_profile(
    accounts: Accounts,
    user: CurrentUser,
    wall_type: Annotated[str, Form()] = "",
    equipment: Annotated[list[Equipment] | None, Form()] = None,
) -> Response:
    """Save wall type and equipment, keeping injuries (REQ-ACC-001, REQ-ACC-003).

    Args:
        accounts: The account service.
        user: The logged-in user.
        wall_type: Chosen wall type, or blank for none.
        equipment: Ticked equipment items.

    Returns:
        A redirect back to the account page.
    """
    current = accounts.get_profile(_owner(user))
    data = ProfileData(
        wall_type=WallType(wall_type) if wall_type else None,
        equipment=equipment or [],
        injuries=current.injuries,
    )
    accounts.update_profile(_owner(user), data)
    return _redirect()


@router.post("/injuries")
def add_injury(
    accounts: Accounts,
    user: CurrentUser,
    area: Annotated[BodyArea, Form()],
    side: Annotated[Side, Form()],
    injury_status: Annotated[InjuryStatus, Form(alias="status")],
    note: Annotated[str, Form(max_length=200)] = "",
) -> Response:
    """Add an injury to the history (REQ-ACC-001, REQ-ACC-003).

    Args:
        accounts: The account service.
        user: The logged-in user.
        area: Body area affected.
        side: Side affected.
        injury_status: Current, recovering or past.
        note: Optional short note.

    Returns:
        A redirect back to the account page.
    """
    accounts.add_injury(
        _owner(user), Injury(area=area, side=side, status=injury_status, note=note.strip())
    )
    return _redirect()


@router.post("/injuries/{index}/delete")
def remove_injury(accounts: Accounts, user: CurrentUser, index: int) -> Response:
    """Remove an injury from the history (REQ-ACC-003).

    Args:
        accounts: The account service.
        user: The logged-in user.
        index: Position of the injury in the list.

    Returns:
        A redirect back to the account page.
    """
    accounts.remove_injury(_owner(user), index)
    return _redirect()


@router.post("/body")
def update_body(
    request: Request,
    templates: Templates,
    accounts: Accounts,
    user: CurrentUser,
    units: Annotated[UnitSystem, Form()],
    height_cm: Annotated[str, Form()] = "",
    weight_kg: Annotated[str, Form()] = "",
    arm_span_cm: Annotated[str, Form()] = "",
    height_ft: Annotated[str, Form()] = "",
    height_in: Annotated[str, Form()] = "",
    weight_lb: Annotated[str, Form()] = "",
    arm_span_ft: Annotated[str, Form()] = "",
    arm_span_in: Annotated[str, Form()] = "",
) -> Response:
    """Save body measurements entered in either unit system (REQ-BODY-001).

    Args:
        request: The current request.
        templates: The template renderer.
        accounts: The account service.
        user: The logged-in user.
        units: The unit system the values were entered in.
        height_cm: Height in cm (metric form).
        weight_kg: Weight in kg (metric form, optional).
        arm_span_cm: Arm span in cm (metric form, optional).
        height_ft: Height feet (imperial form).
        height_in: Height inches (imperial form).
        weight_lb: Weight in lb (imperial form, optional).
        arm_span_ft: Arm span feet (imperial form, optional).
        arm_span_in: Arm span inches (imperial form, optional).

    Returns:
        A redirect back to the account page, or the page with errors.
    """
    try:
        entered = BodyMeasurementsInput(
            units=units,
            height_cm=optional_float(height_cm),
            weight_kg=optional_float(weight_kg),
            arm_span_cm=optional_float(arm_span_cm),
            height_ft=optional_float(height_ft),
            height_in=optional_float(height_in),
            weight_lb=optional_float(weight_lb),
            arm_span_ft=optional_float(arm_span_ft),
            arm_span_in=optional_float(arm_span_in),
        )
        measurements = to_metric(entered)
    except (ValidationError, ValueError) as error:
        return _page(request, templates, accounts, user, error_messages(error))
    accounts.update_body(_owner(user), measurements)
    return _redirect()


@router.post("/units")
def set_units(
    accounts: Accounts, user: CurrentUser, units: Annotated[UnitSystem, Form()]
) -> Response:
    """Switch between metric and imperial display (REQ-BODY-001).

    Args:
        accounts: The account service.
        user: The logged-in user.
        units: The chosen unit system.

    Returns:
        A redirect back to the account page.
    """
    accounts.set_units(_owner(user), units)
    return _redirect("/account")


@router.post("/delete")
def delete_account(
    request: Request,
    templates: Templates,
    accounts: Accounts,
    user: CurrentUser,
    confirm_email: Annotated[str, Form()] = "",
) -> Response:
    """Delete the account and all its data, after the user types their email (REQ-ACC-004).

    Args:
        request: The current request.
        templates: The template renderer.
        accounts: The account service.
        user: The logged-in user.
        confirm_email: The email typed to confirm.

    Returns:
        A redirect home, or the account page with an error.
    """
    if confirm_email.strip().lower() != user.email:
        errors = ["To delete your account, type your email address exactly."]
        return _page(request, templates, accounts, user, errors)
    accounts.delete_account(_owner(user))
    response = _redirect("/?deleted=1")
    clear_session_cookie(response)
    return response
