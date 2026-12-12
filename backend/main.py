import numpy as np
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, StrictInt, field_validator

from python_version.game import valid_actions
from python_version.search import ExpectimaxAgent

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "https://rhuynh06.github.io"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MOVE_KEYS = {"up": "w", "left": "a", "down": "s", "right": "d"}


class HintRequest(BaseModel):
    grid: list[list[StrictInt]]

    @field_validator("grid")
    @classmethod
    def validate_board(cls, grid: list[list[int]]) -> list[list[int]]:
        size = len(grid)
        if size not in (3, 4, 5) or any(len(row) != size for row in grid):
            raise ValueError("Expected a 3x3, 4x4 or 5x5 grid")
        for row in grid:
            for tile in row:
                if tile and (tile < 2 or tile & (tile - 1) or tile > 2**52):
                    raise ValueError("Expected zero or a power of two from 2 to 2^52")
        return grid


@app.post("/hint")
def get_hint(data: HintRequest) -> dict[str, str | None]:
    board = np.asarray(data.grid, dtype=np.int64)
    legal = valid_actions(board)
    if not legal:
        return {"move": None}
    action = ExpectimaxAgent().choose_action(board, legal)
    return {"move": MOVE_KEYS[action]}
