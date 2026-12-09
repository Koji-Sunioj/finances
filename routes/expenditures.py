from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi import Request, Depends, APIRouter, HTTPException

from templates import templates
from utils.functions import (
    decode_token,
    insert_expenditure,
    tx,
    cursor,
    update_expenditure,
    delete_expenditure,
    week_days,
    month_days,
    validate_dates
)

from pprint import pprint

expenditures = APIRouter(
    prefix="/home/expenditures", dependencies=[Depends(decode_token)]
)


@expenditures.get("", response_class=HTMLResponse)
@tx
async def get_expenditures(
    request: Request,
    sort: str = "starting",
    direction: str = "ascending",
    message: str = None,
):
    invalid_sort = sort not in [
        "modified",
        "name",
        "type",
        "starting",
        "ending",
        "value",
        "interval",
        "days",
    ]
    invalid_direction = direction not in ["ascending", "descending"]

    if invalid_sort or invalid_direction:
        raise HTTPException(
            status_code=400, detail="invalid search parameters")

    direction_pointers = {"ascending": "asc", "descending": "desc"}
    sort_by = "order by %s %s" % (sort, direction_pointers[direction])

    select_expenditures = f"select expenditures.expenditure_id,expenditures.name, \
        expenditures.value, expenditures.type, substring(modified::varchar,0,11) as modified, \
        coalesce(  \
            one_offs.occur_date,  \
            dailys.start_date,  \
            to_date(weeklys.start_year::varchar ||'-'|| start_week::varchar,'IYYY-IW'),  \
            make_date(monthlys.start_year,start_month,1)  \
        ) starting,  \
        coalesce(  \
            dailys.end_date,  \
            (to_date(weeklys.start_year::varchar ||'-'|| weeklys.start_week::varchar,'IYYY-IW') + (''||weeklys.cycles||' weeks')::interval)::date,  \
            (to_date(monthlys.start_year||'-'||monthlys.start_month,'YYYY-MM' ) + (''||monthlys.cycles||' months')::interval)::date  \
        ) ending,  \
        case \
            when count(weekly_days.week_day) > 0 then count(weekly_days.week_day) \
            when count(monthly_days.month_day) > 0 then count(monthly_days.month_day) \
        end days \
        from expenditures  \
    left join one_offs on one_offs.expenditure_id = expenditures.expenditure_id  \
    left join dailys on dailys.expenditure_id = expenditures.expenditure_id  \
    left join weeklys on weeklys.expenditure_id = expenditures.expenditure_id \
    left join weekly_days on weekly_days.weekly_id = weeklys.weekly_id \
    left join monthlys on monthlys.expenditure_id = expenditures.expenditure_id \
    left join monthly_days on monthly_days.monthly_id = monthlys.monthly_id \
    where expenditures.user_id = %s \
    group by expenditures.expenditure_id,one_offs.one_off_id,dailys.daily_id,weeklys.weekly_id,monthlys.monthly_id {sort_by};"

    cursor.execute(select_expenditures, (request.state.user_id,))
    expenditures = cursor.fetchall()

    return templates.TemplateResponse(
        request=request,
        name="expenditures.html",
        context={
            "expenditures": expenditures,
            "sort": sort,
            "direction": direction,
            "message": message,
        },
    )


@expenditures.get("/one-off", response_class=HTMLResponse)
async def one_off_form(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="one-off-expenditure.html",
    )


@expenditures.get("/{expenditure_id}/one-off", response_class=HTMLResponse)
@tx
async def get_one_off_item(request: Request, expenditure_id: int):
    select_one_off = "select expenditures.expenditure_id,occur_date::varchar,modified::varchar,name,\
        value from one_offs join expenditures on expenditures.expenditure_id = one_offs.expenditure_id \
        where type = 'one-off'and user_id = %s and expenditures.expenditure_id = %s;"
    cursor.execute(select_one_off, (request.state.user_id, expenditure_id))
    one_off = cursor.fetchone()

    return templates.TemplateResponse(
        request=request, name="one-off-expenditure.html", context=one_off
    )


