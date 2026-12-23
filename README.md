# AI agent from scratch

The code for week 8 of the FDE Program. We build an AI agent in Python, one lecture at a time, with no agent framework. The chat page is in React and comes ready-made.

## Folders

| Folder | What's in it |
| --- | --- |
| `01-intro-to-agents` | Lecture 1 finished: the server sends your message to a model and returns its reply. |
| `02-tool-calling` | Lecture 2 finished: the agent has a tool (the date and time). The model asks for it, we run it and send back the result, once. |
| `03-single-turn-evals` | Lecture 3 finished: evals that check which tools the model picks, and tracing with Laminar. |
| `04-the-agent-loop` | Lecture 4 finished: the agent loops until the model stops asking for tools, and the page shows the answer as it is written. |
| `05-multi-turn-evals` | Lecture 5 finished: the agent remembers the conversation, and evals test whole tasks with mocked tools and a second model as the judge (including your custom tools and eval cases). |
| `my-agent` | Custom working agent with conversation memory, multi-round agent loop, live streaming chat, tool calling (`date_time`, live `get_weather` via Open-Meteo, `roll_dice`, live `convert_currency` via ExchangeRate-API, live `get_gold_rate` via Gold-API, and live `get_fuel_price` via oilprices.pk), Laminar tracing, single-turn evals, and multi-turn whole-task evals with LLM-as-judge. |

Each folder is a complete project that runs on its own.

## Run one

You need [uv](https://docs.astral.sh/uv/) (Python 3.14+) for the Python server and [Node.js](https://nodejs.org) 22.12 or newer for the chat page.

1. Copy `.env.example` to `.env`, here in the top folder, and paste in your Gemini API key, which you can create in [Google AI Studio](https://aistudio.google.com/apikey). Every project folder uses this one file. From lecture 3 (and in `my-agent`), you can also add a [Laminar](https://laminar.sh) project key (`LMNR_PROJECT_API_KEY`) to see traces and eval results there. It's optional.
2. Install and start a folder (for example, `my-agent` or any lecture folder):

   ```bash
   cd my-agent
   uv sync
   npm install
   npm run dev
   ```

   `npm run dev` starts the FastAPI server (port `8100`) and the React chat page (port `5173`) together.

3. Open http://localhost:5173.

Stop it with **Ctrl+C**. Run one folder at a time, because they all use the same ports (`5173` and `8100`).

## How a folder is laid out

| Path | What it does |
| --- | --- |
| `src/` | The chat page, in React (Vite). It only talks to our own server. |
| `server/main.py` | The server, in FastAPI. It receives a message from the page and runs the agent. |
| `server/agent/` | The agent (`run.py`, `prompt.py`, `execute_tool.py`, and `callbacks.py`). This is the part that changes in each lecture. |
| `server/agent/tools/` | From lecture 2: the tools the agent can use (in `my-agent`: `date_time.py`, `weather.py`, `dice.py`, `currency.py`, `gold.py`, and `fuel.py`). |
| `evals/` | From lecture 3: test cases in `evals/data/`, and the code that runs and scores them. |

The API key stays on the server. Never use it in `src/`: everything there is sent to the browser, where anyone can read it.

## Run the evals

In `03-single-turn-evals`, `04-the-agent-loop`, `05-multi-turn-evals`, or `my-agent`:

```bash
npm run eval
```

In `05-multi-turn-evals` or `my-agent`, you can also run only the multi-turn whole-task evals (with mocked tools and LLM-as-judge):

```bash
npm run eval:multiturn
```

Each single-turn case sends one message to the model, with tools it can see but that never run, and scores which tools it asked for (`file_tools` and `shell_tools`, plus `weather_tools`, `currency_tools`, `gold_tools`, and `fuel_tools` in `05-multi-turn-evals` and `my-agent`). From lecture 5, whole-task cases run the full agent loop with mocked tools, and a second model marks the answer. Without a Laminar key, the scores print in the terminal. With one, they go to your Laminar dashboard.

## Start a new lecture

Copy the last finished folder without its installed packages, then run `uv sync` and `npm install` in the copy:

```bash
rsync -a --exclude node_modules --exclude .venv --exclude __pycache__ --exclude dist 05-multi-turn-evals/ 06-your-topic/
```
