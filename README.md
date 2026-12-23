# Gigawatt County

A 3D site design game for solar, battery storage, wind and data centers in any US county. Pick a county, draw a boundary, set capacity and the grid connection, then download drawings, reports and an Excel workbook.

The game runs in the visitor's browser. Streamlit serves it and can look up county siting rules.

## Put it on GitHub

1. On GitHub, create a new empty repository named `gigawatt-county`. Do not add a README there.
2. In a terminal, inside this folder:

   ```bash
   git init -b main
   git add .
   git commit -m "Gigawatt County on Streamlit"
   git remote add origin https://github.com/YOUR-NAME/gigawatt-county.git
   git push -u origin main
   ```

No terminal? In the new repository choose **uploading an existing file** and drag in everything inside this folder, keeping the `game` folder as it is. If hidden files such as `.streamlit` do not come along, the app still works.

## Deploy on Streamlit Community Cloud

1. Sign in at https://share.streamlit.io with GitHub and create an app.
2. Choose the repository, branch `main` and main file `streamlit_app.py`.
3. Optional: in **Advanced settings**, paste the lines from `secrets.example.toml` with your own key.
4. Deploy. Later pushes to `main` update the app.

## Run it on your computer

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## County rule lookup

Without a key, the game uses its stored rules and planning defaults, and players can type in county values. With an Anthropic API key, a button searches the web for the county's ordinance and shows the source.

Lookups cost money on your key. Results are kept for up to 30 days while the app is running, and the app allows 5 lookups per visit and 100 per day. Change the limits at the top of `streamlit_app.py`, and set a spending limit on the key.

## Files

| Path | What it holds |
|---|---|
| `streamlit_app.py` | Page, limits, link between Python and the game |
| `county_rules.py` | County ordinance lookup and checks |
| `game/js/data.js` | States, climate, stored ordinances, equipment |
| `game/js/design.js` | Layout, setbacks, string and cable sizing |
| `game/js/sim.js` | 8,760-hour simulation |
| `game/js/cost.js` | Bill of quantities, unit rates, finance, default settings |
| `game/js/sheets.js` | Drawings and reports |
| `game/js/book.js` | Excel workbook |
| `game/js/gl.js`, `world.js` | 3D engine and models |
| `game/js/map.js`, `game.js` | County map, interface, contracts |

Test the lookup checks with `python -m unittest discover tests`.

## Limits

Terrain, homes, roads and wetlands are generated, not surveyed. Drawings are preliminary and not for construction. Reports are planning estimates, not bankable studies. Confirm every siting rule with the county.

County boundaries load from the `us-atlas` package on jsDelivr, so the map needs an internet connection.
