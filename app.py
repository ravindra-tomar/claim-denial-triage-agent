"""HTTP interface; bind locally unless deployed behind authenticated access."""
import os
from functools import lru_cache
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from triage import Agent, Tools, Result
from llm import advisor_from_env

app = FastAPI(title='Claim Denial Triage', version='1.0.0')

@lru_cache(maxsize=1)
def get_agent():
    return Agent(Tools(os.environ.get('TRIAGE_INPUT_DIR', 'inputs')), advisor_from_env())

class Request(BaseModel):
    line_id: str = Field(min_length=1, max_length=64)

@app.post('/triage', response_model=Result)
def triage(request: Request):
    try:
        return get_agent().triage(request.line_id)
    except KeyError:
        raise HTTPException(404, 'Claim line not found') from None
