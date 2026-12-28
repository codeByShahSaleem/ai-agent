from agent.tools.currency import currency_tool
from agent.tools.date_time import date_time_tool
from agent.tools.dice import dice_tool
from agent.tools.files import (
    append_file_tool,
    delete_file_tool,
    list_files_tool,
    read_file_tool,
    write_file_tool,
)
from agent.tools.fuel import fuel_tool
from agent.tools.gold import gold_tool
from agent.tools.tool import Tool
from agent.tools.weather import weather_tool
from agent.tools.web import read_page_tool, web_search_tool

# All the tools the agent can use, by name.
TOOLS: dict[str, Tool] = {
    tool.name: tool
    for tool in [
        date_time_tool,
        list_files_tool,
        read_file_tool,
        write_file_tool,
        append_file_tool,
        delete_file_tool,
        web_search_tool,
        read_page_tool,
        weather_tool,
        dice_tool,
        currency_tool,
        gold_tool,
        fuel_tool,
    ]
}
