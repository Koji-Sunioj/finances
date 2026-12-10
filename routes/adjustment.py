from pprint import pprint

from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi import Request, Depends, APIRouter

from utils.templates import templates
from utils.functions import (
    decode_token,
    tx,
    cursor,
    week_days,
    get_employment_contracts,
)

adjustment = APIRouter(
    prefix="/contract/adjustment", dependencies=[Depends(decode_token)]
)

@adjustment.get("", response_class=HTMLResponse)
@tx
async def get_adjustment(request: Request):
    contracts = get_employment_contracts(request.state.user_id)

    return templates.TemplateResponse(
        request=request, name="adjustment.html", context={"contracts": contracts, "week_days": week_days()}
    )


@adjustment.post("", response_class=HTMLResponse)
@tx
async def create_adjustment(request: Request):
    payload = await request.form()
    insert_shift_template = "insert into adjustments(expenditure_id,name,value,start_time,end_time) \
        values (%s,%s,%s,%s,%s) returning adjustment_id;"
    cursor.execute(
        insert_shift_template,
        (
            payload["expenditure_id"],
            payload["name"],
            payload["value"],
            payload["start_time"],
            payload["end_time"],
        ),
    )
    adjustment_id = cursor.fetchone()["adjustment_id"]
    form_days = payload.getlist("adjustment_days")

    insert_command = "insert into adjustment_days (adjustment_id,week_day) values"
    insert_days = ",".join(["(%s,%s)" % (adjustment_id, day)
                           for day in form_days])
    insert_adjustment_days = "%s %s;" % (insert_command, insert_days)
    cursor.execute(insert_adjustment_days)

    message = "adjustment %s: %s created" % (
        adjustment_id,
        payload["name"],
    )

    return RedirectResponse(
        "/home/expenditures?message=%s" % message,
        status_code=303,
    )


@adjustment.get("/{adjustment_id}", response_class=HTMLResponse)
@tx
async def get_adjustment_item(request: Request, adjustment_id: int):
    contracts = get_employment_contracts(request.state.user_id)

    select_adjustment = "select adjustments.adjustment_id, adjustments.expenditure_id, adjustments.name, \
        adjustments.value, start_time, end_time, json_agg(week_day) as days from adjustments \
        join expenditures on expenditures.expenditure_id = adjustments.expenditure_id \
        join adjustment_days on adjustment_days.adjustment_id = adjustments.adjustment_id \
        where adjustments.adjustment_id=%s and user_id=%s group by adjustments.adjustment_id;"

    cursor.execute(select_adjustment, (adjustment_id, request.state.user_id))
    adjustment = cursor.fetchone()

    adjustment["contracts"] = contracts

    form_week_days = week_days()

    for week_day in form_week_days:
        for expenditure_day in adjustment["days"]:
            if expenditure_day == week_day["value"]:
                week_day["selected"] = True

    adjustment["week_days"] = form_week_days

    return templates.TemplateResponse(
        request=request, name="adjustment.html",
        context=adjustment
    )


@adjustment.post("/{adjustment_id}", response_class=HTMLResponse)
@tx
async def update_adjustment(request: Request, adjustment_id: int):
    payload = await request.form()
    update_shift_template = (
        "update adjustments set expenditure_id=%s,name=%s,value=%s,start_time=%s,end_time=%s \
            from expenditures where expenditures.expenditure_id = adjustments.expenditure_id \
            and adjustment_id=%s and user_id=%s;"
    )
    cursor.execute(
        update_shift_template,
        (
            payload["expenditure_id"],
            payload["name"],
            payload["value"],
            payload["start_time"],
            payload["end_time"],
            adjustment_id,
            request.state.user_id
        )
    )

    delete_weekdays = "delete from adjustment_days where adjustment_id=%s;"
    cursor.execute(delete_weekdays, (adjustment_id,))

    form_days = payload.getlist("adjustment_days")

    insert_command = "insert into adjustment_days (adjustment_id,week_day) values"
    insert_days = ",".join(["(%s,%s)" % (adjustment_id, day)
                           for day in form_days])
    insert_adjustment_days = "%s %s;" % (insert_command, insert_days)
    cursor.execute(insert_adjustment_days)

    message = "adjustment %s: %s updated" % (
        adjustment_id,
        payload["name"],
    )

    return RedirectResponse(
        "/home/expenditures?message=%s" % message,
        status_code=303,
    )

@adjustment.post("/{adjustment_id}/delete", response_class=HTMLResponse)
@tx
async def update_adjustment(request: Request, adjustment_id: int):
    delete_adjustment = "delete from adjustments using expenditures where expenditures.expenditure_id = expenditures.expenditure_id \
        and adjustment_id=%s and user_id=%s returning adjustments.name;"
    cursor.execute(delete_adjustment,
                   (adjustment_id, request.state.user_id))
    name = cursor.fetchone()["name"]
    message = "adjustment %s: %s deleted" % (
        adjustment_id,
        name,
    )
    return RedirectResponse(
        "/home/expenditures?message=%s" % message,
        status_code=303,
    )