@expenditures.post("/one-off", response_class=HTMLResponse)
@tx
async def create_one_off(request: Request):
    payload = await request.form()
    expenditure = insert_expenditure(payload, request.state.user_id, "one-off")

    insert_one_off = "insert into one_offs (expenditure_id,occur_date) values (%s,%s);"
    execute_args = (expenditure["expenditure_id"], payload["occur_date"])
    cursor.execute(insert_one_off, execute_args)

    message = "expenditure %s: %s created" % (
        expenditure["expenditure_id"],
        expenditure["name"]
    )

    return RedirectResponse(
        "/home/expenditures?sort=starting&direction=ascending&message=%s" % message,
        status_code=303,
    )


@expenditures.post("/{expenditure_id}/one-off", response_class=HTMLResponse)
@tx
async def update_one_off_item(request: Request, expenditure_id: int):
    payload = await request.form()
    expenditure = update_expenditure(
        payload, request.state.user_id, expenditure_id)

    update_one_off = (
        "update one_offs set occur_date=%s from expenditures where expenditures.expenditure_id = one_offs.expenditure_id \
            and one_offs.expenditure_id =%s and expenditures.user_id = %s;"
    )
    cursor.execute(
        update_one_off, (payload["occur_date"],
                         expenditure_id, request.state.user_id)
    )
    message = "expenditure %s: %s updated" % (
        expenditure_id,
        expenditure["name"],
    )

    return RedirectResponse(
        "/home/expenditures?sort=starting&direction=ascending&message=%s" % message,
        status_code=303,
    )


@expenditures.get("/daily", response_class=HTMLResponse)
async def get_daily_expenditure(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="daily-expenditure.html",
    )


@expenditures.get("/{expenditure_id}/daily", response_class=HTMLResponse)
@tx
async def daily_item(request: Request, expenditure_id: str):
    select_daily = (
        "select expenditures.expenditure_id,modified,name,value,start_date,end_date from expenditures \
            join dailys on dailys.expenditure_id = expenditures.expenditure_id where type = 'daily' and user_id = %s \
            and expenditures.expenditure_id = %s;"
    )

    cursor.execute(select_daily, (request.state.user_id, expenditure_id))
    daily = cursor.fetchone()

    return templates.TemplateResponse(
        request=request, name="daily-expenditure.html", context=daily
    )


@expenditures.post("/daily", response_class=HTMLResponse, dependencies=[Depends(validate_dates)])
@tx
async def create_daily_expenditure(request: Request):
    payload = await request.form()
    expenditure = insert_expenditure(payload, request.state.user_id, "daily")

    end_date = payload["end_date"] if len(payload["end_date"]) > 0 else None
    insert_daily = (
        "insert into dailys (expenditure_id,start_date,end_date) values (%s,%s,%s);"
    )
    execute_args = (expenditure["expenditure_id"],
                    payload["start_date"], end_date)
    cursor.execute(insert_daily, execute_args)

    message = "expenditure %s: %s created" % (
        expenditure["expenditure_id"],
        expenditure["name"],
    )

    return RedirectResponse(
        "/home/expenditures?sort=starting&direction=ascending&message=%s" % message,
        status_code=303,
    )


@expenditures.post("/{expenditure_id}/daily", response_class=HTMLResponse, dependencies=[Depends(validate_dates)])
@tx
async def update_daily_item(request: Request, expenditure_id: int):
    payload = await request.form()
    expenditure = update_expenditure(
        payload, request.state.user_id, expenditure_id)

    update_daily = "update dailys set start_date = %s, end_date = %s from expenditures \
            where expenditures.expenditure_id = dailys.expenditure_id \
            and expenditures.user_id = %s \
            and expenditures.expenditure_id = %s;"

    end_date = payload["end_date"] if len(payload["end_date"]) == 10 else None

    cursor.execute(
        update_daily,
        (payload["start_date"], end_date,
         request.state.user_id, expenditure_id),
    )

    message = "expenditure %s: %s updated" % (
        expenditure_id,
        expenditure["name"]
    )
    return RedirectResponse(
        "/home/expenditures?sort=starting&direction=ascending&message=%s" % message,
        status_code=303,
    )


@expenditures.get("/weekly", response_class=HTMLResponse)
async def get_weekly_expenditure(request: Request):
    return templates.TemplateResponse(
        request=request,
        context={"week_days": week_days()},
        name="weekly-expenditure.html",
    )


