from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi import Request, Depends, APIRouter

from utils.functions import (
    decode_token,
    tx,
    cursor,
)

from pprint import pprint
from templates import templates

employments = APIRouter(
    prefix="/home/employments", dependencies=[Depends(decode_token)]
)


@employments.get("", response_class=HTMLResponse)
@tx
async def get_employments(
    request: Request, message: str = None
):
    select_employments = "select contract_id,name,hourly,substring(modified::varchar,0,11) as modified \
        from contracts where user_id = %s order by name;"
    cursor.execute(select_employments, (request.state.user_id,))
    employments = cursor.fetchall()

    select_shift_templates = "select contracts.contract_id,contracts.name as contract_name,shift_templates.shift_template_id,\
            shift_templates.name as shift_template_name,start_time,end_time from shift_templates join contracts on \
            contracts.contract_id = shift_templates.contract_id where user_id=%s order by contract_name;"
    cursor.execute(select_shift_templates, (request.state.user_id,))
    shift_templates = cursor.fetchall()

    select_adjustments = "select contracts.contract_id,contracts.name as contract_name,adjustments.adjustment_id,\
        adjustment,adjustments.name as adjustment_name,start_time,end_time from adjustments join contracts on \
        contracts.contract_id = adjustments.contract_id where user_id=%s order by adjustment_name;"
    cursor.execute(select_adjustments, (request.state.user_id,))
    adjustments = cursor.fetchall()

    return templates.TemplateResponse(
        request=request,
        name="employments.html",
        context={
            "message": message,
            "shift_templates": shift_templates,
            "employments": employments,
            "adjustments": adjustments
        },
    )


@employments.get("/contract", response_class=HTMLResponse)
async def get_contract(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="contract.html",
    )


@employments.post("/contract", response_class=HTMLResponse)
@tx
async def create_contract(request: Request):
    payload = await request.form()
    insert_contract = "insert into contracts(name,hourly,user_id) values (%s,%s,%s) returning contract_id;"
    cursor.execute(
        insert_contract, (payload["name"],
                          payload["hourly"], request.state.user_id)
    )
    contract_id = cursor.fetchone()["contract_id"]

    message = "contract %s: %s created" % (
        contract_id,
        payload["name"],
    )

    return RedirectResponse(
        "/home/employments?message=%s" % message,
        status_code=303,
    )


@employments.get("/contract/{contract_id}", response_class=HTMLResponse)
@tx
async def get_contract_item(request: Request, contract_id: int):
    select_contract = "select contract_id, name, hourly from contracts where user_id=%s and contract_id=%s;"
    cursor.execute(select_contract, (request.state.user_id, contract_id))
    contract = cursor.fetchone()

    return templates.TemplateResponse(
        request=request, name="contract.html", context=contract
    )


@employments.post("/contract/{contract_id}", response_class=HTMLResponse)
@tx
async def update_contract(request: Request, contract_id: int):
    payload = await request.form()
    update_contract = (
        "update contracts set name=%s,hourly=%s where user_id=%s and contract_id=%s;"
    )
    cursor.execute(
        update_contract,
        (payload["name"], payload["hourly"],
         request.state.user_id, contract_id),
    )

    message = "contract %s: %s updated" % (
        contract_id,
        payload["name"],
    )

    return RedirectResponse(
        "/home/employments?message=%s" % message,
        status_code=303,
    )


@employments.post("/contract/{contract_id}/delete", response_class=HTMLResponse)
@tx
async def delete_contract(request: Request, contract_id: int):
    delete_contract = "delete from contracts where contract_id=%s and user_id=%s returning name;"
    cursor.execute(delete_contract, (contract_id, request.state.user_id))
    name = cursor.fetchone()["name"]
    message = "contract %s: %s deleted" % (
        contract_id,
        name,
    )
    return RedirectResponse(
        "/home/employments?message=%s" % message,
        status_code=303,
    )


@employments.get("/shift-template", response_class=HTMLResponse)
@tx
async def get_shift_template(request: Request):
    select_contracts = "select contract_id, name from contracts where user_id=%s order by contract_id asc;"
    cursor.execute(select_contracts, (request.state.user_id,))
    contracts = cursor.fetchall()

    return templates.TemplateResponse(
        request=request, name="shift-template.html", context={"contracts": contracts}
    )


