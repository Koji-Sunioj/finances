from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi import Request, Depends, APIRouter, HTTPException

from utils.functions import (
    decode_token,
    tx,
    cursor,
)

from templates import templates

import datetime
from datetime import timedelta

employers = APIRouter(
    prefix="/home/employers", dependencies=[Depends(decode_token)]
)



@employers.get("", response_class=HTMLResponse)
async def get_employer(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="employer.html",
    )

@employers.post("", response_class=HTMLResponse)
@tx
async def create_employer(request: Request):
    payload = await request.form()
    insert_employer = "insert into employers(name,hourly,user_id) values (%s,%s,%s)" 
    cursor.execute(insert_employer,(payload["name"],payload["hourly"], request.state.user_id))
    return templates.TemplateResponse(
        request=request,
        name="employer.html",
    )