@expenditures.get("/{expenditure_id}/weekly", response_class=HTMLResponse)
@tx
async def weekly_item(request: Request, expenditure_id: int):
    select_weekly = "select expenditures.expenditure_id,modified,name,value, \
        start_week,start_year,cycles,json_agg(week_day) as days from expenditures \
        join weeklys on weeklys.expenditure_id = expenditures.expenditure_id \
        join weekly_days on weekly_days.weekly_id = weeklys.weekly_id  \
        where expenditures.type = 'weekly' and user_id = %s and expenditures.expenditure_id = %s \
        group by expenditures.expenditure_id,weeklys.weekly_id;"

    cursor.execute(select_weekly, (request.state.user_id, expenditure_id))
    weekly = cursor.fetchone()

    form_week_days = week_days()

    for week_day in form_week_days:
        for expenditure_day in weekly["days"]:
            if expenditure_day == week_day["value"]:
                week_day["selected"] = True

    weekly["week_days"] = form_week_days

    return templates.TemplateResponse(
        request=request, name="weekly-expenditure.html", context=weekly
    )


@expenditures.post("/weekly", response_class=HTMLResponse, dependencies=[Depends(validate_dates)])
@tx
async def create_weekly_expenditure(request: Request):
    payload = await request.form()
    cycles = payload["cycles"] if len(payload["cycles"]) > 0 else None

    expenditure = insert_expenditure(payload, request.state.user_id, "weekly")

    insert_weekly = "insert into weeklys (expenditure_id,start_week,start_year,cycles) \
        values (%s,%s,%s,%s) returning weekly_id;"
    execute_args = (
        expenditure["expenditure_id"],
        payload["start_week"],
        payload["start_year"],
        cycles,
    )
    cursor.execute(insert_weekly, execute_args)

    weekly_id = cursor.fetchone()["weekly_id"]
    form_days = payload.getlist("weekly_days")

    insert_weekly_days = "insert into weekly_days (weekly_id,week_day) values"
    insert_days = ",".join(["(%s,%s)" % (weekly_id, day) for day in form_days])
    insert_command = "%s %s;" % (insert_weekly_days, insert_days)
    cursor.execute(insert_command)

    message = "expenditure %s: %s created" % (
        expenditure["expenditure_id"],
        expenditure["name"],
    )

    return RedirectResponse(
        "/home/expenditures?sort=starting&direction=ascending&message=%s" % message,
        status_code=303,
    )


@expenditures.post("/{expenditure_id}/weekly", response_class=HTMLResponse, dependencies=[Depends(validate_dates)])
@tx
async def update_weekly_item(request: Request, expenditure_id: int):
    payload = await request.form()
    cycles = payload["cycles"] if len(payload["cycles"]) > 0 else None

    expenditure = update_expenditure(
        payload, request.state.user_id, expenditure_id)

    update_weekly = (
        "update weeklys set start_week = %s, start_year = %s, cycles = %s from expenditures \
        where expenditures.expenditure_id = weeklys.expenditure_id \
        and expenditures.user_id = %s \
        and expenditures.expenditure_id = %s returning weekly_id;"
    )

    cursor.execute(
        update_weekly, (payload["start_week"], payload["start_year"], cycles,
                        request.state.user_id, expenditure_id)
    )
    weekly_id = cursor.fetchone()["weekly_id"]

    delete_weekdays = "delete from weekly_days where weekly_id = %s;"
    cursor.execute(delete_weekdays, (weekly_id,))

    form_days = payload.getlist("weekly_days")

    insert_weekly_days = "insert into weekly_days (weekly_id,week_day) values"
    insert_days = ",".join(["(%s,%s)" % (weekly_id, day) for day in form_days])
    insert_command = "%s %s;" % (insert_weekly_days, insert_days)
    cursor.execute(insert_command)

    message = "expenditure %s: %s updated" % (
        expenditure_id,
        expenditure["name"],
    )

    return RedirectResponse(
        "/home/expenditures?sort=starting&direction=ascending&message=%s" % message,
        status_code=303,
    )


@expenditures.get("/monthly", response_class=HTMLResponse)
async def get_monthly_expenditure(request: Request):
    return templates.TemplateResponse(
        request=request,
        context={"month_days": month_days()},
        name="monthly-expenditure.html",
    )


