from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi import Request, Depends, APIRouter

from utils.functions import (
    decode_token,
    tx,
    cursor,
)

from templates import templates


employments = APIRouter(
    prefix="/home/employments", dependencies=[Depends(decode_token)]
)


@employments.get("", response_class=HTMLResponse)
@tx
async def get_employments(request: Request, message: str = None, sort: str = None, direction: str = None):
    direction_pointers = {"ascending": "asc", "descending": "desc"}
    sort_by = "order by %s %s" % (sort, direction_pointers[direction])

    select_employments = f"select contract_id,name,hourly,substring(modified::varchar,0,11) as modified \
        from contracts where user_id = %s {sort_by};"
    cursor.execute(select_employments, (request.state.user_id,))
    employments = cursor.fetchall()

    return templates.TemplateResponse(
        request=request,
        name="employments.html",
        context={"message": message, "employments": employments,
                 "sort": sort, "direction": direction}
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
    cursor.execute(insert_contract,
                   (payload["name"], payload["hourly"], request.state.user_id))
    contract_id = cursor.fetchone()["contract_id"]

    message = "contract %s: %s created" % (
        contract_id,
        payload["name"],
    )

    return RedirectResponse(
        "/home/employments?sort=name&direction=ascending&message=%s" % message,
        status_code=303,
    )


@employments.get("/contract/{contract_id}", response_class=HTMLResponse)
@tx
async def get_contract_item(request: Request, contract_id: int):
    select_contract = "select contract_id, name, hourly from contracts where user_id=%s and contract_id=%s;"
    cursor.execute(select_contract, (request.state.user_id, contract_id))
    contract = cursor.fetchone()

    return templates.TemplateResponse(
        request=request,
        name="contract.html",
        context=contract
    )


@employments.post("/contract/{contract_id}", response_class=HTMLResponse)
@tx
async def update_contract(request: Request, contract_id: int):
    payload = await request.form()
    update_contract = "update contracts set name=%s,hourly=%s where user_id=%s and contract_id=%s;"
    cursor.execute(update_contract,
                   (payload["name"], payload["hourly"], request.state.user_id, contract_id))

    message = "contract %s: %s updated" % (
        contract_id,
        payload["name"],
    )

    return RedirectResponse(
        "/home/employments?sort=name&direction=ascending&message=%s" % message,
        status_code=303,
    )

@employments.get("/shift-template", response_class=HTMLResponse)
async def get_shift_template(request: Request):
    select_contracts = "select contract_id, name from contracts where user_id=%s order by contract_id asc;"
    cursor.execute(select_contracts,(request.state.user_id,))
    contracts = cursor.fetchall()
    print(contracts)

    return templates.TemplateResponse(
        request=request,
        name="shift-template.html",
        context={"contracts":contracts}
    )
