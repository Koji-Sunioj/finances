from pprint import pprint

from fastapi import Request, Depends, APIRouter
from fastapi.responses import HTMLResponse, RedirectResponse

from utils.templates import templates
from utils.functions import (
    decode_token,
    tx,
    cursor,
    get_employment_contracts
)


shift_template = APIRouter(
    prefix="/contract/shift-template", dependencies=[Depends(decode_token)]
)


@shift_template.get("", response_class=HTMLResponse)
@tx
async def get_shift_template(request: Request):
    contracts = get_employment_contracts(request.state.user_id)

    return templates.TemplateResponse(
        request=request, name="shift-template.html", context={"contracts": contracts}
    )


@shift_template.post("", response_class=HTMLResponse)
@tx
async def create_shift_template(request: Request):
    payload = await request.form()
    insert_shift_template = "insert into shift_templates(expenditure_id,name,start_time,end_time) \
        values (%s,%s,%s,%s) returning shift_template_id;"
    cursor.execute(
        insert_shift_template,
        (
            payload["expenditure_id"],
            payload["name"],
            payload["start_time"],
            payload["end_time"],
        ),
    )
    shift_template_id = cursor.fetchone()["shift_template_id"]

    message = "shift template %s: %s created" % (
        shift_template_id,
        payload["name"],
    )

    return RedirectResponse(
        "/home/expenditures?message=%s" % message,
        status_code=303,
    )


@shift_template.get("/{shift_template_id}", response_class=HTMLResponse)
@tx
async def get_shift_template_tiem(request: Request, shift_template_id: int):
    contracts = get_employment_contracts(request.state.user_id)

    select_contract = "select shift_template_id, shift_templates.expenditure_id, shift_templates.name, \
        start_time,end_time from shift_templates join expenditures on expenditures.expenditure_id = shift_templates.expenditure_id  \
        where shift_template_id=%s and user_id=%s;"
    cursor.execute(select_contract, (shift_template_id, request.state.user_id))
    shift_template = cursor.fetchone()

    shift_template["contracts"] = contracts

    return templates.TemplateResponse(
        request=request, name="shift-template.html",
        context=shift_template
    )


@shift_template.post("/{shift_template_id}", response_class=HTMLResponse)
@tx
async def update_shift_template(request: Request, shift_template_id: int):
    payload = await request.form()
    update_shift_template = (
        "update shift_templates set expenditure_id=%s,name=%s,start_time=%s,end_time=%s \
            from expenditures where expenditures.expenditure_id = shift_templates.expenditure_id and shift_template_id=%s and user_id=%s;"
    )
    cursor.execute(
        update_shift_template,
        (
            payload["expenditure_id"],
            payload["name"],
            payload["start_time"],
            payload["end_time"],
            shift_template_id,
            request.state.user_id
        )
    )

    message = "shift template %s: %s updated" % (
        shift_template_id,
        payload["name"],
    )

    return RedirectResponse(
        "/home/expenditures?message=%s" % message,
        status_code=303,
    )


@shift_template.post("/{shift_template_id}/delete", response_class=HTMLResponse)
@tx
async def delete_contract(request: Request, shift_template_id: int):
    delete_shift_template = "delete from shift_templates using expenditures where expenditures.expenditure_id = shift_templates.expenditure_id \
        and shift_template_id=%s and user_id=%s returning shift_templates.name;"
    cursor.execute(delete_shift_template,
                   (shift_template_id, request.state.user_id))
    name = cursor.fetchone()["name"]
    message = "shift template %s: %s deleted" % (
        shift_template_id,
        name,
    )
    return RedirectResponse(
        "/home/expenditures?message=%s" % message,
        status_code=303,
    )