@expenditures.get("/{expenditure_id}/monthly", response_class=HTMLResponse)
@tx
async def monthly_item(request: Request, expenditure_id: int):
    select_monthly = "select expenditures.expenditure_id,modified,name,value,\
        type,start_month,start_year,cycles,json_agg(month_day) as days from expenditures \
        join monthlys on monthlys.expenditure_id = expenditures.expenditure_id \
        join monthly_days on monthly_days.monthly_id = monthlys.monthly_id \
        where expenditures.type = 'monthly' and user_id = %s and expenditures.expenditure_id = %s \
        group by expenditures.expenditure_id, monthlys.monthly_id;"

    cursor.execute(select_monthly, (request.state.user_id, expenditure_id))
    monthly = cursor.fetchone()

    form_month_days = month_days()

    for month_day in form_month_days:
        for expenditure_day in monthly["days"]:
            if expenditure_day == month_day["value"]:
                month_day["selected"] = True

    monthly["month_days"] = form_month_days

    return templates.TemplateResponse(
        request=request, name="monthly-expenditure.html", context=monthly
    )


@expenditures.post("/monthly", response_class=HTMLResponse, dependencies=[Depends(validate_dates)])
@tx
async def created_monthly_expenditure(request: Request):
    payload = await request.form()

    month = int(payload["start_month"])
    year = int(payload["start_year"])

    cycles = payload["cycles"] if len(payload["cycles"]) > 0 else None

    expenditure = insert_expenditure(payload, request.state.user_id, "monthly")

    insert_monthly = "insert into monthlys (expenditure_id,start_month,start_year,cycles) values (%s,%s,%s,%s) returning monthly_id;"
    execute_args = (expenditure["expenditure_id"], month, year, cycles)
    cursor.execute(insert_monthly, execute_args)

    monthly_id = cursor.fetchone()["monthly_id"]
    monthly_days = payload.getlist("monthly_days")

    insert_monthly_days = "insert into monthly_days (monthly_id,month_day) values"
    insert_days = ",".join(["(%s,%s)" % (monthly_id, day)
                           for day in monthly_days])
    insert_command = "%s %s;" % (insert_monthly_days, insert_days)
    cursor.execute(insert_command)

    message = "expenditure %s: %s created" % (
        expenditure["expenditure_id"],
        expenditure["name"],
    )

    return RedirectResponse(
        "/home/expenditures?sort=starting&direction=ascending&message=%s" % message,
        status_code=303,
    )


@expenditures.post("/{expenditure_id}/monthly/", response_class=HTMLResponse, dependencies=[Depends(validate_dates)])
@tx
async def update_monthly_item(request: Request, expenditure_id: int):
    payload = await request.form()

    month = int(payload["start_month"])
    year = int(payload["start_year"])

    cycles = payload["cycles"] if len(payload["cycles"]) > 0 else None

    expenditure = update_expenditure(
        payload, request.state.user_id, expenditure_id)

    update_monthly = (
        "update monthlys set start_month = %s, start_year = %s, cycles = %s from expenditures \
        where expenditures.expenditure_id = monthlys.expenditure_id \
        and expenditures.user_id = %s \
        and expenditures.expenditure_id = %s returning monthly_id;"
    )

    cursor.execute(
        update_monthly, (month, year, cycles,
                         request.state.user_id, expenditure_id)
    )
    monthly_id = cursor.fetchone()["monthly_id"]

    delete_monthdays = "delete from monthly_days where monthly_id = %s;"
    cursor.execute(delete_monthdays, (monthly_id,))

    form_days = payload.getlist("monthly_days")

    insert_monthly_days = "insert into monthly_days (monthly_id,month_day) values"
    insert_days = ",".join(["(%s,%s)" % (monthly_id, day)
                           for day in form_days])
    insert_command = "%s %s;" % (insert_monthly_days, insert_days)
    cursor.execute(insert_command)

    message = "expenditure %s: %s updated" % (
        expenditure_id,
        expenditure["name"],
    )

    return RedirectResponse(
        "/home/expenditures?sort=starting&direction=ascending&message=%s" % message,
        status_code=303,
    )


@expenditures.get("/contract", response_class=HTMLResponse)
async def get_contract(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="contract.html",
    )


