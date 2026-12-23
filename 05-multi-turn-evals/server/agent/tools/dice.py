import random

from agent.tools.tool import Tool
from pydantic import BaseModel, Field


class DiceArgs(BaseModel):
    sides: int = Field(ge=1, description="Number of sides on the die, e.g. 6 or 20")


def roll_dice(args: DiceArgs) -> str:
    return str(random.randint(1, args.sides))


dice_tool = Tool(
    name="roll_dice",
    description="Roll a die and return a random number",
    args=DiceArgs,
    execute=roll_dice,
)