@employments.post("/shift-template", response_class=HTMLResponse)
@tx
async def create_shift_template(request: Request):
    payload = await request.form()
    insert_shift_template = "insert into shift_templates(contract_id,name,start_time,end_time) \
        values (%s,%s,%s,%s) returning shift_template_id;"
    cursor.execute(
        insert_shift_template,
        (
            payload["contract_id"],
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
        "/home/employments?message=%s" % message,
        status_code=303,
    )


@employments.get("/shift-template/{shift_template_id}", response_class=HTMLResponse)
@tx
async def get_shift_template_tiem(request: Request, shift_template_id: int):
    select_contracts = "select contract_id, name from contracts where user_id=%s order by contract_id asc;"
    cursor.execute(select_contracts, (request.state.user_id,))
    contracts = cursor.fetchall()

    select_contract = "select shift_template_id, shift_templates.contract_id, shift_templates.name, \
        start_time,end_time from shift_templates join contracts on contracts.contract_id = shift_templates.contract_id  \
        where shift_template_id=%s and user_id=%s;"
    cursor.execute(select_contract, (shift_template_id, request.state.user_id))
    shift_template = cursor.fetchone()

    shift_template["contracts"] = contracts

    return templates.TemplateResponse(
        request=request, name="shift-template.html",
        context=shift_template
    )


@employments.post("/shift-template/{shift_template_id}", response_class=HTMLResponse)
@tx
async def update_shift_template(request: Request, shift_template_id: int):
    payload = await request.form()
    update_shift_template = (
        "update shift_templates set contract_id=%s,name=%s,start_time=%s,end_time=%s \
            from contracts where contracts.contract_id = shift_templates.contract_id and shift_template_id=%s and user_id=%s;"
    )
    cursor.execute(
        update_shift_template,
        (
            payload["contract_id"],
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
        "/home/employments?message=%s" % message,
        status_code=303,
    )


@employments.post("/shift-template/{shift_template_id}/delete", response_class=HTMLResponse)
@tx
async def delete_contract(request: Request, shift_template_id: int):
    delete_shift_template = "delete from shift_templates using contracts where contracts.contract_id = shift_templates.contract_id \
        and shift_template_id=%s and user_id=%s returning shift_templates.name;"
    cursor.execute(delete_shift_template,
                   (shift_template_id, request.state.user_id))
    name = cursor.fetchone()["name"]
    message = "contract %s: %s deleted" % (
        shift_template_id,
        name,
    )
    return RedirectResponse(
        "/home/employments?message=%s" % message,
        status_code=303,
    )


@employments.get("/adjustment", response_class=HTMLResponse)
@tx
async def get_adjustment(request: Request):
    select_contracts = "select contract_id, name from contracts where user_id=%s order by contract_id asc;"
    cursor.execute(select_contracts, (request.state.user_id,))
    contracts = cursor.fetchall()

    return templates.TemplateResponse(
        request=request, name="adjustment.html", context={"contracts": contracts}
    )


@employments.post("/adjustment", response_class=HTMLResponse)
@tx
async def create_adjustment(request: Request):
    payload = await request.form()
    insert_shift_template = "insert into adjustments(contract_id,name,adjustment,start_time,end_time) \
        values (%s,%s,%s,%s,%s) returning adjustment_id;"
    cursor.execute(
        insert_shift_template,
        (
            payload["contract_id"],
            payload["name"],
            payload["adjustment"],
            payload["start_time"],
            payload["end_time"],
        ),
    )
    adjustment_id = cursor.fetchone()["adjustment_id"]

    message = "adjustment %s: %s created" % (
        adjustment_id,
        payload["name"],
    )

    return RedirectResponse(
        "/home/employments?message=%s" % message,
        status_code=303,
    )


@employments.get("/adjustment/{adjustment_id}", response_class=HTMLResponse)
@tx
async def get_adjustment_tiem(request: Request, adjustment_id: int):
    select_contracts = "select contract_id, name from contracts where user_id=%s order by contract_id asc;"
    cursor.execute(select_contracts, (request.state.user_id,))
    contracts = cursor.fetchall()

    select_adjustment = "select adjustment_id, adjustments.contract_id, adjustments.name, adjustment, \
        start_time, end_time from adjustments join contracts on contracts.contract_id = adjustments.contract_id  \
        where adjustment_id=%s and user_id=%s;"
    cursor.execute(select_adjustment, (adjustment_id, request.state.user_id))
    adjustment = cursor.fetchone()

    adjustment["contracts"] = contracts

    return templates.TemplateResponse(
        request=request, name="adjustment.html",
        context=adjustment
    )


@employments.post("/adjustment/{adjustment_id}", response_class=HTMLResponse)
@tx
async def update_adjustment(request: Request, adjustment_id: int):
    payload = await request.form()
    update_shift_template = (
        "update adjustments set contract_id=%s,name=%s,adjustment=%s,start_time=%s,end_time=%s \
            from contracts where contracts.contract_id = adjustments.contract_id and adjustment_id=%s and user_id=%s;"
    )
    cursor.execute(
        update_shift_template,
        (
            payload["contract_id"],
            payload["name"],
            payload["adjustment"],
            payload["start_time"],
            payload["end_time"],
            adjustment_id,
            request.state.user_id
        )
    )

    message = "adjustment %s: %s updated" % (
        adjustment_id,
        payload["name"],
    )

    return RedirectResponse(
        "/home/employments?message=%s" % message,
        status_code=303,
    )


@employments.post("/adjustment/{adjustment_id}/delete", response_class=HTMLResponse)
@tx
async def delete_adjustment(request: Request, adjustment_id: int):
    delete_adjustment = "delete from adjustments using contracts where contracts.contract_id = adjustments.contract_id \
        and adjustment_id=%s and user_id=%s returning adjustments.name;"
    cursor.execute(delete_adjustment, (adjustment_id, request.state.user_id))
    name = cursor.fetchone()["name"]
    message = "adjustment %s: %s deleted" % (
        adjustment_id,
        name,
    )
    return RedirectResponse(
        "/home/employments?message=%s" % message,
        status_code=303,
    )