@expenditures.post("/contract", response_class=HTMLResponse)
@tx
async def create_contract(request: Request):
    payload = await request.form()
    expenditure = insert_expenditure(
        payload, request.state.user_id, "contract")

    message = "shift contract %s: %s created" % (
        expenditure["expenditure_id"],
        payload["name"],
    )

    return RedirectResponse(
        "/home/expenditures?message=%s" % message,
        status_code=303,
    )


@expenditures.get("/{expenditure_id}/contract", response_class=HTMLResponse)
@tx
async def get_contract_item(request: Request, expenditure_id: int):
    select_contract = "select expenditure_id, name, value from expenditures where user_id=%s and expenditure_id=%s;"
    cursor.execute(select_contract, (request.state.user_id, expenditure_id))
    contract = cursor.fetchone()

    return templates.TemplateResponse(
        request=request, name="contract.html", context=contract
    )


@expenditures.post("/{expenditure_id}/contract", response_class=HTMLResponse)
@tx
async def update_contract(request: Request, expenditure_id: int):
    payload = await request.form()
    update_contract = (
        "update expenditures set name=%s,value=%s where user_id=%s and expenditure_id=%s;"
    )
    cursor.execute(
        update_contract,
        (payload["name"], payload["value"],
         request.state.user_id, expenditure_id),
    )

    message = "shift contract %s: %s updated" % (
        expenditure_id,
        payload["name"],
    )

    return RedirectResponse(
        "/home/expenditures?message=%s" % message,
        status_code=303,
    )


@expenditures.get("/contract/shift-template", response_class=HTMLResponse)
@tx
async def get_shift_template(request: Request):
    select_contracts = "select expenditure_id, name from expenditures where type='contract' and \
        user_id=%s order by expenditure_id asc;"
    cursor.execute(select_contracts, (request.state.user_id,))
    contracts = cursor.fetchall()

    return templates.TemplateResponse(
        request=request, name="shift-template.html", context={"contracts": contracts}
    )


@expenditures.post("/contract/shift-template", response_class=HTMLResponse)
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


@expenditures.get("/contract/shift-template/{shift_template_id}", response_class=HTMLResponse)
@tx
async def get_shift_template_tiem(request: Request, shift_template_id: int):
    select_contracts = "select expenditure_id, name from expenditures where type='contract' and \
        user_id=%s order by expenditure_id asc;"
    cursor.execute(select_contracts, (request.state.user_id,))
    contracts = cursor.fetchall()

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


@expenditures.post("/contract/shift-template/{shift_template_id}", response_class=HTMLResponse)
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


@expenditures.post("/contract/shift-template/{shift_template_id}/delete", response_class=HTMLResponse)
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


@expenditures.get("/contract/adjustment", response_class=HTMLResponse)
@tx
async def get_adjustment(request: Request):
    select_contracts = "select expenditure_id, name from expenditures where type='contract' and \
        user_id=%s order by expenditure_id asc;"
    cursor.execute(select_contracts, (request.state.user_id,))
    contracts = cursor.fetchall()

    return templates.TemplateResponse(
        request=request, name="adjustment.html", context={"contracts": contracts, "week_days": week_days()}
    )


@expenditures.post("/contract/adjustment", response_class=HTMLResponse)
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


@expenditures.get("/contract/adjustment/{adjustment_id}", response_class=HTMLResponse)
@tx
async def get_adjustment_tiem(request: Request, adjustment_id: int):
    select_contracts = "select expenditure_id, name from expenditures where type='contract' and \
        user_id=%s order by expenditure_id asc;"
    cursor.execute(select_contracts, (request.state.user_id,))
    contracts = cursor.fetchall()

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


@expenditures.post("/contract/adjustment/{adjustment_id}", response_class=HTMLResponse)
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


@expenditures.post("/{expenditure_id}/delete", response_class=HTMLResponse)
@tx
async def delete_one_off_item(request: Request, expenditure_id: int):
    expenditure = delete_expenditure(request.state.user_id, expenditure_id)
    message = "expenditure %s: %s deleted" % (
        expenditure_id,
        expenditure["name"],
    )
    return RedirectResponse(
        "/home/expenditures?sort=starting&direction=ascending&message=%s" % message,
        status_code=303,
    )
